"""Payroll 7.8: Final Settlement of a worker who leaves, and then making them inactive (FIN-69)."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable

from PySide6.QtWidgets import QPushButton

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services import books, masters
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS


class FinalSettlementPage(DocumentPage):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        self.inactive_btn: QPushButton | None = None
        super().__init__(conn, session, SPECS["final_settlement"], changed=changed)
        self.inactive_btn = QPushButton("Make worker inactive")
        self.inactive_btn.clicked.connect(self.make_inactive)
        self.buttons.addWidget(self.inactive_btn)
        self.save_btn.setText("Settle")
        self._set_mode()

    def _leaver(self) -> tuple[str, str] | None:
        """(worker, leaving date) of the open entry, if that worker can be made inactive now."""
        if not self.doc_id or not self.session.permissions.can("masters.employees", "edit"):
            return None
        row = self.service.get(self.doc_id)
        worker = row["data"].get("employee_id")
        found = self.conn.execute("SELECT active FROM employee WHERE id=?", (worker,)).fetchone()
        if row["status"] != "active" or not found or not found["active"] or books.worker_balance(self.conn, worker):
            return None
        return worker, row["data"]["date"]

    def _set_mode(self) -> None:
        super()._set_mode()
        if self.inactive_btn:
            self.inactive_btn.setVisible(self._leaver() is not None)

    def make_inactive(self) -> None:
        leaver = self._leaver()
        if leaver is None:
            return
        worker, left_on = leaver
        try:
            masters.MasterService(self.conn, self.session, masters.EMPLOYEE).update(
                worker, {"active": False, "leaving_date": left_on}
            )
        except DomainError as exc:
            self.message.setText(self.explain(exc))
            return
        self.new()
        self.message.setText("The worker is inactive")
        if self.changed:
            self.changed()
