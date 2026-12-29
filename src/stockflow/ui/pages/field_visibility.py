"""Admin > Field Visibility (PRD v3 Part 14 §10.3; Part 4 §4.2; PERM-13, PERM-14, PERM-16, CC-68). Owner only.

Rules of a role, or exceptions of one user. Changes are held on the page until Save. What may not be saved comes
from `domain.fields.refusal`, the same guard FieldService and sf_set_field_rule apply. Custom roles and users who
never signed in on this PC are offered once the server has listed them.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from PySide6.QtCore import Qt, Slot
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QAbstractItemView,
    QButtonGroup,
    QComboBox,
    QDialog,
    QFormLayout,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QRadioButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.fields import FIELDS, LEVELS, State, refusal, resolve
from stockflow.domain.permissions import ROLES, builtin
from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.field_service import FieldService
from stockflow.services.party_service import PARTY
from stockflow.services.settings_service import read
from stockflow.services.user_admin_service import RoleAdminService, UserAdminService
from stockflow.ui.pages import stock_page
from stockflow.ui.pages.operations import SPECS
from stockflow.ui.workers import Task, run_in_background

_HEADERS = ["Field", "Editable", "View only", "Hidden", "Default if hidden", "Set by"]
_NOTE, _SOURCE = 4, 5
_DEFAULTS = {
    "account_type": "The account's type",
    "bags_weight": "Worked out from the bags",
    "grade_a": "Grade A",
    "next_lot_no": "The next lot number",
    "ordered_ends": "The ends ordered",
    "own": "Own",
    "party_credit_days": "The party's credit days",
    "party_default_rate": "The party's default rate",
    "per_beam": "Per beam",
    "quality_ends": "The quality's ends",
    "setting_pick_rate_unit": "The unit in Settings",
    "setting_weight_per_bag": "The weight per bag in Settings",
    "setting_wastage_pct": "The wastage % in Settings",
    "setting_tana_crimp_pct": "The tana crimp % in Settings",
    "setting_bana_crimp_pct": "The bana crimp % in Settings",
    "tana_store": "Tana store",
    "company": "Company",
    "zero": "0",
}
_SOURCES = {"user": "User exception", "role": "Role rule", "reveal": "Hidden with another field", "default": "Default"}


def title_of(name: str) -> str:
    return name.removesuffix("_id").replace("_", " ").title()


def field_labels() -> dict[str, str]:
    """The labels the screens themselves use; a key none of them names is titled from the key."""
    found: dict[str, str] = {}
    for view in (v for v in vars(stock_page).values() if isinstance(v, stock_page.View)):
        screen = view.key.split(".", 1)[1]
        found |= {f"{screen}.{c[0]}": c[1] for c in view.columns}
    for master in [*masters.MASTERS.values(), PARTY]:
        found |= {f"{master.entity}.{f.name}": f.label for f in master.fields}
    for screen, spec in SPECS.items():
        pairs = [(c.name, c.label) for c in spec.columns] + list(spec.summary)
        pairs += [(f.name, f.label) for f in spec.fields]
        found |= {f"{screen}.{name}": label for name, label in pairs}
    return found


class FieldVisibilityPage(QWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        *,
        roles: RoleAdminService | None = None,
        users: UserAdminService | None = None,
    ) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = FieldService(conn, session)
        self._roles_service, self._users_service = roles, users
        self._task: Task | None = None
        self._asked = False
        self.allowed = session.role == "owner" and session.permissions.has_flag("manage_fields")
        self.labels = field_labels()
        self.pending: dict[str, str | None] = {}  # field key -> level of the shown target; None removes the rule
        self._role_names = {r: r.title() for r in ROLES}
        self._flags = {r: builtin(r).flags for r in ROLES}
        self._users: dict[str, tuple[str, str]] = {  # user id -> (name, role)
            r["user_id"]: (r["full_name"], r["role"])
            for r in conn.execute("SELECT user_id, full_name, role FROM session_profile")
        }
        for user_id, (_, role) in self._users.items():  # a custom role one of them has, before the server is asked
            if role not in self._role_names:
                self._role_names[role] = title_of(role)
                found = conn.execute("SELECT flag FROM flag_cache WHERE user_id=?", (user_id,))
                self._flags[role] = frozenset(r["flag"] for r in found)
        self._radios: dict[str, dict[str, QRadioButton]] = {}
        self._groups: list[QButtonGroup] = []

        self.screen_box, self.role, self.user, self.copy_source = QComboBox(), QComboBox(), QComboBox(), QComboBox()
        for screen in dict.fromkeys(key.split(".", 1)[0] for key in FIELDS):
            self.screen_box.addItem(title_of(screen), screen)
        self._fill_targets()
        self.role.setCurrentIndex(self.role.findData("manager"))
        top = QHBoxLayout()
        for text, combo in (("Screen", self.screen_box), ("Role", self.role), ("User exception", self.user)):
            top.addWidget(QLabel(text))
            top.addWidget(combo, 1)

        self.table = QTableWidget(0, len(_HEADERS))
        self.table.setHorizontalHeaderLabels(_HEADERS)
        self.table.verticalHeader().hide()
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        header = self.table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        header.setSectionResizeMode(_NOTE, QHeaderView.ResizeMode.Stretch)

        self.warning = QLabel()
        self.warning.setWordWrap(True)
        self.warning.setStyleSheet("color: #8a5300")
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.copy_btn = QPushButton("Copy from role")
        self.copy_btn.clicked.connect(self._copy)
        self.reset_btn = QPushButton("Reset")
        self.reset_btn.setToolTip("Remove the rules of the selected rows, or of the whole screen")
        self.reset_btn.clicked.connect(self._reset)
        self.preview_btn = QPushButton("Preview")
        self.preview_btn.clicked.connect(lambda: self.preview().open())
        self.save_btn = QPushButton("Save")
        self.save_btn.setProperty("primary", True)
        self.save_btn.clicked.connect(self._save)
        bottom = QHBoxLayout()
        for widget in (self.copy_source, self.copy_btn, self.reset_btn, self.preview_btn):
            bottom.addWidget(widget)
        bottom.addStretch(1)
        bottom.addWidget(self.save_btn)
        for button in (self.copy_btn, self.reset_btn, self.save_btn):
            button.setEnabled(self.allowed)

        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table)
        layout.addWidget(self.warning)
        layout.addLayout(bottom)
        layout.addWidget(self.message)

        self.screen_box.currentIndexChanged.connect(lambda _: self._build())
        self.role.currentIndexChanged.connect(lambda _: self._target_changed())
        self.user.currentIndexChanged.connect(lambda _: self._user_changed())
        self._build()

    # -- targets ------------------------------------------------------------------------------------------------------
    def _fill_targets(self) -> None:
        users: dict[str | None, str] = {None: "—"}
        users |= {uid: name for uid, (name, _) in self._users.items()}
        for combo, items in (
            (self.role, self._role_names),
            (self.copy_source, self._role_names),
            (self.user, users),
        ):
            current = combo.currentData()
            combo.blockSignals(True)
            combo.clear()
            for data, text in items.items():
                combo.addItem(text, data)
            combo.setCurrentIndex(max(combo.findData(current), 0))
            combo.blockSignals(False)

    def _user_changed(self) -> None:
        user_id = self.user.currentData()
        self.role.blockSignals(True)
        if user_id:
            self.role.setCurrentIndex(self.role.findData(self._users[user_id][1]))
        self.role.blockSignals(False)
        self.role.setEnabled(not user_id)
        self._target_changed()

    def _target_changed(self) -> None:
        self.message.setText("Unsaved changes were dropped." if self.pending else "")
        self.pending = {}
        self._build()

    def showEvent(self, event: QShowEvent) -> None:
        super().showEvent(event)
        roles, users = self._roles_service, self._users_service
        if self._asked or not self.allowed or roles is None or users is None or roles.gateway is None:
            return
        self._asked = True
        self._task = run_in_background(
            lambda: (roles.list_roles(), users.list_users()["users"]), on_result=self._listed, on_error=self._unlisted
        )

    @Slot(object)
    def _listed(self, result: tuple[list[dict[str, Any]], list[dict[str, Any]]]) -> None:
        roles, users = result
        for role in roles:
            self._role_names[role["role"]] = role["name"]
            self._flags[role["role"]] = frozenset(f for f, on in role["flags"].items() if on)
        self._users |= {u["user_id"]: (u["full_name"], u["role"]) for u in users}
        self._fill_targets()
        self.reload()

    @Slot(str)
    def _unlisted(self, error: str) -> None:
        self.message.setText(f"Only the roles and users known on this PC are listed. {error}")

    # -- rows ---------------------------------------------------------------------------------------------------------
    def _keys(self) -> list[str]:
        screen = self.screen_box.currentData()
        return [key for key in FIELDS if key.split(".", 1)[0] == screen]

    def _label(self, key: str) -> str:
        return self.labels.get(key) or title_of(key.split(".", 1)[1])

    def _cost_fields(self) -> set[str]:
        return set(read(self.conn, "cost_fields"))

    def _refusal(self, key: str) -> str:
        role = self.role.currentData()
        user_id = self.user.currentData()
        if user_id:
            found = self.conn.execute("SELECT role FROM session_profile WHERE user_id=?", (user_id,)).fetchone()
            role = found["role"] if found else role
        return refusal(key, "hidden", for_owner=role == "owner", cost_fields=self._cost_fields(), role=role or "")

    def _rules(self, column: str, value: str | None) -> dict[str, str]:
        rows = self.conn.execute(
            f"SELECT field_key, level FROM field_rule WHERE {column}=? AND level IS NOT NULL",  # noqa: S608
            (value,),
        )
        return {r["field_key"]: r["level"] for r in rows}

    def _explicit(self) -> dict[str, str]:
        """The saved rules of the shown target."""
        user_id = self.user.currentData()
        return self._rules("user_id", user_id) if user_id else self._rules("role", self.role.currentData())

    def _states(self, keys: list[str]) -> dict[str, State]:
        """What the target gets once the changes on screen are saved."""
        role, user_id = self.role.currentData(), self.user.currentData()
        rules = {"user_rules": self._rules("user_id", user_id), "role_rules": self._rules("role", role)}
        mine = rules["user_rules" if user_id else "role_rules"]
        for key, level in self.pending.items():
            if level is None:
                mine.pop(key, None)
            else:
                mine[key] = level
        cost = self._cost_fields()
        flags = self._flags.get(role, frozenset())
        return {key: resolve(key, flags=flags, cost_fields=cost, role=role, **rules) for key in keys}

    def radio(self, name: str, level: str) -> QRadioButton:
        return self._radios[name][level]

    def note(self, name: str) -> str:
        item = self.table.item(list(self._radios).index(name), _NOTE)
        assert item is not None
        return item.text()

    def _build(self) -> None:
        keys = self._keys()
        self._radios, self._groups = {}, []
        self.table.setRowCount(0)
        self.table.setRowCount(len(keys))
        for row, key in enumerate(keys):
            name = key.split(".", 1)[1]
            reason = self._refusal(key)
            default = FIELDS[key].default
            note = reason[0].upper() + reason[1:] if reason else _DEFAULTS.get(default, title_of(default))
            self.table.setItem(row, 0, QTableWidgetItem(self._label(key)))
            self.table.setItem(row, _NOTE, QTableWidgetItem(note))
            self.table.setItem(row, _SOURCE, QTableWidgetItem())
            group = QButtonGroup(self)
            self._groups.append(group)
            self._radios[name] = {}
            for column, level in enumerate(LEVELS, start=1):
                button = QRadioButton()
                button.setEnabled(self.allowed and not (level == "hidden" and reason))
                if level == "hidden":
                    button.setToolTip(reason)
                button.clicked.connect(lambda _=False, k=key, v=level: self._choose(k, v))
                group.addButton(button)
                self.table.setCellWidget(row, column, button)
                self._radios[name][level] = button
        self.reload()

    def reload(self) -> None:
        """Re-read the rules (also after a sync); unsaved choices stay."""
        keys = self._keys()
        states = self._states(list(FIELDS))
        for row, key in enumerate(keys):
            radios = self._radios[key.split(".", 1)[1]]
            radios[states[key].level].setChecked(True)
            source = self.table.item(row, _SOURCE)
            assert source is not None
            source.setText("Not saved" if key in self.pending else _SOURCES[states[key].source])
        screen = self.screen_box.currentData()
        revealed = [
            self._label(key) if key.startswith(f"{screen}.") else f"{title_of(key.split('.')[0])}: {self._label(key)}"
            for key, state in states.items()
            if state.source == "reveal" and state.ruled
        ]
        self.warning.setText(
            f"Also hidden, because they would give a hidden value away: {', '.join(revealed)}. "
            "To allow one, set it to Editable or View only."
            if revealed
            else ""
        )

    # -- actions ------------------------------------------------------------------------------------------------------
    def _choose(self, key: str, level: str) -> None:
        if self._explicit().get(key) == level:
            self.pending.pop(key, None)
        else:
            self.pending[key] = level
        self.reload()

    def _reset(self) -> None:
        keys = self._keys()
        selected = [keys[i.row()] for i in self.table.selectionModel().selectedRows()]
        explicit = self._explicit()
        for key in selected or keys:
            self.pending.pop(key, None)
            if key in explicit:
                self.pending[key] = None
        self.message.setText("Press Save to remove the rules.")
        self.reload()

    def _copy(self) -> None:
        source, explicit = self._rules("role", self.copy_source.currentData()), self._explicit()
        refused = []
        for key in self._keys():
            level = source.get(key)
            if level == "hidden" and self._refusal(key):
                refused.append(self._label(key))
            elif level == explicit.get(key):
                self.pending.pop(key, None)
            else:
                self.pending[key] = level
        left = f" Left out, cannot be hidden here: {', '.join(refused)}." if refused else ""
        self.message.setText(f"Copied. Press Save to keep it.{left}")
        self.reload()

    def _save(self) -> None:
        if not self.pending:
            self.message.setText("Nothing has changed.")
            return
        user_id = self.user.currentData()
        role = None if user_id else self.role.currentData()
        try:
            for key, level in list(self.pending.items()):
                self.service.set(key, level, role=role, user_id=user_id)
                del self.pending[key]
        except DomainError as error:
            QMessageBox.warning(self, "Field Visibility", str(error))
        else:
            self.message.setText("Saved. Open screens change at the next sign-in.")
        self.reload()

    def preview(self) -> QDialog:
        """The screen's fields as the target will see them, unsaved choices included."""
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Preview: {self.screen_box.currentText()} as {self._target_name()}")
        dialog.setAttribute(Qt.WidgetAttribute.WA_DeleteOnClose)
        body = QWidget()
        form = QFormLayout(body)
        for key, state in self._states(self._keys()).items():
            if not state.visible:
                continue
            box = QLineEdit()
            box.setObjectName(key.split(".", 1)[1])
            box.setEnabled(state.editable)
            box.setReadOnly(FIELDS[key].system)  # filled by the app
            box.setPlaceholderText("" if state.editable else "View only")
            form.addRow(QLabel(self._label(key)), box)
        area = QScrollArea()
        area.setWidgetResizable(True)
        area.setWidget(body)
        QVBoxLayout(dialog).addWidget(area)
        dialog.resize(480, 560)
        return dialog

    def _target_name(self) -> str:
        return self.user.currentText() if self.user.currentData() else self.role.currentText()
