"""Which screen is showing: sign-in, or the main window of the signed-in user."""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import QObject, Slot
from PySide6.QtWidgets import QApplication

from stockflow.domain.session import Session
from stockflow.services.auth_service import AuthService
from stockflow.sync.runner import SyncRunner
from stockflow.ui.main_window import MainWindow
from stockflow.ui.sign_in import SignInDialog
from stockflow.ui.workers import Task, run_in_background


class Controller(QObject):
    def __init__(self, conn: sqlite3.Connection, auth: AuthService, sync: SyncRunner | None) -> None:
        super().__init__()
        self.conn, self.auth, self.sync = conn, auth, sync
        self.window: MainWindow | None = None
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
        self.window = MainWindow(self.conn, session)
        self.window.sign_out_requested.connect(self.sign_out)
        self.window.show()
        self.dialog.hide()
        if self.sync is not None:
            self.sync.start()

    @Slot()
    def sign_out(self) -> None:
        if self.window is not None:
            self.window.setEnabled(False)
        # finish signing out before the next person can sign in, or it would end their session
        self._task = run_in_background(self.auth.sign_out, on_result=self._signed_out, on_error=self._signed_out)

    @Slot(object)
    def _signed_out(self, _result: object = None) -> None:
        self.dialog.show()
        if self.window is not None:
            self.window.close()
            self.window.deleteLater()
            self.window = None

    @Slot(dict)
    def _on_sync_status(self, status: dict) -> None:
        if self.window is not None:
            self.window.on_sync_status(status)

    @Slot()
    def _quit(self) -> None:
        QApplication.quit()
