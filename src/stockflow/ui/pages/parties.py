"""Masters > Parties: grid (model/view, incremental loading) + add form. The worked example screen."""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QComboBox,
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QMessageBox,
    QPushButton,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services.party_service import PARTY_ROLES, PARTY_TYPES, PERM, PartyInput, PartyService
from stockflow.ui.columns import visible_columns
from stockflow.ui.rows_model import RowsModel


class PartiesPage(QWidget):
    COLUMNS = [
        ("party_code", "Code"),
        ("party_name", "Party Name"),
        ("party_type", "Type"),
        ("city", "City"),
        ("credit_limit", "Credit Limit (Rs)"),
        ("sync_state", "Sync"),
    ]

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.service = PartyService(conn, session)
        # Local SQLite page queries are fast (indexed, LIMIT); slow sources would load in a Task instead.
        self.model = RowsModel(
            visible_columns(self.COLUMNS, session.permissions), lambda off, lim: self.service.list_page(off, lim)
        )
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)

        self.name = QLineEdit()
        self.ptype = QComboBox()
        self.ptype.addItems(PARTY_TYPES)
        self.roles = QListWidget()
        for r in PARTY_ROLES:
            item = QListWidgetItem(r)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.roles.addItem(item)
        self.roles.setMaximumHeight(120)
        self.phone, self.city = QLineEdit(), QLineEdit()
        self.save_btn = QPushButton("Save party")
        self.save_btn.clicked.connect(self.save)

        form = QFormLayout()
        form.addRow("Party Name", self.name)
        form.addRow("Party Type", self.ptype)
        form.addRow("Roles", self.roles)
        form.addRow("Phone", self.phone)
        form.addRow("City", self.city)
        form.addRow(self.save_btn)
        self.form_box = box = QGroupBox("New party")
        box.setLayout(form)
        box.setMaximumWidth(360)

        layout = QHBoxLayout(self)
        left = QVBoxLayout()
        left.addWidget(self.table)
        layout.addLayout(left, 1)
        layout.addWidget(box)
        if not session.permissions.can(PERM, "add"):  # buttons a role cannot use are not shown
            box.hide()
        self.model.reload()

    def checked_roles(self) -> tuple[str, ...]:
        return tuple(
            self.roles.item(i).text()
            for i in range(self.roles.count())
            if self.roles.item(i).checkState() == Qt.CheckState.Checked
        )

    def save(self) -> None:
        self.save_btn.setEnabled(False)  # no double submit
        try:
            self.service.create(
                PartyInput(
                    self.name.text(),
                    self.ptype.currentText(),
                    self.checked_roles(),
                    self.phone.text(),
                    self.city.text(),
                )
            )
        except DomainError as exc:
            QMessageBox.warning(self, "Cannot save", str(exc))
            return
        finally:
            self.save_btn.setEnabled(True)
        self.name.clear()
        self.phone.clear()
        self.city.clear()
        self.model.reload()
