"""Long-lived sync worker on its own QThread with its own SQLite connection."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Callable
from contextlib import suppress
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from stockflow.infrastructure.db.connection import connect
from stockflow.services import (
    book_sync,
    feature_service,
    field_help_service,
    field_scrub,
    field_service,
    masters,
    ops,
    party_service,
    payment_auth,
    reconciliation,
    settings_service,
)
from stockflow.services.detail_service import LAST_SYNCED
from stockflow.services.ops import service as documents
from stockflow.sync.engine import (
    Applier,
    AuthRequired,
    Gateway,
    PasswordChangeRequired,
    PullRefused,
    SyncEngine,
    TransientError,
)
from stockflow.sync.outbox import counts, utc_now
from stockflow.sync.pull import pull_stream
from stockflow.sync.uploads import requeue_failed, upload_pending

log = logging.getLogger(__name__)
APPLIERS: dict[str, Applier] = {  # register every synced entity here
    "party": party_service.apply_server_result,
    **{entity: masters.apply_result(m) for entity, m in masters.MASTERS.items()},
    "setting": settings_service.apply_server_result,
    "feature_switch": feature_service.apply_server_result,
    "field_rule": field_service.apply_server_result,
    "field_help": field_help_service.apply_server_result,
    "document": documents.apply_server_result,
    "payment_invoice": payment_auth.apply_server_result,
}
STREAMS = (  # ... and what is downloaded for them
    party_service.STREAM,
    settings_service.STREAM,
    feature_service.STREAM,
    field_service.STREAM,
    field_help_service.STREAM,
    *(masters.stream_of(m) for m in masters.MASTERS.values()),
    masters.PAY_STREAM,
    ops.STREAM,
    *book_sync.STREAMS,
    reconciliation.STREAM,
    payment_auth.STREAM,
)


def mark_synced(conn: sqlite3.Connection) -> None:
    """Every download finished: the Detail View says how old this copy is (Part 4 §4.1)."""
    conn.execute(
        "INSERT INTO app_setting (key, value) VALUES (?,?) ON CONFLICT (key) DO UPDATE SET value=excluded.value",
        (LAST_SYNCED, utc_now()),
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
        self._reachable = False  # as of the last run
        self._newest = 0  # last queued entry seen by nudge

    def _server_reachable(self) -> bool:
        check = getattr(self.gateway, "reachable", None)
        return check is None or bool(check())

    @Slot()
    def start(self) -> None:  # runs in the worker thread
        conn = self._conn = connect(self.db_path)
        requeue_failed(conn)
        if self.gateway is not None:
            self._engine = SyncEngine(conn, self.gateway, APPLIERS)
        self._timer = QTimer(self)
        self._timer.timeout.connect(self.run_now)
        self._timer.start(self.interval_ms)
        self._nudger = QTimer(self)
        self._nudger.timeout.connect(self.nudge)
        self._nudger.start(1000)
        self.run_now()

    @Slot()
    def nudge(self) -> None:
        """A new save is sent at once, so a server-issued number (the Party Code) shows without the wait."""
        assert self._conn is not None
        newest = self._conn.execute("SELECT coalesce(max(rowid), 0) FROM outbox").fetchone()[0]
        if newest > self._newest:
            self.run_now()

    def _download(self) -> tuple[int, list[str]]:
        """Each stream on its own: a failing one keeps its cursor and does not stop the others (SYNC-07)."""
        assert self._conn is not None and self.gateway is not None
        pulled, failed = 0, []
        for stream in STREAMS:
            try:
                pulled += pull_stream(self._conn, self.gateway, stream)
            except TransientError, AuthRequired:  # the network or the sign-in: no stream would work
                raise
            except Exception:
                log.warning("download of %s failed", stream.name, exc_info=True)
                failed.append(stream.name.replace("_", " "))
        return pulled, failed

    @Slot()
    def run_now(self) -> None:
        assert self._conn is not None
        self._newest = self._conn.execute("SELECT coalesce(max(rowid), 0) FROM outbox").fetchone()[0]
        online: bool | None = None
        message = "Offline mode (no server configured)"
        deactivated = False
        pulled = 0
        if self._engine is not None:
            try:
                if not self._reachable and self._server_reachable():  # it is back: send now, not after the backoff
                    self._conn.execute("UPDATE outbox SET next_attempt_at=NULL WHERE status='retry'")
                if self.check_user is not None:
                    with suppress(TransientError):  # no answer: the upload below finds that out itself
                        self.check_user()  # first: a temporary password must not send, or entries are refused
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
                        field_scrub.refresh(self._conn, self.gateway)  # before the downloads: it restarts them
                        pulled, failed_streams = self._download()
                        if failed_streams:  # "last synced" and the line comparison need every stream (SYNC-07)
                            message = f"Could not download {', '.join(failed_streams)} (see log)"
                        else:
                            mark_synced(self._conn)
                        if not failed_streams and (
                            off := book_sync.differences(
                                self._conn, getattr(self.gateway, "user_id", "") or "", self.gateway
                            )
                        ):
                            message = f"Synced. {off} line(s) on this PC were corrected from the server."
                    except PullRefused:
                        log.warning("download refused", exc_info=True)
                        message = "Could not download changes (see log)"
                    upload_pending(self._conn, self.gateway)
                    failed = self._conn.execute("SELECT count(*) FROM attachment WHERE status='failed'").fetchone()[0]
                    if failed:
                        message = f"{failed} photo(s) could not be uploaded"
            except PasswordChangeRequired:
                online, message = True, "Change your password: sign out and sign in"
            except TransientError:
                online, message = False, "Server not reachable, will retry"
            except AuthRequired:
                online, message = True, "Sign in to sync"
            except Exception:  # keep the worker alive; details go to the log
                log.exception("sync run failed")
                message = "Sync error (see log)"
        # with no saved session nothing is sent at all, so "sign in" says nothing about the network
        if message == "Sign in to sync" and not self._server_reachable():
            online, message = False, "Server not reachable, will retry"
        self._reachable = online is True
        c = counts(self._conn)
        waiting = c["pending"] + c["retry"]
        if waiting and message == "Synced":
            message = f"{waiting} waiting to upload"
        elif waiting and message == "Sign in to sync":
            message = "Sign out and sign in again to upload"
        self.status.emit(
            {
                "online": online,
                "pending": waiting,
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
            self._nudger.stop()
        if self._conn:
            self._conn.close()
            self._conn = None
