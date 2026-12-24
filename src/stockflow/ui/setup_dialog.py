"""First run: the Owner chooses the "(setting)" cells of the permission table (PERM-12, OQ-04, OQ-05).

Every box starts Off. They can be changed later in Admin > Roles and Permissions.
"""

from __future__ import annotations

from typing import Any

from PySide6.QtCore import Slot
from PySide6.QtWidgets import QCheckBox, QDialog, QLabel, QPushButton, QVBoxLayout, QWidget

from stockflow.domain.permissions import ACTIONS
from stockflow.services.user_admin_service import AdminGateway, RoleAdminService
from stockflow.ui.workers import Task, run_in_background

_BOOKS = ("finance.payables", "finance.receivables", "finance.party_ledger")
_PAY = tuple(
    f"payroll.{p}" for p in ("earnings", "advances", "salary_sheet", "contract_sheet", "pay_worker", "worker_ledger")
)
# (question, role, permission keys, actions granted when ticked)
QUESTIONS: tuple[tuple[str, str, tuple[str, ...], tuple[str, ...]], ...] = (
    (
        "A Manager may record payments and receipts",
        "manager",
        ("finance.make_payment", "finance.receive_payment"),
        ("view", "add"),
    ),
    ("A Manager may see payables, receivables and the party ledger", "manager", _BOOKS, ("view",)),
    ("A Viewer may see payables, receivables and the party ledger", "viewer", _BOOKS, ("view",)),
    ("A Manager may see the money cards on the Dashboard", "manager", ("dashboard.money_cards",), ("view",)),
    ("A Manager may see worker earnings, advances, pay sheets and ledgers", "manager", _PAY, ("view",)),
    ("A Viewer may see the money cards on the Dashboard", "viewer", ("dashboard.money_cards",), ("view",)),
    ("A Manager may see finance reports", "manager", ("reports.finance",), ("view",)),
    ("A Viewer may see finance reports", "viewer", ("reports.finance",), ("view",)),
)


class SetupDialog(QDialog):
    def __init__(self, gateway: AdminGateway | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.service = RoleAdminService(gateway)
        self._task: Task | None = None
        self.setWindowTitle("Choose what each role may do")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Tick what you want to allow. Everything unticked stays off."))
        self.boxes = [QCheckBox(question) for question, *_ in QUESTIONS]
        for box in self.boxes:
            layout.addWidget(box)
        self.save_btn = QPushButton("Save choices")
        self.save_btn.setProperty("primary", True)
        self.save_btn.clicked.connect(self.save)
        layout.addWidget(self.save_btn)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)

    def choices(self) -> dict[str, list[dict[str, Any]]]:
        """{role: permission rows to set} for the ticked questions."""
        rows: dict[str, list[dict[str, Any]]] = {}
        for box, (_, role, keys, actions) in zip(self.boxes, QUESTIONS, strict=True):
            if box.isChecked():
                granted = {f"can_{a}": a in actions for a in ACTIONS}
                rows.setdefault(role, []).extend({"sub_menu": key, **granted} for key in keys)
        return rows

    @Slot()
    def save(self) -> None:
        self.save_btn.setEnabled(False)
        chosen = self.choices()

        def work() -> None:
            for role, rows in chosen.items():
                self.service.set_permissions(role, rows, {}, "chosen at first-run setup")
            self.service.finish_setup()

        self._task = run_in_background(work, on_result=self._done, on_error=self._failed)

    @Slot(object)
    def _done(self, _result: object) -> None:
        self.accept()

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.save_btn.setEnabled(True)
        self.message.setText(message)
