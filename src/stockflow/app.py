"""Application bootstrap: paths -> logging -> config -> database + migrations -> UI -> sync thread."""

from __future__ import annotations

import logging
import os
import sqlite3
import sys
import threading
import zipfile
from pathlib import Path

from PySide6.QtCore import QThread, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from stockflow import APP_NAME, __version__, branding
from stockflow.config import AppConfig, AppPaths, ConfigError
from stockflow.domain.errors import DomainError
from stockflow.domain.permissions import ROLES
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.logging_setup import setup_logging
from stockflow.services import backup
from stockflow.services.auth_service import AuthService
from stockflow.services.offline_login import OfflineLogin
from stockflow.services.reconciliation import run_checks
from stockflow.sync.runner import SyncRunner
from stockflow.sync.worker import SyncWorker
from stockflow.ui import brand, responsive, theme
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
    """`stockflow --check-books`: the Integrity Check on this PC's books (BR-93). 0 = no differences.

    Nobody is signed in here, so records are named but no quantity or amount is printed.
    """
    conn = connect(db_path)
    try:
        report = run_checks(conn, None)
    finally:
        conn.close()
    print(f"Integrity Check ({report.source}: may include entries not yet uploaded)")
    count = 0
    for result in report.results:
        print(f"{'PASS' if result.passed else 'FAIL'}  {result.title}")
        for finding in result.findings:
            records = ", ".join(r.label for r in finding.records)
            print(f"      {finding.rule}: {finding.subject}" + (f" [{records}]" if records else ""))
        count += len(result.findings)
    print(f"{count} difference(s) found" if count else "The books agree")
    return 1 if count else 0


def backup_command(paths: AppPaths, argv: list[str]) -> int:
    """`--backup` writes a backup now; `--restore FILE [--force]` puts one back (the app must be closed)."""
    try:
        if "--restore" in argv:
            source = Path(argv[argv.index("--restore") + 1])
            safety = backup.restore(
                source, paths.db_path, paths.attachments_dir, paths.backup_dir, force="--force" in argv
            )
            print(f"Restored {source}" + (f"; the old database is in {safety}" if safety else ""))
            return 0
        conn = connect(paths.db_path)
        migrate(conn, paths.backup_dir)
        folder, _ = backup.settings(conn, paths.backup_dir)
        print(backup.make(conn, folder, paths.attachments_dir))
        conn.close()
        return 0
    except (IndexError, OSError, zipfile.BadZipFile, DomainError) as exc:
        print(f"Failed: {exc}")
        return 1


def daily_backup(paths: AppPaths) -> None:
    """On its own thread and connection, so the screen never waits (P14-11)."""

    def work() -> None:
        conn = connect(paths.db_path)
        try:
            backup.run_daily(conn, paths.backup_dir, paths.attachments_dir)
        except OSError, sqlite3.Error, RuntimeError:
            log.exception("daily backup failed")
        finally:
            conn.close()

    threading.Thread(target=work, name="backup", daemon=True).start()


def show_unexpected_error(kind: type[BaseException], error: BaseException, trace: object) -> None:
    """BUG-07: the packaged app has no console, so an unhandled error is logged and shown."""
    log.error("unexpected error", exc_info=(kind, error, trace))  # type: ignore[arg-type]
    app = QApplication.instance()
    if app is not None and QThread.currentThread() == app.thread():
        QMessageBox.critical(
            None,
            APP_NAME,
            "Something went wrong and the last action may not be saved. Check the list before entering it again.\n\n"
            f"Details are in the log file. ({kind.__name__})",
        )


def run(argv: list[str]) -> int:
    paths = AppPaths.default()
    paths.ensure()
    if "--check-books" in argv:
        conn = connect(paths.db_path)
        migrate(conn, paths.backup_dir)
        conn.close()
        return check_books(paths.db_path)
    if "--backup" in argv or "--restore" in argv:
        return backup_command(paths, argv)
    setup_logging(paths.log_dir, debug="--debug" in argv)
    log.info("%s %s starting; data=%s", APP_NAME, __version__, paths.data_dir)

    app = QApplication(argv)
    sys.excepthook = show_unexpected_error
    brand_config = branding.load()
    theme.apply(app, brand_config.colors)
    app.setWindowIcon(brand.icon())
    fit_to_screen = responsive.FitToScreen(app)
    app.installEventFilter(fit_to_screen)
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

    timer = QTimer()
    timer.timeout.connect(lambda: daily_backup(paths))
    timer.start(60 * 60 * 1000)  # every hour: makes today's backup if there is none yet
    daily_backup(paths)

    def shutdown() -> None:
        sync.stop()
        conn.close()

    app.aboutToQuit.connect(shutdown)
    return app.exec()


if __name__ == "__main__":
    sys.exit(run(sys.argv))
