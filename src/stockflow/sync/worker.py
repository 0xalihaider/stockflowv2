"""Long-lived sync worker on its own QThread with its own SQLite connection."""

from __future__ import annotations

import logging
import sqlite3
from pathlib import Path

from PySide6.QtCore import QObject, QTimer, Signal, Slot

from stockflow.infrastructure.db.connection import connect
from stockflow.services import party_service
from stockflow.sync.engine import Applier, Gateway, SyncEngine
from stockflow.sync.outbox import counts

log = logging.getLogger(__name__)
APPLIERS: dict[str, Applier] = {"party": party_service.apply_server_result}  # register every synced entity here


class SyncWorker(QObject):
    """Create with no parent, moveToThread(thread), then connect thread.started -> start."""

    status = Signal(dict)  # {"online": bool|None, "pending": int, "rejected": int, "conflict": int, "message": str}

    def __init__(self, db_path: Path, gateway: Gateway | None, interval_s: int) -> None:
        super().__init__()
        self.db_path, self.gateway, self.interval_ms = db_path, gateway, interval_s * 1000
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
        if self._engine is not None:
            try:
                report = self._engine.run_once()
                online = report.stopped_reason != "offline"
                message = {"offline": "Server not reachable, will retry", "auth": "Sign in to sync"}.get(
                    report.stopped_reason or "", "Synced"
                )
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
            }
        )

    @Slot()
    def stop(self) -> None:
        if self._timer:
            self._timer.stop()
        if self._conn:
            self._conn.close()
            self._conn = None
