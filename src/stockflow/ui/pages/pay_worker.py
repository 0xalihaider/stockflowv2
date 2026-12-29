"""Payroll 7.8: pay one worker and print the slip (English / Urdu). `SheetPay` is "Pay" / "Pay all" on the two
pay sheet pages: one Pay Worker entry for each worker."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import QComboBox, QDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.letterhead import letterhead
from stockflow.services.ops import NeedsConfirmation, pay_worker, queries
from stockflow.services.ops.earnings import paid_marks
from stockflow.ui import challan, freshness
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.final_settlement import FinalSettlementPage
from stockflow.ui.pages.operations import SPECS


class PayWorkerPage(DocumentPage):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        self.print_btn: QPushButton | None = None
        super().__init__(conn, session, SPECS["pay_worker"], changed=changed)
        self.language = QComboBox()
        self.language.addItem("English", "en")
        self.language.addItem("اردو", "ur")
        self.language.setCurrentIndex(int(session.label_language == "ur"))
        self.print_btn = QPushButton("Print slip")
        self.print_btn.clicked.connect(lambda: self.print_slip())
        self.buttons.addWidget(self.print_btn)
        self.buttons.addWidget(self.language)
        self.settlement: QDialog | None = None
        self.settle_btn = QPushButton("Final Settlement")
        self.settle_btn.clicked.connect(self.final_settlement)
        self.settle_btn.setVisible(session.permissions.has_flag("view_salaries"))
        self.buttons.addWidget(self.settle_btn)
        self.save_btn.setText("Pay")
        self._set_mode()

    def final_settlement(self) -> None:
        self.settlement = QDialog(self)
        self.settlement.setWindowTitle("Final Settlement")
        self.settlement.resize(1100, 700)
        page = FinalSettlementPage(self.conn, self.session, changed=self._entry_changed)
        QVBoxLayout(self.settlement).addWidget(page)
        self.settlement.show()

    def _set_mode(self) -> None:
        super()._set_mode()
        if self.print_btn:
            self.print_btn.setVisible(self.doc_id is not None)
            self.language.setVisible(self.doc_id is not None)

    def _preview(self) -> None:
        super()._preview()
        if not self._busy:
            self._show_entries()

    def _show_entries(self) -> None:
        """The earnings and adjustments not yet paid."""
        worker = None if self.doc_id else self.form.field("employee_id").value()
        if not worker or not self.session.permissions.has_flag("view_salaries"):
            self.extra_info.setText("")
            return
        marks = paid_marks(self.conn, [worker])
        rows = self.conn.execute(
            "SELECT id, entry_date, kind, source_no FROM worker_line_live WHERE employee_id=? "
            "ORDER BY entry_date, created_at, id",
            (worker,),
        ).fetchall()
        self.extra_info.setText(
            "\n".join(
                f"{date.fromisoformat(r['entry_date']):%d-%m-%Y}  {r['source_no']}  "
                f"{r['kind'].capitalize()}  {display(marks[r['id']][1])}"
                for r in rows
                if r["id"] in marks and marks[r["id"]][1] > 0
            )
        )

    def print_data(self) -> dict[str, Any] | None:
        """The saved payment as this user may see it; None if it is not posted."""
        if not self.doc_id:
            return None
        row = self.service.get(self.doc_id)
        if row["status"] != "active":
            return None
        return pay_worker.slip(self.conn, self.session, row) | letterhead(self.conn)

    def print_slip(self, to_pdf: Path | None = None) -> None:
        data = self.print_data()
        if data is None:
            self.message.setText("Only a posted payment has a slip")
            return
        language = self.language.currentData()
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, lambda d: challan.pay_slip_html(d, language))
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")


class SheetPay(QWidget):
    """ "Pay" (the selected row) and "Pay all" of a posted sheet, from the account picked here."""

    def __init__(self, page: DocumentPage) -> None:
        super().__init__()
        self.page = page
        self.account = QComboBox()
        self.pay_btn, self.all_btn = QPushButton("Pay"), QPushButton("Pay all")
        self.pay_btn.setProperty("primary", True)
        self.pay_btn.clicked.connect(lambda: self.pay(selected=True))
        self.all_btn.clicked.connect(lambda: self.pay(selected=False))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        for widget in (QLabel("Paid From"), self.account, self.pay_btn, self.all_btn):
            row.addWidget(widget)
        row.addStretch(1)

    def refresh(self) -> None:
        page = self.page
        shown = page.doc_id is not None and page.session.permissions.can("payroll.pay_worker", "add")
        if shown:
            shown = page.service.get(str(page.doc_id))["status"] == "active"
        if shown:
            chosen = self.account.currentData()
            self.account.clear()
            for key, label in queries.choices(page.conn, "accounts"):
                self.account.addItem(label, key)
            self.account.setCurrentIndex(max(0, self.account.findData(chosen)))
            freshness.mark(self.account)
        self.setVisible(bool(shown))

    def _workers(self, selected: bool) -> list[str]:
        assert self.page.grid is not None
        rows = self.page.grid.model.rows
        if selected:
            number = self.page.grid.view.currentIndex().row()
            rows = rows[number : number + 1] if number >= 0 else []
        return [row["employee_id"] for row in rows if row.get("employee_id")]

    def pay(self, *, selected: bool) -> None:
        page, sheet_id = self.page, self.page.doc_id
        workers = self._workers(selected)
        if not sheet_id or not workers:
            page.message.setText("Select the row of a worker first")
            return
        entries, warnings = [], []
        try:
            for worker in workers:
                due = pay_worker.due_now(page.conn, sheet_id, worker)
                if due <= 0:
                    continue
                data = {
                    "employee_id": worker,
                    "paid_from": self.account.currentData(),
                    "amount": str(due),
                    "sheet_id": sheet_id,
                }
                warnings += page.service.preview("pay_worker", data)[1]
                entries.append(data)
        except DomainError as exc:
            page.message.setText(page.explain(exc))
            return
        if not entries:
            page.message.setText("Nothing is left to pay")
            return
        if warnings and not page.confirm(list(dict.fromkeys(warnings))):
            return
        self.pay_btn.setEnabled(False)
        self.all_btn.setEnabled(False)
        done, said = 0, ""
        try:
            for data in entries:
                try:
                    page.service.save("pay_worker", data)
                except NeedsConfirmation as asked:  # a warning that only the earlier payments bring
                    if not page.confirm(asked.warnings):
                        break
                    page.service.save("pay_worker", data, accept_warnings=True)
                done += 1
        except DomainError as exc:  # each worker is one entry: those already paid stay paid
            said = f"; stopped: {page.explain(exc)}"
        finally:
            self.pay_btn.setEnabled(True)
            self.all_btn.setEnabled(True)
        page.load(sheet_id)
        page.message.setText(f"Paid {done} of {len(entries)}{said}")
        page.model.reload()
        if page.changed:
            page.changed()
