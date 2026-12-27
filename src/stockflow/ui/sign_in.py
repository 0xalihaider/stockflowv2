"""Sign-in screen. The network call runs in a background task; the dialog never freezes."""

from __future__ import annotations

from PySide6.QtCore import Signal, Slot
from PySide6.QtWidgets import QDialog, QFormLayout, QLabel, QLineEdit, QPushButton, QWidget

from stockflow.domain.session import Session
from stockflow.services.auth_service import AuthService
from stockflow.ui import brand
from stockflow.ui.workers import Task, run_in_background


class SignInDialog(QDialog):
    signed_in = Signal(object)  # Session

    def __init__(self, auth: AuthService, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.auth = auth
        self._task: Task | None = None
        self.setWindowTitle(brand.title(": sign in"))
        self.setMinimumWidth(360)
        self.identifier = QLineEdit()
        self.password = QLineEdit()
        self.password.setEchoMode(QLineEdit.EchoMode.Password)
        self.sign_in_btn = QPushButton("Sign in")
        self.sign_in_btn.setProperty("primary", True)
        self.sign_in_btn.setDefault(True)
        self.sign_in_btn.clicked.connect(self.submit)
        self.message = QLabel("The first sign-in on this PC needs internet.")
        self.message.setWordWrap(True)
        form = QFormLayout(self)
        head = brand.header(140)
        if head:
            form.addRow(head)
        form.addRow("User name or email", self.identifier)
        form.addRow("Password", self.password)
        form.addRow(self.sign_in_btn)
        form.addRow(self.message)
        if auth.gateway is None:
            self.message.setText("No server is configured on this PC. Add supabase_url and the publishable key.")
            self.sign_in_btn.setEnabled(False)

    @Slot()
    def submit(self) -> None:
        self.sign_in_btn.setEnabled(False)  # no double submit
        self.message.setText("Signing in...")
        self._task = run_in_background(
            self.auth.sign_in,
            self.identifier.text(),
            self.password.text(),
            on_result=self._done,
            on_error=self._failed,
        )

    @Slot(object)
    def _done(self, session: Session) -> None:
        self.password.clear()
        self.sign_in_btn.setEnabled(True)
        self.message.setText("")
        self.signed_in.emit(session)

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.password.clear()
        self.sign_in_btn.setEnabled(True)
        self.message.setText(message)
