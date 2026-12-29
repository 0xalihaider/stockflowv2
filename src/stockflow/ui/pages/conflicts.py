"""Sync Conflicts (Owner): what the server refused or what clashes with another PC, and what to do about it."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services.conflict_service import REFUSED, ConflictService, Item
from stockflow.ui.list_view import ListView
from stockflow.ui.rows_model import RowsModel

_HIDDEN = ("id", "client_doc_id", "base_version")
_STATUS = {"rejected": "Refused", "conflict": "Conflict"}


def _text(value: object) -> str:
    if isinstance(value, list):
        return ", ".join(map(str, value))
    return "" if value is None else str(value)


def _when(utc: str) -> str:
    return datetime.fromisoformat(utc).astimezone().strftime("%d-%m-%Y %H:%M")


def _status(item: Item) -> str:
    if item.needs_approval:
        return "Needs approval"
    return _STATUS.get(item.status, "Waiting on a cancelled entry")


def _reason(item: Item) -> str:
    if not item.needs_approval:
        return item.reason
    return "Saved by a user who is no longer active" if item.author_id else "No record of who saved it"


def record_label(item: Item) -> str:
    if item.entity == "document":  # "Bora Entry: BE-0001", not "Document: <id>"
        kind = item.payload.get("doc_type", "document")
        return f"{kind.replace('_', ' ').title()}: {item.payload.get('doc_no') or item.entity_id}"
    name = next(
        (item.payload[k] for k in ("party_name", "name", "quality_name", "loom_no", "key") if item.payload.get(k)),
        item.entity_id,
    )
    return f"{item.entity.replace('_', ' ').title()}: {name}"


def _table() -> QTableView:
    table = QTableView()
    table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
    table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
    table.horizontalHeader().setStretchLastSection(True)
    return table


class ConflictsDialog(QDialog):
    resolved = Signal()

    def __init__(self, conn: sqlite3.Connection, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.setWindowTitle("Sync conflicts")
        self.resize(900, 520)
        self.service = ConflictService(conn, session)
        self._items: list[Item] = []
        self._held: dict[int, str] = {}  # seq of a waiting entry -> the listed entry it waits for
        self._rows: list[dict[str, Any]] = []
        self._fields: list[dict[str, str]] = []

        self.model = RowsModel(
            [
                ("record", "Record"),
                ("status", "Status"),
                ("reason", "Reason"),
                ("author", "Saved by"),
                ("when", "When"),
            ],
            lambda off, lim: self._rows[off : off + lim],
        )
        self.detail_model = RowsModel(
            [("field", "Field"), ("mine", "This entry"), ("theirs", "On the server")],
            lambda off, lim: self._fields[off : off + lim],
        )
        self.table, self.detail = _table(), _table()
        self.table.setModel(self.model)
        self.detail.setModel(self.detail_model)
        self.table.selectionModel().selectionChanged.connect(self._show_selected)
        self.model.modelReset.connect(self._show_selected)

        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Reason (required)")
        self.message = QLabel()
        self.approve_btn = QPushButton("Approve and send")
        self.approve_btn.clicked.connect(lambda: self._resolve(self.service.approve))
        self.resend_btn = QPushButton("Send again")
        self.cancel_btn = QPushButton("Cancel entry")
        self.resend_btn.clicked.connect(lambda: self._resolve(self.service.resend))
        self.cancel_btn.clicked.connect(self._cancel)
        buttons = QHBoxLayout()
        buttons.addWidget(self.reason, 1)
        buttons.addWidget(self.approve_btn)
        buttons.addWidget(self.resend_btn)
        buttons.addWidget(self.cancel_btn)

        layout = QVBoxLayout(self)
        layout.addWidget(ListView(self.table, title="Sync conflicts", filters=("status", "author")), 1)
        layout.addWidget(self.detail, 1)
        layout.addLayout(buttons)
        layout.addWidget(self.message)
        self.refresh()

    def refresh(self) -> None:
        held = self.service.held()
        self._held = {child.seq: record_label(root) for child, root in held}
        self._items = []
        for item in self.service.list_open():  # each entry, then what waits for it
            self._items += [item, *(child for child, root in held if root.seq == item.seq)]
        self._rows = [
            {
                "seq": item.seq,
                "record": record_label(item),
                "status": f"Waiting for {self._held[item.seq]}" if item.seq in self._held else _status(item),
                "reason": "" if item.seq in self._held else _reason(item),
                "author": item.author_name or "Another user",
                "when": _when(item.created_at),
            }
            for item in self._items
        ]
        self.model.reload()
        self.table.resizeColumnsToContents()
        if self._items:
            self.table.selectRow(0)
        self._show_selected()

    def selected(self) -> Item | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows or rows[0].row() >= self.model.rowCount():
            return None
        wanted = self.model.row(rows[0].row())["seq"]  # the list may be searched or sorted
        return next((i for i in self._items if i.seq == wanted), None)

    def _show_selected(self) -> None:
        item = self.selected()
        theirs = (item.server_row or {}) if item else {}
        self._fields = [
            {"field": key.replace("_", " ").title(), "mine": _text(value), "theirs": _text(theirs.get(key))}
            for key, value in (item.payload.items() if item else ())
            if key not in _HIDDEN
        ]
        self.detail_model.reload()
        self.detail.resizeColumnsToContents()
        self.approve_btn.setEnabled(item is not None and item.needs_approval)
        self.resend_btn.setEnabled(item is not None and item.status in REFUSED)
        self.cancel_btn.setEnabled(item is not None and item.seq not in self._held)

    def _cancel(self) -> None:
        answer = QMessageBox.question(self, "Cancel entry", "Cancel this entry? It will not be uploaded.")
        if answer == QMessageBox.StandardButton.Yes:
            self._resolve(self.service.cancel)

    def _resolve(self, action) -> None:  # type: ignore[no-untyped-def]
        item = self.selected()
        if item is None:
            return
        try:
            action(item.seq, self.reason.text())
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        self.reason.clear()
        self.message.setText("Done. It takes effect at the next sync.")
        self.refresh()
        self.resolved.emit()
