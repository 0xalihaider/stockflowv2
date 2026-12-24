"""Payroll 7.3: the daily attendance grid. A new day starts with every active salary worker Present."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import replace
from datetime import date
from typing import Any

from stockflow.domain.session import Session
from stockflow.services.ops import earnings, queries
from stockflow.services.ops.attendance import saved_day
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS


class AttendancePage(DocumentPage):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        spec = SPECS["attendance"]
        columns = (replace(spec.columns[0], options=[]), *spec.columns[1:])  # its own list, filled below
        super().__init__(conn, session, replace(spec, columns=columns), changed=changed)
        self.form.field("date").changed.connect(self._date_changed)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if self.grid is None:
            return
        options = queries.choices(self.conn, "employees")
        names = dict(self.conn.execute("SELECT id, name FROM employee").fetchall())
        listed = {key for key, _ in options}
        for line in (data or {}).get("lines") or []:  # a saved day still names a worker who has since left
            if line["employee_id"] not in listed:
                options.append((line["employee_id"], names.get(line["employee_id"], "?")))
        self.grid.model.columns[0].options[:] = options

    def new(self) -> None:
        super().new()
        self._show_day(date.today())

    def _date_changed(self) -> None:
        if self._busy:
            return
        day = self.form.field("date").value()
        super().new()
        self._busy = True
        self.form.field("date").set_value(day)
        self._busy = False
        self._show_day(day)

    def _show_day(self, day: date) -> None:
        """The saved day if there is one, else the salary workers to mark."""
        found = saved_day(self.conn, day)
        if found:
            self.load(found["id"])
            return
        assert self.grid is not None
        was, self._busy = self._busy, True
        self.grid.model.clear()
        for worker_id, _ in queries.choices(self.conn, "employees"):
            if earnings.contract_worker(self.conn, worker_id, day) is None:
                self.grid.add_line({"employee_id": worker_id, "attendance_status": "Present"})
        self._busy = was
        self._preview()
