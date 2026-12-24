"""Payroll 7.6: Create Salary Sheet, enter days and overtime, Post Sheet, unpost.

PY-23 (Pay Worker) adds "Pay" and "Pay all" here: the data it must write is in services/ops/salary_sheet.py.
"""

from __future__ import annotations

import sqlite3
from calendar import monthrange
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from PySide6.QtWidgets import QPushButton, QVBoxLayout

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services.ops import queries
from stockflow.ui.forms import DropdownField
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS
from stockflow.ui.pages.pay_worker import SheetPay

_INPUTS = ("days_present", "ot_hours", "bonus", "advance_deduction", "other_deduction")


def _months(today: date, extra: str | None = None) -> list[tuple[str, str]]:
    """This month and the 23 before it, newest first."""
    count = today.year * 12 + today.month - 1
    keys = [f"{(count - n) // 12}-{(count - n) % 12 + 1:02d}" for n in range(24)]
    if extra and extra not in keys:
        keys.append(extra)
    return [(k, f"{date.fromisoformat(k + '-01'):%b %Y}") for k in keys]


def _date_of(month: str) -> date:
    """The sheet is dated the last day of its month, or today while the month runs."""
    first = date.fromisoformat(month + "-01")
    return min(first.replace(day=monthrange(first.year, first.month)[1]), date.today())


class SalarySheetPage(DocumentPage):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        self.create_btn: QPushButton | None = None
        self.sheet_pay: SheetPay | None = None
        super().__init__(conn, session, SPECS["salary_sheet"], changed=changed)
        self.create_btn = QPushButton("Create Salary Sheet")
        self.create_btn.setProperty("primary", True)
        self.create_btn.clicked.connect(self.create_sheet)
        self.buttons.insertWidget(0, self.create_btn)
        self.save_btn.setText("Post Sheet")
        self.cancel_btn.setText("Unpost sheet")
        self.sheet_pay = SheetPay(self)
        box = self.box.layout()
        assert isinstance(box, QVBoxLayout)
        box.insertWidget(box.count() - 1, self.sheet_pay)
        self._set_mode()

    def default_of(self, f: Any) -> Any:
        return f"{date.today():%Y-%m}" if f.name == "month" else super().default_of(f)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        was, self._busy = self._busy, True
        field = self.form.field("month")
        assert isinstance(field, DropdownField) and self.grid is not None
        chosen = (data or {}).get("month") or field.value() or f"{date.today():%Y-%m}"
        field.set_options(_months(date.today(), chosen))
        field.set_value(chosen)
        options = queries.choices(self.conn, "employees")
        names = dict(self.conn.execute("SELECT id, name FROM employee").fetchall())
        listed = {key for key, _ in options}
        for line in (data or {}).get("lines") or []:  # a saved sheet still names a worker who has since left
            if line["employee_id"] not in listed:
                options.append((line["employee_id"], names.get(line["employee_id"], "?")))
        self.grid.model.columns[0].options[:] = options
        self._busy = was

    def data(self) -> dict[str, Any]:
        values = super().data()
        month = values.pop("month", None) or f"{date.today():%Y-%m}"
        return values | {"date": _date_of(month)}

    def _set_mode(self) -> None:
        super()._set_mode()
        if self.create_btn:
            self.create_btn.setVisible(self.doc_id is None and self.can_add)
        if self.sheet_pay:
            self.sheet_pay.refresh()

    def create_sheet(self) -> None:
        """One row for each salary worker of the month, with the days, overtime and deduction filled in."""
        assert self.grid is not None
        month = self.form.field("month").value()
        try:
            result, _ = self.service.preview("salary_sheet", {"date": _date_of(month)})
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
