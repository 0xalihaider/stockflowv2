"""Shown at first login: the Owner's password must be replaced before anything else (PERM-04)."""

from __future__ import annotations

from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import QDialog, QFormLayout, QLabel, QLineEdit, QPushButton

from stockflow.domain.session import Session
from stockflow.services.auth_service import AuthService
from stockflow.ui import brand
from stockflow.ui.workers import Task, run_in_background


class ChangePasswordDialog(QDialog):
    changed = Signal(object)  # Session

    def __init__(self, auth: AuthService, session: Session) -> None:
        super().__init__()
        self.auth, self.session = auth, session
        self._task: Task | None = None
        self.setWindowTitle(brand.title(": choose your password"))
        self.setMinimumWidth(360)
        self.new_password, self.confirm = QLineEdit(), QLineEdit()
        for edit in (self.new_password, self.confirm):
            edit.setEchoMode(QLineEdit.EchoMode.Password)
        self.save_btn = QPushButton("Change password")
        self.save_btn.setProperty("primary", True)
        self.save_btn.setDefault(True)
        self.save_btn.clicked.connect(self.submit)
        self.message = QLabel("Choose your own password before you continue.")
        self.message.setWordWrap(True)
        form = QFormLayout(self)
        form.addRow("New password", self.new_password)
        form.addRow("Type it again", self.confirm)
        form.addRow(self.save_btn)
        form.addRow(self.message)

    @Slot()
    def submit(self) -> None:
        self.save_btn.setEnabled(False)
        self.message.setText("Saving...")
        self._task = run_in_background(
            self.auth.change_password,
            self.session,
            self.new_password.text(),
            self.confirm.text(),
            on_result=self._done,
            on_error=self._failed,
        )

    @Slot(object)
    def _done(self, session: Session) -> None:
        self.changed.emit(session)

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.save_btn.setEnabled(True)
        self.message.setText(message)
