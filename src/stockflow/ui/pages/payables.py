"""Payables (§5.1): every bill to pay, with filters, totals and a Pay button."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from PySide6.QtCore import Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.ops import queries
from stockflow.ui.forms import DropdownField, OptionalDateField
from stockflow.ui.rows_model import RowsModel

_STATUSES = ("Unpaid", "Partly Paid", "Paid", "Overdue")


class PayablesPage(QWidget):
    pay_requested = Signal(str, str)  # party id, bill id

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.party = DropdownField([])
        self.status = DropdownField([("", "Any status"), *((s, s) for s in _STATUSES)], "")
        self.due_from, self.due_to = OptionalDateField(), OptionalDateField()
        self.totals = QLabel()
        self.model = RowsModel(
            [("bill_no", "Bill No"), ("party_name", "Party"), ("bill_date", "Bill Date"), ("due_date", "Due Date"),
             ("total", "Bill Total"), ("paid", "Paid"), ("balance", "Balance"), ("days_overdue", "Days Overdue"),
             ("status", "Status")],
            self._fetch,
            page_size=100_000,  # the totals need every bill anyway
        )  # fmt: skip
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.pay_btn = QPushButton("Pay")
        self.pay_btn.clicked.connect(self.pay)
        self.pay_btn.setVisible(session.permissions.can("finance.make_payment", "add"))
        bar = QHBoxLayout()
        for text, widget in (("Party", self.party), ("Status", self.status), ("Due from", self.due_from),
                             ("to", self.due_to)):  # fmt: skip
            bar.addWidget(QLabel(text))
            bar.addWidget(widget)
        bar.addStretch(1)
        bar.addWidget(self.pay_btn)
        layout = QVBoxLayout(self)
        layout.addWidget(self.totals)
        layout.addLayout(bar)
        layout.addWidget(self.table)
        self.reload()
        for widget in (self.party, self.status, self.due_from, self.due_to):
            widget.changed.connect(self.model.reload)

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        rows, totals = queries.payables(
            self.conn,
            self.session,
            party_id=self.party.value() or None,
            status=self.status.value() or None,
            due_from=self.due_from.value(),
            due_to=self.due_to.value(),
        )
        self.totals.setText(
            f"Total We Owe: {display(totals['owed'])}    Due in 7 days: {display(totals['due_7_days'])}    "
            f"Overdue: {display(totals['overdue'])}"
        )
        for row in rows:
            for key in ("bill_date", "due_date"):
                row[key] = f"{date.fromisoformat(row[key]):%d-%m-%Y}" if row[key] else ""
        return rows[offset : offset + limit]

    def pay(self) -> None:
        index = self.table.currentIndex()
        if index.isValid():
            row = self.model.row(index.row())
            self.pay_requested.emit(row["party_id"], row["id"])

    def reload(self) -> None:
        chosen = self.party.value()
        self.party.set_options([("", "All parties"), *queries.choices(self.conn, "parties")])
        self.party.set_value(chosen or "")
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
