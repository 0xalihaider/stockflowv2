"""Application bootstrap: paths -> logging -> config -> database + migrations -> UI -> sync thread."""

from __future__ import annotations

import logging
import sys

from PySide6.QtCore import QThread
from PySide6.QtWidgets import QApplication, QMessageBox

from stockflow import APP_NAME, __version__
from stockflow.config import AppConfig, AppPaths, ConfigError
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.logging_setup import setup_logging
from stockflow.sync.worker import SyncWorker
from stockflow.ui.main_window import MainWindow

log = logging.getLogger(__name__)


def current_role(config: AppConfig) -> tuple[str, str | None]:
    """TEMPORARY until sign-in and roles are built (PRD Part 12, PERM-01..05, EQ-06).

    dev builds act as Owner so screens can be tried; any other environment is read-only (Viewer).
    """
    return ("owner", None) if config.environment == "dev" else ("viewer", None)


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

    role, user_id = current_role(config)
    window = MainWindow(conn, role, user_id)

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
