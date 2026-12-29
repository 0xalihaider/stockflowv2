"""Payables (§5.1): every bill to pay, with filters, totals and a Pay button."""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from PySide6.QtCore import QModelIndex, Qt, Signal
from PySide6.QtGui import QKeySequence, QShortcut, QShowEvent
from PySide6.QtWidgets import QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.field_service import books_warning, hidden
from stockflow.services.ops import queries
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.forms import DropdownField, OptionalDateField
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.responsive import FlowLayout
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
        columns = [
            ("bill_no", "Bill No"), ("party_name", "Party"), ("bill_date", "Bill Date"), ("due_date", "Due Date"),
            ("total", "Bill Total"), ("paid", "Paid"), ("balance", "Balance"), ("days_overdue", "Days Overdue"),
            ("status", "Status"),
        ]  # fmt: skip
        self._all_rows: list[dict[str, Any]] = []
        self.model = RowsModel(columns, self._fetch, page_size=500)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        help = ScreenHelp(conn, session, "payables")
        HelpHeader(
            self.table, help, [key for key, _ in columns],
        )  # fmt: skip
        self.list_view = ListView(
            self.table,
            title="Payables",
            gone=lambda: hidden(conn, session, "payables"),
            totals=("total", "paid", "balance"),
        )
        self.detail: DetailView | None = None
        self.table.doubleClicked.connect(self._open)  # one click selects the bill for Pay
        QShortcut(
            QKeySequence(Qt.Key.Key_Return), self.table, context=Qt.ShortcutContext.WidgetShortcut
        ).activated.connect(lambda: self._open(self.table.currentIndex()))
        self.pay_btn = QPushButton("Pay")
        self.pay_btn.setProperty("primary", True)
        self.pay_btn.clicked.connect(self.pay)
        self.pay_btn.setVisible(session.permissions.can("finance.make_payment", "add"))
        bar = FlowLayout()
        for name, text, widget in (("party_name", "Party", self.party), ("status", "Status", self.status),
                                   ("due_date", "Due from", self.due_from),
                                   ("due_date", "to", self.due_to)):  # fmt: skip
            bar.addLabelled(help.labelled(name, text, widget)[0], widget)
        bar.addWidget(self.pay_btn)
        layout = QVBoxLayout(self)
        layout.addWidget(self.totals)
        layout.addLayout(bar)
        layout.addWidget(self.list_view, 1)  # spare height goes to the list, not the filters
        self.reload()
        for widget in (self.party, self.status, self.due_from, self.due_to):
            widget.changed.connect(self.model.reload)

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        if not offset:
            rows, totals = queries.payables(
                self.conn,
                self.session,
                party_id=self.party.value() or None,
                status=self.status.value() or None,
                due_from=self.due_from.value(),
                due_to=self.due_to.value(),
            )
            self.totals.setText(
                f"Total Payable: {display(totals['owed'])}    Due in 7 days: {display(totals['due_7_days'])}    "
                f"Overdue: {display(totals['overdue'])}"
                if totals  # withheld when the balance is hidden (PERM-15)
                else ""
            )
            if warning := books_warning(self.conn, self.session):
                self.totals.setText(f"{warning}\n{self.totals.text()}".strip())
            for row in rows:
                for key in ("bill_date", "due_date"):
                    if key in row:
                        row[key] = f"{date.fromisoformat(row[key]):%d-%m-%Y}" if row[key] else ""
            self._all_rows = rows
        return self._all_rows[offset : offset + limit]

    def _open(self, index: QModelIndex) -> None:
        """The entry that made the bill; Prev/Next follow the filtered list."""
        show_detail(
            self,
            self.conn,
            self.session,
            rows_of(self.model, self._entry_of),
            index.row(),
            pay=self.pay_requested.emit,
            changed=self.reload,
        )

    def _entry_of(self, row: dict[str, Any]) -> Ref:
        bill = self.conn.execute("SELECT source_id FROM bill WHERE id=?", (row["id"],)).fetchone()
        return Ref(DOCUMENT, bill["source_id"] if bill else row["id"])  # a debit note row is the note itself

    def pay(self) -> None:
        index = self.table.currentIndex()
        if index.isValid():
            row = self.model.row(index.row())
            if row.get("status") == "Debit note":
                return
            self.pay_requested.emit(row["party_id"], row["id"])

    def reload(self) -> None:
        chosen = self.party.value()
        self.party.blockSignals(True)  # refilling the list must not read the bills once per step
        try:
            self.party.set_options([("", "All parties"), *queries.choices(self.conn, "parties")])
            self.party.set_value(chosen or "")
        finally:
            self.party.blockSignals(False)
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
