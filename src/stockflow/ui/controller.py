"""Which screen is showing: sign-in, or the main window of the signed-in user."""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QApplication

from stockflow.domain.session import Session
from stockflow.services.auth_service import AuthService
from stockflow.services.user_admin_service import RoleAdminService
from stockflow.sync.runner import SyncRunner
from stockflow.ui.change_password import ChangePasswordDialog
from stockflow.ui.main_window import MainWindow
from stockflow.ui.setup_dialog import SetupDialog
from stockflow.ui.sign_in import SignInDialog
from stockflow.ui.workers import Task, run_in_background


class Controller(QObject):
    def __init__(
        self, conn: sqlite3.Connection, auth: AuthService, sync: SyncRunner | None, attachments: Path | None = None
    ) -> None:
        super().__init__()
        self.conn, self.auth, self.sync = conn, auth, sync
        self.attachments = attachments
        self.window: MainWindow | None = None
        self.change_dialog: ChangePasswordDialog | None = None
        self.setup_dialog: SetupDialog | None = None
        self._setup_task: Task | None = None
        self._task: Task | None = None
        self.dialog = SignInDialog(auth)
        self.dialog.signed_in.connect(self.open_main)
        self.dialog.rejected.connect(self._quit)  # closing the sign-in screen closes the application
        if sync is not None:
            sync.worker.status.connect(self._on_sync_status)

    def start(self) -> None:
        self.dialog.show()

    @Slot(object)
    def open_main(self, session: Session) -> None:
        if session.must_change_password:  # nothing else is reachable until it is changed (PERM-04)
            self.change_dialog = ChangePasswordDialog(self.auth, session)
            self.change_dialog.changed.connect(self._password_changed)
            self.change_dialog.rejected.connect(self.sign_out)
            self.change_dialog.show()
            self.dialog.hide()
            return
        self.window = MainWindow(self.conn, session, gateway=self.auth.gateway, attachments=self.attachments)
        self.window.sign_out_requested.connect(self.sign_out)
        self.window.show()
        self.dialog.hide()
        if self.sync is not None:
            self.sync.start()
        if session.role == "owner" and not session.offline and self.auth.gateway is not None:
            service = RoleAdminService(self.auth.gateway)
            self._setup_task = run_in_background(service.setup_done, on_result=self._ask_setup)

    @Slot(object)
    def _ask_setup(self, done: bool) -> None:
        """Once per factory: the Owner chooses the "(setting)" cells. If the check failed, ask next time."""
        if not done and self.window is not None:
            self.setup_dialog = SetupDialog(self.auth.gateway, self.window)
            self.setup_dialog.open()

    @Slot(object)
    def _password_changed(self, session: Session) -> None:
        self._close_change_dialog()
        self.open_main(session)

    def _close_change_dialog(self) -> None:
        if self.change_dialog is not None:
            self.change_dialog.hide()
            self.change_dialog.deleteLater()
            self.change_dialog = None

    @Slot()
    def sign_out(self) -> None:
        if self.window is not None:
            self.window.setEnabled(False)
        # finish signing out before the next person can sign in, or it would end their session
        self._task = run_in_background(self.auth.sign_out, on_result=self._signed_out, on_error=self._signed_out)

    @Slot(object)
    def _signed_out(self, _result: object = None) -> None:
        self.dialog.show()
        self._close_change_dialog()
        self.setup_dialog = None  # a child of the window, closed with it
        if self.window is not None:
            self.window.close()
            self.window.deleteLater()
            self.window = None

    @Slot(dict)
    def _on_sync_status(self, status: dict) -> None:
        if self.window is not None:
            self.window.on_sync_status(status)
            if status.get("deactivated") and self.window.isEnabled():
                self.dialog.message.setText("This user is no longer active. Ask the Owner.")
                self.sign_out()

    @Slot()
    def _quit(self) -> None:
        QApplication.quit()
