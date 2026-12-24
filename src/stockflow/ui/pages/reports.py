"""Reports (PRD Part 13): one page per group. Pick a report and its dates; the rows are worked out off the UI thread.

Search, filters, column chooser, totals, Excel, PDF and print are the common list behaviour (ListView). Exports are
written off the UI thread. A double click on a row opens its Detail View (BR-90).
"""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from PySide6.QtCore import QModelIndex, Slot
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.services import reports
from stockflow.services.letterhead import letterhead
from stockflow.services.reports import base, payroll
from stockflow.ui.forms import DateField
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background


def _database(conn: sqlite3.Connection) -> str:
    """The file behind a connection; empty for a database held in memory."""
    return str(conn.execute("PRAGMA database_list").fetchone()[2] or "")


class ReportsPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session, group: str) -> None:
        super().__init__()
        self.conn, self.session, self.group = conn, session, group
        self.result: base.Result | None = None
        self.list_view: ListView | None = None
        self._task: Task | None = None
        self._run_no = 0

        bar = QHBoxLayout()
        self.pick = QComboBox()
        self.from_label, self.to_label = QLabel("From"), QLabel("To")
        self.date_from = DateField(date.today().replace(day=1))
        self.date_to = DateField(date.today())
        self.option = QComboBox()
        self.show_btn = QPushButton("Show")
        for widget in (self.pick, self.from_label, self.date_from.editor, self.to_label, self.date_to.editor,
                       self.option, self.show_btn):  # fmt: skip
            bar.addWidget(widget)
        bar.addStretch(1)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.layout_ = QVBoxLayout(self)
        self.layout_.addLayout(bar)
        self.layout_.addWidget(self.message)
        self.layout_.addStretch(1)

        self.pick.currentIndexChanged.connect(self._picked)
        self.show_btn.clicked.connect(self.run)

    def report(self) -> base.Report | None:
        key = self.pick.currentData()
        return next((r for r in reports.in_group(self.group) if r.key == key), None)

    def reload(self) -> None:
        """The list of reports as the switches and rights stand now, then the chosen one again."""
        chosen = self.pick.currentData()
        self.pick.blockSignals(True)
        self.pick.clear()
        for report in reports.in_group(self.group):
            if base.available(self.conn, self.session, report):
                self.pick.addItem(report.title, report.key)
        self.pick.setCurrentIndex(max(self.pick.findData(chosen), 0))
        self.pick.blockSignals(False)
        self._picked()

    def _picked(self) -> None:
        report = self.report()
        self._clear()
        if report is None:
            self.message.setText("No report is available here")
            return
        dated = report.dated
        for widget, shown in (
            (self.from_label, dated == base.RANGE),
            (self.date_from.editor, dated == base.RANGE),
            (self.to_label, dated != base.NO_DATE),
            (self.date_to.editor, dated != base.NO_DATE),
        ):
            widget.setVisible(shown)
        self.to_label.setText({base.AS_OF: "As of", base.MONTH: "Month of"}.get(dated, "To"))
        wanted = self.option.currentData()
        self.option.clear()
        for value, label in report.options:
            self.option.addItem(label, value)
        self.option.setCurrentIndex(max(self.option.findData(wanted), 0))
        self.option.setVisible(bool(report.options))
        self.run()

    def _clear(self) -> None:
        self._run_no += 1  # an answer still on its way is dropped
        self.result = None
        if self.list_view:
            self.list_view.hide()
            self.list_view.deleteLater()
            self.list_view = None

    def run(self) -> None:
        report = self.report()
        if report is None:
            return
        self._clear()
        start, end = self.date_from.value(), self.date_to.value()
        if report.dated == base.RANGE and start > end:
            self.message.setText("The From date is after the To date")
            return
        if report.dated == base.NO_DATE:
            end = date.today()
        option = self.option.currentData() or ""
        session, path, number = self.session, _database(self.conn), self._run_no

        def work(conn: sqlite3.Connection) -> tuple[int, base.Result | str]:
            try:
                request = base.Request(conn, session, start, end, date.today(), option)
                return number, base.run(request, report)
            except DomainError as exc:
                return number, str(exc)

        if not path:  # an in-memory database cannot be opened twice
            self._ready(work(self.conn))
            return

        def threaded() -> tuple[int, base.Result | str]:
            own = connect(path)
            try:
                return work(own)
            finally:
                own.close()

        self.message.setText("Working…")
        self._task = run_in_background(threaded, on_result=self._ready, on_error=self._failed)

    @Slot(str)
    def _failed(self, error: str) -> None:
        self.message.setText(error)

    @Slot(object)
    def _ready(self, answer: tuple[int, base.Result | str]) -> None:
        number, result = answer
        report = self.report()
        if number != self._run_no or report is None:
            return
        if isinstance(result, str):
            self.message.setText(result)
            return
        self.result = result
        self.message.setText(report.note)
        urdu = report.key == "pay_register" and self.option.currentData() == "ur"
        titles = [(c.key, payroll.URDU_TITLES.get(c.key, c.title) if urdu else c.title) for c in result.columns]
        rows = result.rows

        def fetch(offset: int, limit: int) -> list[dict[str, Any]]:
            return rows[offset : offset + limit]

        model = RowsModel(titles, fetch, page_size=500)
        table = QTableView()
        table.setModel(model)
        table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)

        def show(index: QModelIndex) -> None:
            at = rows_of(model, lambda row: row.get("ref"))
            show_detail(self, self.conn, self.session, at, index.row(), changed=self.run)

        table.doubleClicked.connect(show)
        keys = {c.key for c in result.columns}
        self.list_view = ListView(
            table,
            title=self._title(report),
            filters=report.filters,
            totals=[c.key for c in result.columns if c.total],
            numbers=[c.key for c in result.columns if c.number],
            unit_key="unit" if "unit" in keys else "",
            letterhead=letterhead(self.conn),
        )
        self.layout_.insertWidget(2, self.list_view, 10)
        model.reload()

    def _title(self, report: base.Report) -> str:
        """Heads the printed pages and names the exported file."""
        end = self.date_to.value()
        if report.dated == base.RANGE:
            return f"{report.title} {base.dmy(self.date_from.value())} to {base.dmy(end)}"
        if report.dated == base.AS_OF:
            return f"{report.title} as of {base.dmy(end)}"
        if report.dated == base.MONTH:
            return f"{report.title} {end:%m-%Y}"
        return report.title

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
