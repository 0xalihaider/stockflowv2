"""Admin > Audit Log (PRD Part 14 §10.6): who did what and when, with old and new values. Read only."""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from typing import Any

from PySide6.QtCore import Slot
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QComboBox, QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.services import audit_log
from stockflow.services.user_admin_service import AdminGateway
from stockflow.ui.forms import DateField
from stockflow.ui.list_view import ListView
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background

_COLUMNS = [
    ("when", "Date and Time"), ("user", "User"), ("action", "Action"), ("module", "Module"), ("entry", "Entry"),
    ("old", "Old"), ("new", "New"), ("reason", "Reason"),
]  # fmt: skip


class AuditLogPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session, *, gateway: AdminGateway | None = None) -> None:
        super().__init__()
        self.conn, self.session, self.gateway = conn, session, gateway
        self.rows: list[dict[str, str]] = []
        self._task: Task | None = None
        self._run_no = 0

        bar = QHBoxLayout()
        self.date_from = DateField(date.today() - timedelta(days=30))
        self.date_to = DateField(date.today())
        self.action = QComboBox()
        self.action.addItem("Action: all", "")
        for name in audit_log.ACTIONS:
            self.action.addItem(name, name)
        self.show_btn = QPushButton("Show")
        self.show_btn.clicked.connect(self.reload)
        for widget in (QLabel("From"), self.date_from.editor, QLabel("To"), self.date_to.editor, self.action,
                       self.show_btn):  # fmt: skip
            bar.addWidget(widget)
        bar.addStretch(1)
        self.message = QLabel()
        self.message.setWordWrap(True)

        def fetch(offset: int, limit: int) -> list[dict[str, Any]]:
            return self.rows[offset : offset + limit]

        self.model = RowsModel(list(_COLUMNS), fetch, page_size=500)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.list_view = ListView(self.table, title="Audit Log", filters=("user", "module"))

        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.message)
        layout.addWidget(self.list_view, 1)

    def reload(self) -> None:
        self._run_no += 1
        number, start, end = self._run_no, self.date_from.value(), self.date_to.value()
        action = self.action.currentData()
        gateway, session = self.gateway, self.session
        if gateway is None or session.offline:
            self._show_local("Offline: only what was done on this PC is listed.")
            return
        path = str(self.conn.execute("PRAGMA database_list").fetchone()[2] or "")

        def ask(conn: sqlite3.Connection) -> tuple[int, dict[str, Any]]:
            try:
                return number, audit_log.server_rows(conn, session, gateway, start, end, action)
            except DomainError as exc:
                return number, {"error": str(exc)}

        if not path:  # an in-memory database cannot be opened twice
            self._ready(ask(self.conn))
            return

        def work() -> tuple[int, dict[str, Any]]:
            own = connect(path)
            try:
                return ask(own)
            finally:
                own.close()

        self.message.setText("Reading from the server…")
        self._task = run_in_background(work, on_result=self._ready, on_error=self._failed)

    def _show_local(self, note: str) -> None:
        try:
            self.rows = audit_log.local_rows(
                self.conn, self.session, self.date_from.value(), self.date_to.value(), self.action.currentData()
            )
        except DomainError as exc:
            self.rows, note = [], str(exc)
        self.message.setText(note)
        self.model.reload()

    @Slot(str)
    def _failed(self, error: str) -> None:
        self._show_local(f"Server not reached ({error}): only what was done on this PC is listed.")

    @Slot(object)
    def _ready(self, answer: tuple[int, dict[str, Any]]) -> None:
        number, result = answer
        if number != self._run_no:
            return
        if "error" in result:
            self._failed(result["error"])
            return
        self.rows = result["rows"]
        more = f" Only the newest {audit_log.PAGE} are shown: narrow the dates." if result["more"] else ""
        self.message.setText(f"Server log, all PCs.{more}")
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
