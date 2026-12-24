"""Payroll 7.5: the advance form, the list of what is still owed, and the Owner's write-off."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QTableView, QTabWidget, QVBoxLayout, QWidget

from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.field_service import hidden
from stockflow.services.ops.worker_advances import advance_rows
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.pages.document_page import SYNC_TEXT, DocumentPage
from stockflow.ui.pages.operations import SPECS
from stockflow.ui.rows_model import RowsModel

_NAMES = {"date_text": "date", "worker": "employee_id", "status_text": "status", "sync_text": "sync"}


class AdvanceList(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.detail: DetailView | None = None
        self.model = RowsModel(
            [("doc_no", "No"), ("date_text", "Date"), ("worker", "Worker"), ("advance_type", "Type"),
             ("amount", "Amount"), ("recovered", "Recovered"), ("outstanding", "Outstanding"),
             ("status_text", "Status"), ("sync_text", "Sync")],
            self._fetch,
        )  # fmt: skip
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._clicked)
        self.table.activated.connect(self._clicked)
        help = ScreenHelp(conn, session, "advance")
        HelpHeader(self.table, help, ["doc_no", "date", "employee_id", "advance_type", "amount", "recovered",
                                      "outstanding", "status", "sync"])  # fmt: skip
        self.list_view = ListView(
            self.table,
            title="Advances and Loans",
            gone=lambda: hidden(conn, session, "advance", ruled_only=True),
            names=_NAMES,
            date_key="date_text",
            filters=("worker", "advance_type", "status_text"),
            totals=("amount", "recovered", "outstanding"),
        )
        QVBoxLayout(self).addWidget(self.list_view)
        self.model.reload()

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        rows = advance_rows(self.conn, self.session, offset, limit)
        for row in rows:
            row["sync_text"] = SYNC_TEXT.get(row["sync_state"], "")
        return rows

    def _clicked(self, index: QModelIndex) -> None:
        show_detail(
            self, self.conn, self.session, rows_of(self.model, lambda row: Ref(DOCUMENT, row["id"])), index.row()
        )

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.model.reload()
        super().showEvent(event)


class AdvancesPage(QTabWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        *,
        store: Path | None = None,
        changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.conn = conn
        self.form = DocumentPage(conn, session, SPECS["advance"], store=store, changed=changed)
        self.entries = AdvanceList(conn, session)
        self.write_off = DocumentPage(conn, session, SPECS["advance_write_off"], store=store, changed=changed)
        self.addTab(self.form, "Advance / Loan")
        self.addTab(self.entries, "Outstanding")
        self.addTab(self.write_off, "Write-off")
        if session.role != "owner":  # FIN-44
            self.setTabVisible(2, False)

    def load(self, doc_id: str) -> None:
        row = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (doc_id,)).fetchone()
        page = self.write_off if row and row[0] == "advance_write_off" else self.form
        self.setCurrentWidget(page)
        page.load(doc_id)

    def reload(self) -> None:
        current: Any = self.currentWidget()
        current.model.reload()
