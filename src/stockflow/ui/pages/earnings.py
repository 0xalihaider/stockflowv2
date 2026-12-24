"""Payroll 7.4: the read-only Contract Earnings list and, beside it, the Earning Adjustment form (FIN-64)."""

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
from stockflow.services.ops import earnings
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS
from stockflow.ui.rows_model import RowsModel

_NAMES = {
    "date_text": "entry_date",
    "worker": "employee_id",
    "source_text": "source",
    "source_no": "source",
    "quality": "quality_id",
}


class EarningsList(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.detail: DetailView | None = None
        self.model = RowsModel(
            [("date_text", "Date"), ("worker", "Worker"), ("source_text", "Source"), ("source_no", "Entry"),
             ("quality", "Quality"), ("grade", "Grade"), ("quantity", "Quantity"), ("rate", "Rate"),
             ("amount", "Amount"), ("paid_on", "Paid? (on which payment)")],
            lambda offset, limit: earnings.earning_lines(conn, session, offset, limit),
        )  # fmt: skip
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._clicked)
        self.table.activated.connect(self._clicked)
        help = ScreenHelp(conn, session, "worker_earning")
        HelpHeader(self.table, help, ["entry_date", "employee_id", "source", "source", "quality_id", "grade",
                                      "quantity", "rate", "amount", "paid_on"])  # fmt: skip
        self.list_view = ListView(
            self.table,
            title="Contract Earnings",
            gone=lambda: hidden(conn, session, "worker_earning"),
            names=_NAMES,
            date_key="date_text",
            filters=("worker", "source_text", "source_no"),
            totals=("amount",),
            numbers=("quantity", "rate"),
        )
        QVBoxLayout(self).addWidget(self.list_view)
        self.model.reload()

    def _clicked(self, index: QModelIndex) -> None:
        """The source entry's Detail View."""
        show_detail(
            self,
            self.conn,
            self.session,
            rows_of(self.model, lambda row: Ref(DOCUMENT, row["source_id"])),
            index.row(),
        )

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.model.reload()
        super().showEvent(event)


class EarningsPage(QTabWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        *,
        store: Path | None = None,
        changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.entries = EarningsList(conn, session)
        self.form = DocumentPage(conn, session, SPECS["earning_adjustment"], store=store, changed=changed)
        self.addTab(self.entries, "Earnings")
        self.addTab(self.form, "Earning Adjustment")
        if session.role not in ("owner", "accountant"):  # PERM-19
            self.setTabVisible(1, False)

    def load(self, doc_id: str) -> None:
        self.setCurrentWidget(self.form)
        self.form.load(doc_id)

    def reload(self) -> None:
        current: Any = self.currentWidget()
        current.model.reload()
