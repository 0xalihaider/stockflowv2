"""Application bootstrap: paths -> logging -> config -> database + migrations -> UI -> sync thread."""

from __future__ import annotations

import logging
import os
import sys
from pathlib import Path

from PySide6.QtWidgets import QApplication, QMessageBox

from stockflow import APP_NAME, __version__
from stockflow.config import AppConfig, AppPaths, ConfigError
from stockflow.domain.permissions import ROLES
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.logging_setup import setup_logging
from stockflow.services.auth_service import AuthService
from stockflow.services.offline_login import OfflineLogin
from stockflow.services.reconciliation import reconcile
from stockflow.sync.runner import SyncRunner
from stockflow.sync.worker import SyncWorker
from stockflow.ui.controller import Controller
from stockflow.ui.main_window import MainWindow

log = logging.getLogger(__name__)


def dev_session() -> Session | None:
    """Source runs only: STOCKFLOW_DEV_ROLE=owner|manager|accountant|viewer opens the screens without a server.

    Ignored by the built application, so it cannot be used to get round sign-in on a factory PC.
    """
    role = os.environ.get("STOCKFLOW_DEV_ROLE", "")
    if getattr(sys, "frozen", False) or role not in ROLES:
        return None
    return Session.builtin(role)


def check_books(db_path: Path) -> int:
    """`stockflow --check-books`: compare the books on this PC (FIN-E4, INV-R). 0 = no differences."""
    conn = connect(db_path)
    try:
        findings = reconcile(conn)
    finally:
        conn.close()
    for finding in findings:
        print(f"{finding.rule}: {finding.detail}")
    print(f"{len(findings)} difference(s) found" if findings else "The books agree")
    return 1 if findings else 0


def run(argv: list[str]) -> int:
    paths = AppPaths.default()
    paths.ensure()
    if "--check-books" in argv:
        conn = connect(paths.db_path)
        migrate(conn, paths.backup_dir)
        conn.close()
        return check_books(paths.db_path)
    setup_logging(paths.log_dir, debug="--debug" in argv)
    log.info("%s %s starting; data=%s", APP_NAME, __version__, paths.data_dir)

    app = QApplication(argv)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    try:
        config = AppConfig.load(paths)
    except ConfigError as exc:
        QMessageBox.critical(None, APP_NAME, str(exc))
        return 2

    conn = connect(paths.db_path)
    migrate(conn, paths.backup_dir)

    gateway = None
    if config.online_configured:
        from stockflow.infrastructure.supabase_gateway import SupabaseGateway

        gateway = SupabaseGateway(config)

    auth = AuthService(paths.db_path, gateway, OfflineLogin(config.supabase_url))
    sync = SyncRunner(SyncWorker(paths.db_path, gateway, config.sync_interval_seconds, auth.check_current_user))
    session = dev_session()
    if session is None:
        controller = Controller(conn, auth, sync, paths.attachments_dir)
        app.setQuitOnLastWindowClosed(True)
        controller.start()
    else:
        window = MainWindow(conn, session, attachments=paths.attachments_dir)
        sync.worker.status.connect(window.on_sync_status)  # queued: delivered on the GUI thread
        sync.start()
        window.show()

    def shutdown() -> None:
        sync.stop()
        conn.close()

    app.aboutToQuit.connect(shutdown)
    return app.exec()


if __name__ == "__main__":
    sys.exit(run(sys.argv))
