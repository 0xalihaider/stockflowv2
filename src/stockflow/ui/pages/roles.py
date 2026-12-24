"""Admin > Roles and Permissions: copy a role, tick and untick (PRD v3 Part 14 §10.2). The Owner role is fixed."""

from __future__ import annotations

from collections.abc import Callable
from typing import Any

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QGridLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.menu import MENU
from stockflow.domain.permissions import ACTIONS, ALL_KEYS, EXTRA_KEYS, FLAGS
from stockflow.services.user_admin_service import OFFLINE, RoleAdminService
from stockflow.ui.workers import Task, run_in_background

_LABELS = {
    **{sub.key: f"{module.label} > {sub.label}" for module in MENU for sub in module.subs},
    **{module.key: module.label for module in MENU if not module.subs},
    **EXTRA_KEYS,
}
_FLAG_LABELS = {
    "override_credit_limit": "Override credit limit",
    "view_costs_profit": "See costs and profit",
    "view_salaries": "See salaries and pay rates",
    "approve_large_expense": "Approve large expenses",
    "lock_month": "Lock a month",
    "approve_advance": "Approve large advances",
    "manage_features": "Manage Feature Control",
    "manage_fields": "Manage Field Visibility",
    "edit_field_help": "Edit Field Help",
}


class RolesPage(QWidget):
    def __init__(self, service: RoleAdminService) -> None:
        super().__init__()
        self.service = service
        self.keys = list(ALL_KEYS)
        self._task: Task | None = None
        self._loaded = False
        self._busy = False
        self._roles: dict[str, dict[str, Any]] = {}

        self.roles = QComboBox()
        self.roles.currentIndexChanged.connect(self._show_role)
        self.new_name = QLineEdit()
        self.new_name.setPlaceholderText("Name of the new role")
        self.copy_btn = QPushButton("Copy this role")
        self.copy_btn.clicked.connect(self._copy)
        top = QHBoxLayout()
        for widget in (QLabel("Role"), self.roles, self.new_name, self.copy_btn):
            top.addWidget(widget)

        self.grid = QTableWidget(len(self.keys), 1 + len(ACTIONS))
        self.grid.setHorizontalHeaderLabels(["Module / sub-menu", "View", "Add", "Edit", "Cancel"])
        self.grid.verticalHeader().hide()
        self.grid.horizontalHeader().setSectionResizeMode(0, QHeaderView.ResizeMode.Stretch)
        self._cells: list[list[QTableWidgetItem]] = []  # [row][0 = label, 1.. = actions]
        for row, key in enumerate(self.keys):
            label = QTableWidgetItem(_LABELS[key])
            label.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.grid.setItem(row, 0, label)
            self._cells.append([label])
            for column in range(1, 1 + len(ACTIONS)):
                tick = QTableWidgetItem()
                tick.setCheckState(Qt.CheckState.Unchecked)
                self.grid.setItem(row, column, tick)
                self._cells[row].append(tick)

        self.flags = {flag: QCheckBox(_FLAG_LABELS[flag]) for flag in FLAGS}
        flag_row = QGridLayout()
        for i, check in enumerate(self.flags.values()):
            flag_row.addWidget(check, i // 5, i % 5)
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Reason (required, recorded in the Audit Log)")
        self.save_btn = QPushButton("Save permissions")
        self.save_btn.setProperty("primary", True)
        self.save_btn.clicked.connect(self._save)
        bottom = QHBoxLayout()
        bottom.addWidget(self.reason, 1)
        bottom.addWidget(self.save_btn)
        self.message = QLabel()
        self.message.setWordWrap(True)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.grid)
        layout.addLayout(flag_row)
        layout.addLayout(bottom)
        layout.addWidget(self.message)
        self._set_busy(False)
        if service.gateway is None:
            self.message.setText(OFFLINE)

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        if not self._loaded and self.service.gateway is not None:
            self._loaded = True
            self._run(self.service.list_roles, self._show_roles)

    def _run(self, fn: Callable[[], Any], then: Callable[[Any], None]) -> None:
        self._set_busy(True)
        self._task = run_in_background(fn, on_result=then, on_error=self._failed)

    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        editable = not busy and self.roles.currentData() not in (None, "owner")
        self.save_btn.setEnabled(editable)
        self.copy_btn.setEnabled(not busy and self.roles.currentData() is not None)

    @Slot(object)
    def _show_roles(self, roles: list[dict[str, Any]], select: str | None = None) -> None:
        current = select or self.roles.currentData()
        self._roles = {r["role"]: r for r in roles}
        self.roles.blockSignals(True)
        self.roles.clear()
        for role in roles:
            self.roles.addItem(role["name"], role["role"])
        self.roles.setCurrentIndex(max(self.roles.findData(current), 0))
        self.roles.blockSignals(False)
        self._show_role()
        self._set_busy(False)

    def _stored(self) -> tuple[dict[str, dict[str, Any]], dict[str, bool]]:
        role = self._roles[self.roles.currentData()]
        return {p["sub_menu"]: p for p in role["permissions"]}, role["flags"]

    @Slot()
    def _show_role(self) -> None:
        if self.roles.currentData() is None:
            return
        permissions, flags = self._stored()
        for row, key in enumerate(self.keys):
            stored = permissions.get(key, {})
            suffix = " (setting)" if stored.get("is_setting") else ""
            self._cells[row][0].setText(_LABELS[key] + suffix)
            for column, action in enumerate(ACTIONS, start=1):
                state = Qt.CheckState.Checked if stored.get(f"can_{action}") else Qt.CheckState.Unchecked
                self._cells[row][column].setCheckState(state)
        for flag, check in self.flags.items():
            check.setChecked(bool(flags.get(flag)))
        self._set_busy(self._busy)

    def changes(self) -> tuple[list[dict[str, Any]], dict[str, bool]]:
        """The rows and flags on screen that differ from what the server holds."""
        permissions, flags = self._stored()
        rows = []
        for row, key in enumerate(self.keys):
            ticks = {
                f"can_{a}": self._cells[row][c].checkState() == Qt.CheckState.Checked
                for c, a in enumerate(ACTIONS, start=1)
            }
            if any(ticks[k] != bool(permissions.get(key, {}).get(k)) for k in ticks):
                rows.append({"sub_menu": key, **ticks})
        return rows, {f: c.isChecked() for f, c in self.flags.items() if c.isChecked() != bool(flags.get(f))}

    def _save(self) -> None:
        role, reason = self.roles.currentData(), self.reason.text()
        rows, flags = self.changes()
        if not rows and not flags:
            self.message.setText("Nothing has changed.")
            return

        def work() -> list[dict[str, Any]]:
            self.service.set_permissions(role, rows, flags, reason)
            return self.service.list_roles()

        self._run(work, self._saved)

    @Slot(object)
    def _saved(self, roles: list[dict[str, Any]]) -> None:
        self.reason.clear()
        self.message.setText("Saved. Users of this role get the change at their next sign-in.")
        self._show_roles(roles)

    def _copy(self) -> None:
        source, name = self.roles.currentData(), self.new_name.text()

        def work() -> tuple[str, list[dict[str, Any]]]:
            role = self.service.copy_role(source, name)
            return role, self.service.list_roles()

        self._run(work, self._copied)

    @Slot(object)
    def _copied(self, result: tuple[str, list[dict[str, Any]]]) -> None:
        role, roles = result
        self.new_name.clear()
        self.message.setText("Role created. Tick what it may do, then save.")
        self._show_roles(roles, select=role)

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.message.setText(message)
        self._set_busy(False)
