"""Admin > Feature Control (PRD v3 Part 14 §10.4; Part 4 §4.3; BR-17, PERM-16, CC-67). Owner only.

The service holds the rules (parent/child, open records, audit, sync); this page asks before moving a parent or
children with a switch, and lists the open records that stop a switch-off, each opening its Detail View.
"""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QAbstractItemView,
    QHeaderView,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.features import SWITCHES
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.feature_service import Blocker, FeatureService, SwitchOffBlocked, blockers, is_on
from stockflow.ui.pages.detail_view import show_detail

_HEADERS = ["Feature", "Description", "تفصیل", "Status", "Depends on", "When off", "", ""]
_STATUS, _TOGGLE, _CHECK = 3, 6, 7


class FeatureControlPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = FeatureService(conn, session)
        self.rows: dict[str, tuple[QTableWidget, int]] = {}
        self.toggle_buttons: dict[str, QPushButton] = {}
        self.check_buttons: dict[str, QPushButton] = {}
        self._found: list[Blocker] = []

        self.table = self._make_table([k for k, s in SWITCHES.items() if not s.legacy])
        self.legacy_table = self._make_table(
            [k for k, s in SWITCHES.items() if s.legacy and k != "legacy_gatepasses"]
        )  # one gatepass only: sales
        self.blockers_label = QLabel("Press Check to see the open records that stop a switch-off.")
        self.blockers_label.setWordWrap(True)
        self.blockers = QListWidget()
        self.blockers.setMaximumHeight(140)
        self.blockers.itemActivated.connect(self._open)

        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Features. Menus change at the next sign-in."))
        layout.addWidget(self.table, 3)
        layout.addWidget(QLabel("Old (version 2) behaviour, normally off"))
        layout.addWidget(self.legacy_table, 1)
        layout.addWidget(self.blockers_label)
        layout.addWidget(self.blockers)
        self.reload()

    def _make_table(self, keys: list[str]) -> QTableWidget:
        table = QTableWidget(len(keys), len(_HEADERS))
        table.setHorizontalHeaderLabels(_HEADERS)
        table.verticalHeader().hide()
        table.verticalHeader().setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)  # follows the wrap width
        table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        table.setWordWrap(True)
        header = table.horizontalHeader()
        header.setSectionResizeMode(QHeaderView.ResizeMode.ResizeToContents)
        for column in (1, 2, 5):
            header.setSectionResizeMode(column, QHeaderView.ResizeMode.Stretch)
        for row, key in enumerate(keys):
            switch = SWITCHES[key]
            parent = SWITCHES[switch.parent].name if switch.parent else "—"
            texts = (switch.name, switch.description, switch.description_ur, "", parent, switch.off_behaviour)
            for column, text in enumerate(texts):
                item = QTableWidgetItem(text)
                item.setToolTip(text)
                if column == 2:
                    item.setTextAlignment(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
                table.setItem(row, column, item)
            toggle, check = QPushButton(), QPushButton("Check")
            toggle.clicked.connect(lambda _=False, k=key: self.toggle(k))
            check.clicked.connect(lambda _=False, k=key: self.check(k))
            table.setCellWidget(row, _TOGGLE, toggle)
            table.setCellWidget(row, _CHECK, check)
            self.rows[key] = (table, row)
            self.toggle_buttons[key], self.check_buttons[key] = toggle, check
        return table

    def reload(self) -> None:
        for key, (table, row) in self.rows.items():
            on = is_on(self.conn, key)
            stored = self.conn.execute("SELECT sync_state FROM feature_switch WHERE key=?", (key,)).fetchone()
            waiting = f" ({stored[0]})" if stored and stored[0] != "synced" else ""
            status = table.item(row, _STATUS)
            assert status is not None
            status.setText(("On" if on else "Off") + waiting)
            self.toggle_buttons[key].setText("Turn off" if on else "Turn on")

    def toggle(self, key: str) -> None:
        enable = not is_on(self.conn, key)
        parent = SWITCHES[key].parent
        with_parent = False
        if enable and parent and not is_on(self.conn, parent):
            if not self._ask(f"{SWITCHES[key].name} needs {SWITCHES[parent].name}. Switch both on?"):
                return
            with_parent = True
        if not enable:
            children = [s.name for k, s in SWITCHES.items() if s.parent == key and is_on(self.conn, k)]
            if children and not self._ask(
                f"Switching off {SWITCHES[key].name} also switches off {', '.join(children)}. Continue?"
            ):
                return
        self._show([], "")
        try:
            self.service.set(key, enable, with_parent=with_parent)
        except SwitchOffBlocked as blocked:
            self._show(blocked.blockers, f"{SWITCHES[key].name} cannot be switched off while these are open:")
        except DomainError as error:
            QMessageBox.warning(self, "Feature Control", str(error))
        self.reload()

    def _ask(self, text: str) -> bool:
        return QMessageBox.question(self, "Feature Control", text) == QMessageBox.StandardButton.Yes

    def check(self, key: str) -> None:
        found = blockers(self.conn, key)
        name = SWITCHES[key].name
        if found:
            self._show(found, f"Open records that stop switching off {name}:")
        else:
            self._show([], f"Nothing open stops switching off {name}.")

    def _show(self, found: list[Blocker], text: str) -> None:
        self._found = found
        self.blockers_label.setText(text)
        self.blockers.clear()
        for blocker in found:
            self.blockers.addItem(blocker.label)

    def _open(self, item: QListWidgetItem) -> None:
        def ref(number: int) -> Ref | None:
            if not 0 <= number < len(self._found):
                return None
            found = self._found[number]
            return Ref(DOCUMENT if found.kind == "entry" else "employee", found.record_id)

        show_detail(self, self.conn, self.session, ref, self.blockers.row(item), changed=self.reload)
