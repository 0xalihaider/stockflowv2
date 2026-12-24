"""Admin > Integrity Check (PRD v3 Part 14 §10.7, Part 18; BR-93, SYNC-32). Read only: nothing is ever fixed.

Shows the latest server run held on this PC, or a run on this PC's own copy. Each difference lists its records, and a
record opens its Detail View. Field Visibility is applied by the service.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.services import reconciliation
from stockflow.services.detail_service import DOCUMENT, ITEMS, MASTERS, Ref
from stockflow.services.user_admin_service import AdminGateway
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background

_COLUMNS = [
    ("check", "Check"),
    ("result", "Result"),
    ("rule", "Rule"),
    ("detail", "What is wrong"),
    ("record", "Record"),
]
_OPENS = {DOCUMENT, *ITEMS, *MASTERS}


def _rows(report: reconciliation.Report) -> list[dict[str, Any]]:
    """One row per passed check, and one per record of each difference."""
    rows: list[dict[str, Any]] = []
    for result in report.results:
        if result.passed:
            rows.append({"check": result.title, "result": "Pass"})
        for finding in result.findings:
            for record in finding.records or (None,):
                rows.append(
                    {
                        "check": result.title,
                        "result": "Fail",
                        "rule": finding.rule,
                        "detail": finding.detail,
                        "record": record.label if record else "",
                        "ref": Ref(record.kind, record.id) if record and record.kind in _OPENS else None,
                    }
                )
    return rows


class IntegrityCheckPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session, *, gateway: AdminGateway | None = None) -> None:
        super().__init__()
        self.conn, self.session, self.gateway = conn, session, gateway
        self._found: list[dict[str, Any]] = []
        self._local = False  # showing a run of this PC: a sync must not replace it
        self._task: Task | None = None

        self.status = QLabel()
        self.status.setWordWrap(True)
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.local_btn = QPushButton("Check this PC")
        self.server_btn = QPushButton("Check on the server")
        self.latest_btn = QPushButton("Latest server result")
        self.local_btn.clicked.connect(self.run_local)
        self.server_btn.clicked.connect(self.run_server)
        self.latest_btn.clicked.connect(self.show_server)

        self.model = RowsModel(_COLUMNS, lambda off, lim: self._found[off : off + lim])
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._open)
        self.table.activated.connect(self._open)

        bar = QHBoxLayout()
        bar.addWidget(self.status, 1)
        for button in (self.local_btn, self.server_btn, self.latest_btn):
            bar.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(ListView(self.table, title="Integrity Check", filters=("check", "result")), 1)
        layout.addWidget(self.message)
        self.show_server()

    def reload(self) -> None:
        """After a sync: a newer server run may have arrived."""
        if not self._local:
            self.show_server()

    def _show(self, report: reconciliation.Report) -> None:
        self._found = _rows(report)
        self.model.reload()
        self.table.resizeColumnsToContents()
        verdict = "Pass" if report.passed else "Fail"
        note = " (may include entries not yet uploaded)" if report.source == reconciliation.LOCAL_COPY else ""
        self.status.setText(f"{verdict}: {report.source}{note}")

    def show_server(self) -> bool:
        report = reconciliation.server_report(self.conn, self.session)
        if report is None:
            self.message.setText("No server result on this PC yet. Press Check this PC.")
            return False
        self._local = False
        self.message.clear()
        self._show(report)
        return True

    # -- runs ------------------------------------------------------------------------------------------------------
    def _busy(self, busy: bool) -> None:
        for button in (self.local_btn, self.server_btn, self.latest_btn):
            button.setEnabled(not busy)
        self.message.setText("Checking..." if busy else "")

    def _failed(self, error: str) -> None:
        self._busy(False)
        self.message.setText(error)

    def run_local(self) -> None:
        """On its own connection, off the UI thread."""
        path = self.conn.execute("PRAGMA database_list").fetchone()[2]
        session = self.session

        def work() -> reconciliation.Report:
            conn = connect(Path(path))
            try:
                return reconciliation.run_checks(conn, session)
            finally:
                conn.close()

        def done(report: reconciliation.Report) -> None:
            self._busy(False)
            self._local = True
            self._show(report)

        self._busy(True)
        self._task = run_in_background(work, on_result=done, on_error=self._failed)

    def run_server(self) -> None:
        def done(row: dict[str, Any]) -> None:
            self._busy(False)
            try:
                with transaction(self.conn):
                    reconciliation.apply_run(self.conn, row)
                self.show_server()
            except (DomainError, KeyError, sqlite3.Error) as error:
                self.message.setText(f"The server's result could not be kept ({type(error).__name__}).")

        self._busy(True)
        self._task = run_in_background(
            reconciliation.run_on_server, self.gateway, on_result=done, on_error=self._failed
        )

    def _open(self, index: QModelIndex) -> None:
        if not index.isValid() or self.model.row(index.row()).get("ref") is None:
            return
        at = rows_of(self.model, lambda row: row.get("ref"))
        try:
            show_detail(self, self.conn, self.session, at, index.row())
        except DomainError as error:  # not on this PC yet, or a screen this role cannot open
            self.message.setText(str(error))
