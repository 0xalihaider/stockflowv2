"""Long-lived sync worker on its own QThread with its own SQLite connection."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from stockflow.infrastructure.db.connection import connect
from stockflow.services import book_sync, masters, ops, party_service, settings_service
from stockflow.services.ops import service as documents
from stockflow.sync.engine import Applier, AuthRequired, Gateway, PullRefused, SyncEngine, TransientError
from stockflow.sync.outbox import counts
from stockflow.sync.pull import pull_stream
from stockflow.sync.uploads import upload_pending

log = logging.getLogger(__name__)
APPLIERS: dict[str, Applier] = {  # register every synced entity here
    "party": party_service.apply_server_result,
    **{entity: masters.apply_result(m) for entity, m in masters.MASTERS.items()},
    "setting": settings_service.apply_server_result,
    "document": documents.apply_server_result,
}
STREAMS = (  # ... and what is downloaded for them
    party_service.STREAM,
    settings_service.STREAM,
    *(masters.stream_of(m) for m in masters.MASTERS.values()),
    masters.PAY_STREAM,
    ops.STREAM,
    *book_sync.STREAMS,
)


class SyncWorker(QObject):
    """Create with no parent, moveToThread(thread), then connect thread.started -> start."""

    status = Signal(dict)  # online, pending, rejected, conflict, pulled, message, deactivated

    def __init__(
        self, db_path: Path, gateway: Gateway | None, interval_s: int, check_user: Callable[[], bool] | None = None
    ) -> None:
        super().__init__()
        self.db_path, self.gateway, self.interval_ms = db_path, gateway, interval_s * 1000
        self.check_user = check_user  # False = the signed-in user was deactivated
        self._timer: QTimer | None = None
        self._engine: SyncEngine | None = None
        self._conn: sqlite3.Connection | None = None

    @Slot()
    def start(self) -> None:  # runs in the worker thread
        conn = self._conn = connect(self.db_path)
        if self.gateway is not None:
            self._engine = SyncEngine(conn, self.gateway, APPLIERS)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.run_now)
        self._timer.start(self.interval_ms)
        self.run_now()

    @Slot()
    def run_now(self) -> None:
        assert self._conn is not None
        online: bool | None = None
        message = "Offline mode (no server configured)"
        deactivated = False
        pulled = 0
        if self._engine is not None:
            try:
                report = self._engine.run_once()
                stopped = report.stopped_reason
                if stopped is None and self.check_user is not None:
                    deactivated = not self.check_user()
                online = stopped != "offline"
                message = {"offline": "Server not reachable, will retry", "auth": "Sign in to sync"}.get(
                    stopped or "", "Synced"
                )
                if stopped is None and report.waiting_author:
                    message = f"{report.waiting_author} waiting for the person who saved it to sign in"
                if deactivated:
                    message = "This user is no longer active"
                elif stopped is None:  # upload first, then download what others changed
                    assert self.gateway is not None
                    try:
                        pulled = sum(pull_stream(self._conn, self.gateway, stream) for stream in STREAMS)
                    except PullRefused:
                        log.warning("download refused", exc_info=True)
                        message = "Could not download changes (see log)"
                    upload_pending(self._conn, self.gateway)
                    failed = self._conn.execute("SELECT count(*) FROM attachment WHERE status='failed'").fetchone()[0]
                    if failed:
                        message = f"{failed} photo(s) could not be uploaded"
            except TransientError:
                online, message = False, "Server not reachable, will retry"
            except AuthRequired:
                online, message = True, "Sign in to sync"
            except Exception:  # keep the worker alive; details go to the log
                log.exception("sync run failed")
                message = "Sync error (see log)"
        c = counts(self._conn)
        self.status.emit(
            {
                "online": online,
                "pending": c["pending"] + c["retry"],
                "rejected": c["rejected"],
                "conflict": c["conflict"],
                "message": message,
                "deactivated": deactivated,
                "pulled": pulled,
            }
        )

    @Slot()
    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
        if self._conn:
            self._conn.close()
            self._conn = None
