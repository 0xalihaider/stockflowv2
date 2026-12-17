"""Application bootstrap: paths -> logging -> config -> database + migrations -> UI -> sync thread."""

from __future__ import annotations

import logging
import os
import sys

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QMessageBox

from stockflow import APP_NAME, __version__
from stockflow.config import AppConfig, AppPaths, ConfigError
from stockflow.domain.permissions import ROLES
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.logging_setup import setup_logging
from stockflow.sync.worker import SyncWorker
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


def run(argv: list[str]) -> int:
    paths = AppPaths.default()
    paths.ensure()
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

    session = dev_session()
    if session is None:
        QMessageBox.information(None, APP_NAME, "Sign-in is not available yet.")
        conn.close()
        return 2
    window = MainWindow(conn, session)

    thread = QThread()
    worker = SyncWorker(paths.db_path, gateway, config.sync_interval_seconds)
    worker.moveToThread(thread)
    thread.started.connect(worker.start)
    worker.status.connect(window.on_sync_status)  # queued: delivered on the GUI thread

    def shutdown() -> None:
        # stop() must run in the worker's thread; a blocking queued call waits for it
        from PySide6.QtCore import QMetaObject, Qt

        QMetaObject.invokeMethod(worker, "stop", Qt.ConnectionType.BlockingQueuedConnection)
        thread.quit()
        thread.wait(5000)
        conn.close()

    app.aboutToQuit.connect(shutdown)
    thread.start()
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(run(sys.argv))
