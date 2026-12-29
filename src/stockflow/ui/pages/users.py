"""Admin > Users: add, reset password, change role, activate and deactivate. Users are never deleted (PERM-04)."""

from __future__ import annotations

from collections.abc import Callable
from datetime import datetime
from typing import Any

from PySide6.QtCore import Slot
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFormLayout,
    QGroupBox,
    QLabel,
    QLineEdit,
    QPushButton,
    QScrollArea,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.services.user_admin_service import OFFLINE, UserAdminService
from stockflow.ui.list_view import ListView
from stockflow.ui.responsive import FlowLayout
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background

# None = follow the Setting
LANGUAGES = ((None, "Default (Settings)"), ("en", "English"), ("ur", "Urdu"), ("both", "English and Urdu"))
HELP_ORDERS = ((None, "Default (Settings)"), ("en_first", "English first"), ("ur_first", "Urdu first"))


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
        ("employee", "Linked Employee"),
        ("language", "Language"),
    ]

    def __init__(self, service: UserAdminService) -> None:
        super().__init__()
        self.service = service
        self._task: Task | None = None
        self._loaded = False
        self._busy = False
        self._online = False  # True once the server has answered
        self._users: list[dict[str, Any]] = []
        self._rows: list[dict[str, Any]] = []
        self.model = RowsModel(self.COLUMNS, lambda off, lim: self._rows[off : off + lim])
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.selectionModel().selectionChanged.connect(self._selection_changed)
        self.list_view = ListView(self.table, title="Users", filters=[k for k, _ in self.COLUMNS if k == "active"])

        self.role = QComboBox()
        self.reason = QLineEdit()
        self.reason.setPlaceholderText("Reason (required, recorded in the Audit Log)")
        self.role_btn = QPushButton("Change role")
        self.role_btn.clicked.connect(self._change_role)
        self.active_btn = QPushButton("Deactivate")
        self.active_btn.clicked.connect(self._toggle_active)
        self.refresh_btn = QPushButton("Refresh")
        self.refresh_btn.clicked.connect(self.refresh)
        self.reset_password = QLineEdit()
        self.reset_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.reset_password.setPlaceholderText("Temporary password")
        self.reset_btn = QPushButton("Reset password")
        self.reset_btn.clicked.connect(self._reset_password)
        self.message = QLabel()
        self.message.setWordWrap(True)

        self.employee, self.language, self.help_order = QComboBox(), QComboBox(), QComboBox()
        for box, choices in ((self.language, LANGUAGES), (self.help_order, HELP_ORDERS)):
            for value, text in choices:
                box.addItem(text, value)
        self.profile_btn = QPushButton("Save employee and language")
        self.profile_btn.clicked.connect(self._save_profile)

        self.new_email, self.new_full_name = QLineEdit(), QLineEdit()
        self.new_user_name, self.new_phone, self.new_password = QLineEdit(), QLineEdit(), QLineEdit()
        self.new_password.setEchoMode(QLineEdit.EchoMode.Password)
        self.new_role = QComboBox()
        self.existing = QCheckBox("The sign-in already exists (made in the Supabase dashboard)")
        self.existing.toggled.connect(lambda on: self.new_password.setEnabled(not on))
        self.add_btn = QPushButton("Add user")
        self.add_btn.setProperty("primary", True)
        self.add_btn.clicked.connect(self._add_user)
        form = QFormLayout()
        rows: tuple[tuple[str, QWidget], ...] = (
            ("Email *", self.new_email),
            ("Full Name *", self.new_full_name),
            ("User Name *", self.new_user_name),
            ("Phone", self.new_phone),
            ("Role", self.new_role),
            ("Temporary password", self.new_password),
        )
        for label, field in rows:
            form.addRow(label, field)
        form.addRow(self.existing)
        form.addRow(self.add_btn)
        add_box = QGroupBox("New user")
        add_box.setLayout(form)

        actions = FlowLayout()
        for widget in (self.role, self.role_btn, self.active_btn, self.reason, self.refresh_btn):
            actions.addWidget(widget)
        body = QWidget()
        area = QScrollArea()  # a short laptop screen scrolls instead of cutting the form off
        area.setWidget(body)
        area.setWidgetResizable(True)
        area.setFrameShape(QScrollArea.Shape.NoFrame)
        QVBoxLayout(self).addWidget(area)
        layout = QVBoxLayout(body)
        layout.addWidget(self.list_view, 1)  # spare height goes to the list, not the filters
        layout.addLayout(actions)
        profile = FlowLayout()
        for label, box in (("Linked Employee", self.employee), ("Labels", self.language), ("Help", self.help_order)):
            profile.addLabelled(QLabel(label), box)
        profile.addWidget(self.profile_btn)
        layout.addLayout(profile)
        reset = FlowLayout()
        reset.addWidget(self.reset_password)
        reset.addWidget(self.reset_btn)
        layout.addLayout(reset)
        layout.addWidget(add_box)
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
        chosen = self.new_role.currentData()
        self.role.clear()
        self.new_role.clear()
        for role, name in names.items():
            self.role.addItem(name, role)
            self.new_role.addItem(name, role)
        self.new_role.setCurrentIndex(max(self.new_role.findData(chosen or "viewer"), 0))
        employees = {e["id"]: f"{e['code']} {e['name']}" for e in result.get("employees", ())}
        self.employee.clear()
        self.employee.addItem("(none)", None)
        for employee_id, text in employees.items():
            self.employee.addItem(text, employee_id)
        languages = dict(LANGUAGES)
        self._rows = [
            {
                **u,
                "role": names.get(u["role"], u["role"]),
                "active": "Yes" if u["active"] else "No",
                "last_login": _when(u["last_login_at"]),
                "employee": employees.get(u.get("linked_employee"), ""),
                "language": languages[u.get("label_language")],
            }
            for u in self._users
        ]
        self.model.reload()
        self.message.setText("")
        self._online = True
        self._set_busy(False)

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.message.setText(message)
        if message == OFFLINE:
            self._online = False
        self._set_busy(False)

    def selected(self) -> dict[str, Any] | None:
        rows = self.table.selectionModel().selectedRows()
        if not rows:
            return None
        wanted = self.model.row(rows[0].row())["user_id"]  # the list may be searched or sorted
        return next((u for u in self._users if u["user_id"] == wanted), None)

    def _change_role(self) -> None:
        user, role, reason = self.selected(), self.role.currentData(), self.reason.text()
        if user is not None:
            self._run(lambda: self.service.set_role(user["user_id"], role, reason), self._saved)

    def _save_profile(self) -> None:
        user, reason = self.selected(), self.reason.text()
        employee, language = self.employee.currentData(), self.language.currentData()
        order = self.help_order.currentData()
        if user is not None:
            self._run(lambda: self.service.set_profile(user["user_id"], employee, language, order, reason), self._saved)

    def _toggle_active(self) -> None:
        user, reason = self.selected(), self.reason.text()
        if user is not None:
            self._run(lambda: self.service.set_active(user["user_id"], not user["active"], reason), self._saved)

    @Slot(object)
    def _saved(self, _result: object) -> None:
        self.reason.clear()
        self.refresh()

    def _new_fields(self) -> dict[str, str]:
        return {
            "email": self.new_email.text(),
            "full_name": self.new_full_name.text(),
            "user_name": self.new_user_name.text(),
            "phone": self.new_phone.text(),
            "role": self.new_role.currentData(),
        }

    def _add_user(self) -> None:
        fields = self._new_fields()
        if self.existing.isChecked():
            self._run(lambda: self.service.link_user(**fields), self._added)
        else:
            password = self.new_password.text()
            self._run(lambda: self.service.add_user(password=password, **fields), self._added)

    @Slot(object)
    def _added(self, _result: object) -> None:
        for edit in (self.new_email, self.new_full_name, self.new_user_name, self.new_phone, self.new_password):
            edit.clear()
        self.refresh()

    def _reset_password(self) -> None:
        user, password, reason = self.selected(), self.reset_password.text(), self.reason.text()
        if user is not None:
            self._run(lambda: self.service.reset_password(user["user_id"], password, reason), self._reset_done)

    @Slot(object)
    def _reset_done(self, _result: object) -> None:
        self.reset_password.clear()
        self.reason.clear()
        self._set_busy(False)
        self.message.setText("Password reset. The user must change it at the next sign-in.")

    # -- state ------------------------------------------------------------------
    def _set_busy(self, busy: bool) -> None:
        self._busy = busy
        self.refresh_btn.setEnabled(not busy)
        self.add_btn.setEnabled(not busy and self._online)
        self._selection_changed()

    def _selection_changed(self, *_: object) -> None:
        user = self.selected()
        ready = user is not None and not self._busy
        self.role_btn.setEnabled(ready)
        self.active_btn.setEnabled(ready)
        self.profile_btn.setEnabled(ready and self._online)
        self.reset_btn.setEnabled(ready and self._online)
        if user is not None:
            self.active_btn.setText("Deactivate" if user["active"] else "Activate")
            self.role.setCurrentIndex(self.role.findData(user["role"]))
            for box, key in (
                (self.employee, "linked_employee"),
                (self.language, "label_language"),
                (self.help_order, "help_order"),
            ):
                box.setCurrentIndex(max(box.findData(user.get(key)), 0))
