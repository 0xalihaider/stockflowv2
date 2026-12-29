"""Application bootstrap: paths -> logging -> config -> database + migrations -> UI -> sync thread."""

from __future__ import annotations

import ctypes
import logging
import os
import sqlite3
import sys
import threading
import zipfile
from pathlib import Path

from PySide6.QtCore import QLockFile, QThread, QTimer
from PySide6.QtWidgets import QApplication, QMessageBox

from stockflow import APP_NAME, __version__, branding
from stockflow.config import AppConfig, AppPaths, ConfigError
from stockflow.domain.errors import DomainError
from stockflow.domain.permissions import ROLES
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.logging_setup import setup_logging
from stockflow.services import backup, server_scope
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


def report(text: str, *, failed: bool = False) -> None:
    """The result of a command-line action. The packaged program has no console, so there it is a message box."""
    if sys.stdout is not None:
        print(text)
    elif sys.platform == "win32":
        ctypes.windll.user32.MessageBoxW(None, text, APP_NAME, 0x10 if failed else 0x40)


def instance_lock(paths: AppPaths) -> QLockFile | None:
    """One program per database: None when another one holds it. A lock left by a crash is taken over."""
    lock = QLockFile(str(paths.data_dir / "stockflow.lock"))
    lock.setStaleLockTime(0)  # never stale by age, only when its process is gone
    return lock if lock.tryLock(100) else None


def open_database(paths: AppPaths) -> sqlite3.Connection:
    conn = connect(paths.db_path)
    try:
        migrate(conn, paths.backup_dir)
    except BaseException:
        conn.close()
        raise
    return conn


def startup_failure(paths: AppPaths, exc: Exception) -> str:
    """What to tell the person when the database cannot be opened."""
    folder = paths.backup_dir
    found = sorted(folder.glob(f"{backup.PREFIX}*.zip"), key=lambda p: p.name)
    latest = f"The newest backup is:\n{found[-1]}" if found else f"No backup was found in {folder}."
    return (
        f"StockFlow cannot open its database and has changed nothing.\n\n{exc}\n\nDatabase: {paths.db_path}\n"
        f"{latest}\n\nDo not delete the database. Contact support. To put a backup back, close StockFlow and run:\n"
        'StockFlow.exe --restore "<backup file>" --force'
    )


def backup_command(paths: AppPaths, argv: list[str], server: str = "") -> int:
    """`--backup` writes a backup now; `--restore FILE [--force]` puts one back (the app must be closed)."""
    try:
        if "--restore" in argv:
            lock = instance_lock(paths)
            if lock is None:
                report("Failed: StockFlow is open. Close it, then restore again.", failed=True)
                return 1
            source = Path(argv[argv.index("--restore") + 1])
            safety = backup.restore(
                source, paths.db_path, paths.attachments_dir, paths.backup_dir, force="--force" in argv
            )
            report(f"Restored {source}" + (f"; the old database is in {safety}" if safety else ""))
            return 0
        conn = connect(paths.db_path)
        migrate(conn, paths.backup_dir)
        server_scope.bind(conn, server)
        folder, _ = backup.settings(conn, paths.backup_dir)
        report(f"Backup written: {backup.make(conn, folder, paths.attachments_dir)}")
        conn.close()
        return 0
    except (IndexError, OSError, RuntimeError, sqlite3.Error, zipfile.BadZipFile, DomainError) as exc:
        report(f"Failed: {exc}", failed=True)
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


def hold_running_mutex() -> None:
    """The installer and uninstaller wait until StockFlow is closed (AppMutex in StockFlow.iss)."""
    if sys.platform == "win32":
        ctypes.windll.kernel32.CreateMutexW(None, False, "StockFlowRunning")  # released when the process ends


def run(argv: list[str]) -> int:
    base = AppPaths.default()
    base.ensure()
    config, config_error = AppConfig(), ""
    try:
        config = AppConfig.load(base)
    except ConfigError as exc:
        config_error = str(exc)
    paths = server_scope.paths_for_server(base, config.supabase_url)  # each server has its own local data
    paths.ensure()
    if "--check-books" in argv:
        conn = connect(paths.db_path)
        migrate(conn, paths.backup_dir)
        conn.close()
        return check_books(paths.db_path)
    if "--backup" in argv or "--restore" in argv:
        if config_error:  # without the settings it is not known which server's database is meant
            report(f"Failed: {config_error}", failed=True)
            return 2
        return backup_command(paths, argv, config.supabase_url)
    setup_logging(paths.log_dir, debug="--debug" in argv)
    log.info("%s %s starting; data=%s", APP_NAME, __version__, paths.data_dir)
    hold_running_mutex()

    app = QApplication(argv)
    sys.excepthook = show_unexpected_error
    brand_config = branding.load()
    theme.apply(app, brand_config.colors)
    app.setWindowIcon(brand.icon())
    fit_to_screen = responsive.FitToScreen(app)
    app.installEventFilter(fit_to_screen)
    app.setApplicationName(APP_NAME)
    app.setApplicationVersion(__version__)
    if config_error:
        QMessageBox.critical(None, APP_NAME, config_error)
        return 2

    lock = instance_lock(paths)
    if lock is None:
        QMessageBox.information(None, APP_NAME, "StockFlow is already open on this PC.")
        return 1
    try:
        conn = open_database(paths)
    except (sqlite3.Error, RuntimeError) as exc:
        log.exception("the database could not be opened")
        QMessageBox.critical(None, APP_NAME, startup_failure(paths, exc))
        return 2
    try:
        server_scope.bind(conn, config.supabase_url)
    except DomainError as exc:
        QMessageBox.critical(None, APP_NAME, str(exc))
        return 2
    log.info(
        "server=%s settings_from=%s STOCKFLOW_HOME=%s database=%s (%s)",
        config.supabase_url or "none",
        "environment" if "STOCKFLOW_SUPABASE_URL" in os.environ else "file",
        os.environ.get("STOCKFLOW_HOME", "not set"),
        paths.db_path.resolve(),
        "first database" if paths == base else "this server's own database",
    )
    if waiting := server_scope.unsent_elsewhere(base, paths):
        log.warning("%s unsent entries of another server are kept in %s", waiting, base.db_path)
        QMessageBox.warning(
            None,
            APP_NAME,
            f"{waiting} entries saved on this PC for another server are not uploaded yet.\n\n"
            f"They are kept in {base.db_path} and upload only when the app connects to that server.",
        )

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
