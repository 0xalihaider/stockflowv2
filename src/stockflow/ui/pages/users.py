"""Admin > Users: list, change role, activate and deactivate. Users are never deleted (PERM-04)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from PySide6.QtCore import Slot
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.services.user_admin_service import OFFLINE, UserAdminService
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background


def _when(value: str | None) -> str:
    return datetime.fromisoformat(value).astimezone().strftime("%d-%m-%Y %H:%M") if value else ""


class UsersPage(QWidget):
    COLUMNS = [
        ("user_name", "User Name"),
        ("full_name", "Full Name"),
        ("email", "Email"),
        ("role", "Role"),
        ("active", "Active"),
        ("last_login", "Last Login"),
    ]

    def __init__(self, service: UserAdminService) -> None:
        super().__init__()
        self.service = service
        self._task: Task | None = None
        self._loaded = False
        self._users: list[dict[str, Any]] = []
        self._rows: list[dict[str, Any]] = []
        self.model = RowsModel(self.COLUMNS, lambda off, lim: self._rows[off : off + lim])
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.selectionModel().selectionChanged.connect(self._selection_changed)

        self.role = QComboBox()
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Reason (required, recorded in the Audit Log)")
        self.role_btn = QPushButton("Change role")
        self.role_btn.clicked.connect(self._change_role)
        self.active_btn = QPushButton("Deactivate")
        self.active_btn.clicked.connect(self._toggle_active)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        self.message = QLabel()
        self.message.setWordWrap(True)

        actions = QHBoxLayout()
        for widget in (self.role, self.role_btn, self.active_btn, self.reason, self.refresh_btn):
            actions.addWidget(widget, 1 if widget is self.reason else 0)
        layout = QVBoxLayout(self)
        layout.addWidget(self.table)
        layout.addLayout(actions)
        layout.addWidget(self.message)
        self._set_busy(False)
        if service.gateway is None:
            self.message.setText(OFFLINE)
            self.refresh_btn.setEnabled(False)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._loaded and self.service.gateway is not None:
            self.refresh()

    # -- loading and actions (all server calls in background tasks) --------------
    def _run(self, fn: Callable[[], Any], then: Callable[[Any], None]) -> None:
        self._set_busy(True)
        self._task = run_in_background(fn, on_result=then, on_error=self._failed)

    @Slot()
    def refresh(self) -> None:
        self._loaded = True
        self.message.setText("Loading...")
        self._run(self.service.list_users, self._show)

    @Slot(object)
    def _show(self, result: dict[str, Any]) -> None:
        self._users = result["users"]
        names = {r["role"]: r["name"] for r in result["roles"]}
        self.role.clear()
        for role, name in names.items():
            self.role.addItem(name, role)
        self._rows = [
            {
                **u,
                "role": names.get(u["role"], u["role"]),
                "active": "Yes" if u["active"] else "No",
                "last_login": _when(u["last_login_at"]),
            }
            for u in self._users
        ]
        self.model.reload()
        self.message.setText("")
        self._set_busy(False)

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.message.setText(message)
        self._set_busy(False)

    def selected(self) -> dict[str, Any] | None:
        rows = self.table.selectionModel().selectedRows()
        return self._users[rows[0].row()] if rows else None

    def _change_role(self) -> None:
        user, role, reason = self.selected(), self.role.currentData(), self.reason.text()
        if user is not None:
            self._run(lambda: self.service.set_role(user["user_id"], role, reason), self._saved)

    def _toggle_active(self) -> None:
        user, reason = self.selected(), self.reason.text()
        if user is not None:
            self._run(lambda: self.service.set_active(user["user_id"], not user["active"], reason), self._saved)

    @Slot(object)
    def _saved(self, _result: object) -> None:
        self.reason.clear()
        self.refresh()

    # -- state ------------------------------------------------------------------
    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.refresh_btn.setEnabled(not busy)
        self._selection_changed()

    def _selection_changed(self, *_: object) -> None:
        user = self.selected()
        ready = user is not None and not self._busy
        self.role_btn.setEnabled(ready)
        self.active_btn.setEnabled(ready)
        if user is not None:
            self.active_btn.setText("Deactivate" if user["active"] else "Activate")
            self.role.setCurrentIndex(self.role.findData(user["role"]))
