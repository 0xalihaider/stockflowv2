"""Payroll 7.9: the Worker Ledger (khata) of one worker; printed in English or Urdu for the worker to sign."""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.detail_service import ref_of
from stockflow.services.field_service import hidden
from stockflow.services.letterhead import letterhead
from stockflow.services.ops import worker_ledger
from stockflow.ui import challan, freshness
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.rows_model import RowsModel


class WorkerLedgerPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.detail: DetailView | None = None
        self.worker = QComboBox()
        self.balance = QLabel()
        self.language = QComboBox()
        self.language.addItem("English", "en")
        self.language.addItem("اردو", "ur")
        self.language.setCurrentIndex(int(session.label_language == "ur"))
        self.print_btn = QPushButton("Print khata")
        self.print_btn.clicked.connect(lambda: self.print_khata())
        self.model = RowsModel(
            [("date", "Date"), ("type", "Type"), ("reference", "Reference"), ("description", "Description"),
             ("earned", "Earned (+)"), ("paid", "Given / Paid (−)"), ("balance", "Balance"), ("dr_cr", "Dr / Cr")],
            self._fetch,
        )  # fmt: skip
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._clicked)
        self.table.activated.connect(self._clicked)
        help = ScreenHelp(conn, session, "worker_ledger")
        HelpHeader(self.table, help, [key for key, _ in self.model.columns])
        self.list_view = ListView(
            self.table,
            title="Worker Ledger",
            gone=lambda: hidden(conn, session, "worker_ledger", ruled_only=True),
            date_key="date",
            filters=("type",),
            totals=("earned", "paid"),
        )
        top = QHBoxLayout()
        for widget in (QLabel("Worker"), self.worker, self.balance):
            top.addWidget(widget)
        top.addStretch(1)
        top.addWidget(self.print_btn)
        top.addWidget(self.language)
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.list_view)
        self.worker.currentIndexChanged.connect(lambda _: self.reload())
        self._fill_workers()

    def _fill_workers(self) -> None:
        """Workers who have left are listed too: their khata stays."""
        chosen = self.worker.currentData()
        self.worker.blockSignals(True)
        self.worker.clear()
        for row in self.conn.execute("SELECT id, name, employee_code, active FROM employee ORDER BY name, id"):
            label = f"{row['name']} ({row['employee_code']})" if row["employee_code"] else row["name"]
            self.worker.addItem(label if row["active"] else f"{label} — inactive", row["id"])
        self.worker.setCurrentIndex(max(0, self.worker.findData(chosen)))
        freshness.mark(self.worker)
        self.worker.blockSignals(False)
        self.reload()

    def _lines(self) -> list[dict[str, Any]]:
        worker = self.worker.currentData()
        return worker_ledger.ledger(self.conn, self.session, worker) if worker else []

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        return self._lines()[offset : offset + limit]

    def reload(self) -> None:
        self.model.reload()
        lines = self._lines()
        last = lines[-1]["balance"] if lines else None
        self.balance.setText("" if last is None else f"{display(last)} {worker_ledger.side(last)}")

    def _clicked(self, index: QModelIndex) -> None:
        show_detail(
            self,
            self.conn,
            self.session,
            rows_of(self.model, lambda row: ref_of(self.conn, row["source_id"])),
            index.row(),
        )

    def print_data(self) -> dict[str, Any]:
        """The lines of the chosen date range and type; the balances are those of the whole ledger."""
        start, end = self.list_view.date_from.value(), self.list_view.date_to.value()
        box = self.list_view.filter_boxes.get("type")
        kind = box.currentData() if box else ""
        lines = self._lines()
        shown = [
            x
            for x in lines
            if (not start or x["entry_date"] >= str(start))
            and (not end or x["entry_date"] <= str(end))
            and (not kind or x["type"] == str(kind))
        ]
        return {
            **letterhead(self.conn),
            "worker": self.worker.currentText(),
            "lines": shown,
        }

    def print_khata(self, to_pdf: Path | None = None) -> None:
        language = self.language.currentData()
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, self.print_data(), lambda d: challan.worker_ledger_html(d, language))
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.balance.setText("The printer could not be used")

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self._fill_workers()
        super().showEvent(event)
