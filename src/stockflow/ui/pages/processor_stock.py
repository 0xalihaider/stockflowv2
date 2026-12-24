"""Stock at Processors and Reconciliation (Part 7 §3.5): one row for each issue, and the printable statement."""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QCheckBox, QHBoxLayout, QLabel, QPushButton, QTableView, QVBoxLayout, QWidget

from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.ops import processor_stock, queries
from stockflow.ui import challan
from stockflow.ui.forms import DropdownField
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.rows_model import RowsModel

_COLUMNS = [
    ("party_name", "Processor"), ("doc_no", "Issue"), ("doc_date", "Sent On"), ("sent", "Sent (m)"),
    ("good_m", "Good"), ("rejected_m", "Rejected"), ("returned", "Returned"), ("fents", "Fents"), ("loss", "Loss"),
    ("still", "Still at Processor"), ("days_out", "Days Out"), ("expected_back", "Expected Back"),
    ("status", "Status"),
]  # fmt: skip


def _shown(value: Any) -> Any:
    if isinstance(value, date):
        return f"{value:%d-%m-%Y}"
    return display(value) if isinstance(value, Decimal) else value


class ProcessorStockPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.party = DropdownField([])
        self.open_only = QCheckBox("Only cloth still out")
        self.open_only.setChecked(True)
        self.print_btn = QPushButton("Print statement")
        self.print_btn.clicked.connect(lambda: self.print_statement())
        self.message = QLabel()
        self._all_rows: list[dict[str, Any]] = []
        self.model = RowsModel(_COLUMNS, self._fetch, page_size=500)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.doubleClicked.connect(self._open)
        self.list_view = ListView(self.table, title="Stock at Processors", gone=frozenset, totals=("sent", "still"))
        bar = QHBoxLayout()
        bar.addWidget(QLabel("Processor"))
        bar.addWidget(self.party)
        bar.addWidget(self.open_only)
        bar.addStretch(1)
        bar.addWidget(self.print_btn)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.message)
        layout.addWidget(self.list_view)
        self.reload()
        self.party.changed.connect(self.model.reload)
        self.open_only.toggled.connect(lambda _on: self.model.reload())

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        if not offset:
            found = processor_stock.rows(
                self.conn, self.session, party_id=self.party.value() or None, open_only=self.open_only.isChecked()
            )
            old = sum(x["overdue"] for x in found)
            self.message.setText(f"{old} issue(s) out for longer than the alert days" if old else "")
            self._all_rows = [{k: _shown(v) for k, v in row.items()} for row in found]
        return self._all_rows[offset : offset + limit]

    def _open(self, index: QModelIndex) -> None:
        refs = rows_of(self.model, lambda row: Ref(DOCUMENT, row["id"]))
        show_detail(self, self.conn, self.session, refs, index.row(), changed=self.reload)

    def print_statement(self, to_pdf: Path | None = None) -> None:
        party_id = self.party.value()
        if not party_id:
            self.message.setText("Choose a processor first")
            return
        data = processor_stock.statement(self.conn, self.session, party_id)
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, challan.statement_html)
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")

    def reload(self) -> None:
        chosen = self.party.value()
        self.party.set_options([("", "All processors"), *queries.choices(self.conn, "processors")])
        self.party.set_value(chosen or "")
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
