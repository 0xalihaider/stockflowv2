"""The Owner's approval requests (PRD Part 14 §10.2; PERM-17, CC-71): approve or reject, with a reason.

A row opens the entry's Detail View. The service decides who may act and posts or cancels; the server checks again.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from PySide6.QtCore import QModelIndex, Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.ops import TYPES, DocumentService
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.rows_model import RowsModel

KIND_TITLES = {
    "large_expense": "Large expense",
    "large_advance": "Large advance",
    "over_receipt": "Processor over-receipt",
    "credit_override": "Credit override",
}
_COLUMNS = [
    ("doc_no", "Entry No"),
    ("date", "Date"),
    ("type", "Entry"),
    ("request", "Request"),
    ("party", "Party"),
    ("amount", "Amount"),
    ("by", "Asked by"),
]


class ApprovalsPage(QWidget):
    decided = Signal()

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = DocumentService(conn, session)
        self._rows: list[dict[str, Any]] = []

        self.model = RowsModel(_COLUMNS, lambda off, lim: self._rows[off : off + lim])
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.doubleClicked.connect(self._open)
        self.table.activated.connect(self._open)

        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Reason (required)")
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.open_btn, self.approve_btn = QPushButton("Open entry"), QPushButton("Approve")
        self.approve_btn.setProperty("primary", True)
        self.reject_btn = QPushButton("Reject")
        self.open_btn.clicked.connect(lambda: self._open(self.table.currentIndex()))
        self.approve_btn.clicked.connect(lambda: self._decide(self.service.approve))
        self.reject_btn.clicked.connect(lambda: self._decide(self.service.reject))

        buttons = QHBoxLayout()
        buttons.addWidget(self.reason, 1)
        for button in (self.open_btn, self.approve_btn, self.reject_btn):
            buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addWidget(ListView(self.table, title="Approval requests", date_key="date", filters=("type", "by")), 1)
        layout.addLayout(buttons)
        layout.addWidget(self.message)
        self.reload()

    def _name(self, table: str, key: str, column: str, value: str | None) -> str:
        row = self.conn.execute(f"SELECT {column} FROM {table} WHERE {key}=?", (value,)).fetchone()  # noqa: S608
        return str(row[0]) if row and row[0] else ""

    def reload(self) -> None:
        """Also after a sync."""
        requests = self.service.requests() if self.session.role == "owner" else []
        self._rows = [
            {
                "id": r["id"],
                # what the Owner was looking at: a change made since then refuses the decision (CC-69)
                "revision": self.service.get(r["id"])["revision"],
                "doc_no": r["doc_no"],
                "date": r["doc_date"],
                "type": TYPES[r["doc_type"]].title,
                "request": KIND_TITLES.get(r["approval_kind"], r["approval_kind"]),
                "party": self._name("party", "id", "party_name", r.get("party_id")),
                "amount": r["data"].get("amount", ""),
                "by": self._name("session_profile", "user_id", "full_name", r["created_by"]) or "Another user",
            }
            for r in requests
        ]
        self.model.reload()
        self.table.resizeColumnsToContents()
        if self._rows:
            self.table.selectRow(0)
        for button in (self.open_btn, self.approve_btn, self.reject_btn):
            button.setEnabled(bool(self._rows))

    def selected(self) -> dict[str, Any] | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows or rows[0].row() >= self.model.rowCount():
            return None
        row: dict[str, Any] = self.model.row(rows[0].row())
        return row

    def _open(self, index: QModelIndex) -> None:
        if index.isValid():
            at = rows_of(self.model, lambda row: Ref(DOCUMENT, row["id"]))
            show_detail(self, self.conn, self.session, at, index.row(), changed=self._changed)

    def _changed(self) -> None:
        self.reload()
        self.decided.emit()

    def _decide(self, action) -> None:  # type: ignore[no-untyped-def]
        row = self.selected()
        if row is None:
            self.message.setText("Select a request first.")
            return
        try:
            action(row["id"], self.reason.text(), based_on=row["revision"])
        except DomainError as error:
            self.message.setText(str(error))
            return
        self.reason.clear()
        self.message.setText(f"{row['doc_no']} done. It is uploaded at the next sync.")
        self._changed()


class ApprovalsDialog(QDialog):
    def __init__(self, conn: sqlite3.Connection, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Approvals")
        self.resize(900, 520)
        self.page = ApprovalsPage(conn, session)
        QVBoxLayout(self).addWidget(self.page)
