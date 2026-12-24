"""Payroll 7.7: Create Pay Sheet for a period, Post Sheet, unpost, print the pay register (English / Urdu).

"Pay" and "Pay all" make Pay Worker entries (ui/pages/pay_worker.py).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date, timedelta
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtGui import QPageLayout
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QComboBox, QPushButton, QVBoxLayout

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services.letterhead import letterhead
from stockflow.services.ops import queries
from stockflow.ui import challan
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS
from stockflow.ui.pages.pay_worker import SheetPay

_INPUTS = ("advance_deduction", "other_deduction", "pay_now")


class ContractSheetPage(DocumentPage):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        self.create_btn: QPushButton | None = None
        self.sheet_pay: SheetPay | None = None
        super().__init__(conn, session, SPECS["contract_sheet"], changed=changed)
        self.create_btn = QPushButton("Create Pay Sheet")
        self.create_btn.setProperty("primary", True)
        self.create_btn.clicked.connect(self.create_sheet)
        self.buttons.insertWidget(0, self.create_btn)
        self.language = QComboBox()
        self.language.addItem("English", "en")
        self.language.addItem("اردو", "ur")
        self.language.setCurrentIndex(int(session.label_language == "ur"))
        self.print_btn = QPushButton("Print")
        self.print_btn.clicked.connect(lambda: self.print_sheet())
        self.buttons.addWidget(self.print_btn)
        self.buttons.addWidget(self.language)
        self.save_btn.setText("Post Sheet")
        self.cancel_btn.setText("Unpost sheet")
        self.sheet_pay = SheetPay(self)
        box = self.box.layout()
        assert isinstance(box, QVBoxLayout)
        box.insertWidget(box.count() - 1, self.sheet_pay)
        self._set_mode()

    def default_of(self, f: Any) -> Any:
        return date.today() - timedelta(days=6) if f.name == "period_from" else super().default_of(f)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        assert self.grid is not None
        options = queries.choices(self.conn, "employees")
        names = self._names()
        listed = {key for key, _ in options}
        for line in (data or {}).get("lines") or []:  # a saved sheet still names a worker who has since left
            if line["employee_id"] not in listed:
                options.append((line["employee_id"], names.get(line["employee_id"], "?")))
        self.grid.model.columns[0].options[:] = options

    def data(self) -> dict[str, Any]:
        # Pay Now follows Net Payable again once a deduction or the period changes
        if self.grid:
            period = (self.form.field("period_from").value(), self.form.field("period_to").value())
            for row in self.grid.model.rows:
                basis = (row.get("advance_deduction"), row.get("other_deduction"), *period)
                if row.setdefault("_basis", basis) != basis:
                    row["_basis"], row["pay_now"] = basis, None
        return super().data()

    def show_values(self, data: dict[str, Any]) -> None:
        super().show_values(data)
        assert self.grid is not None
        for number, line in enumerate((data.get("lines") or [])[: self.grid.model.rowCount()]):
            if self.grid.model.rows[number].get("pay_now") is None and line.get("pay_now") is not None:
                self.grid.model.set_linked(number, "pay_now", Decimal(line["pay_now"]))

    def _set_mode(self) -> None:
        super()._set_mode()
        if self.create_btn:
            self.create_btn.setVisible(self.doc_id is None and self.can_add)
            self.print_btn.setVisible(self.doc_id is not None)
            self.language.setVisible(self.doc_id is not None)
        if self.sheet_pay:
            self.sheet_pay.refresh()

    def create_sheet(self) -> None:
        """One row for each contract worker with unpaid earnings, the suggested deduction filled in."""
        assert self.grid is not None
        asked = {name: self.form.field(name).value() for name in ("date", "period_from", "period_to")}
        try:
            result, _ = self.service.preview("contract_sheet", asked)
        except DomainError as exc:
            self.message.setText(self.explain(exc))
            return
        self._busy = True
        self.grid.model.clear()
        for line in self.lines_of(result):
            for name in _INPUTS:
                if line.get(name) is not None:
                    line[name] = Decimal(str(line[name]))
            self.grid.add_line(line)
        self._busy = False
        self._preview()

    def _names(self) -> dict[str, str]:
        return dict(self.conn.execute("SELECT id, name FROM employee").fetchall())

    def print_data(self) -> dict[str, Any] | None:
        """The saved sheet as this user may see it; None if it is not posted."""
        if not self.doc_id:
            return None
        row = self.service.get(self.doc_id)
        if row["status"] != "active":
            return None
        names = self._names()
        lines = [x | {"worker": names.get(x.get("employee_id", ""), "")} for x in row["data"].get("lines") or []]
        return row["data"] | {"doc_no": row["doc_no"], **letterhead(self.conn), "lines": lines}

    def print_sheet(self, to_pdf: Path | None = None) -> None:
        data = self.print_data()
        if data is None:
            self.message.setText("Post the sheet first")
            return
        language = self.language.currentData()
        printer = challan.printer_for(to_pdf)
        printer.setPageOrientation(QPageLayout.Orientation.Landscape)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, lambda d: challan.contract_html(d, language))
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")
