"""Factory settings (PRD Part 14 §10.8). Code reads them with `read` and never uses literals (BR-14).

Only the Owner changes them. The server checks this again in sf_upsert_setting (PERM-02).
"""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.session import Session
from stockflow.domain.settings import DEFAULTS, check, typed
from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

SEEDED_VERSION = 1  # every setting exists on the server at this version until somebody changes it


def _stored(conn: sqlite3.Connection, key: str) -> tuple[Any, int]:
    row = conn.execute("SELECT value, version FROM setting WHERE key=?", (key,)).fetchone()
    if not row:
        return DEFAULTS[key], SEEDED_VERSION
    value = json.loads(row["value"])
    if key == "number_prefixes":  # a row saved before a series existed takes that series' default
        value = DEFAULTS[key] | value
    return value, row["version"]


def read(conn: sqlite3.Connection, key: str) -> Any:
    return typed(key, _stored(conn, key)[0])


def _write(conn: sqlite3.Connection, key: str, value: Any, version: int, sync_state: str, updated_at: str) -> None:
    conn.execute(
        "INSERT INTO setting (key, value, version, sync_state, updated_at) VALUES (?,?,?,?,?) "
        "ON CONFLICT (key) DO UPDATE SET value=excluded.value, version=excluded.version, "
        "sync_state=excluded.sync_state, updated_at=excluded.updated_at",
        (key, json.dumps(value), version, sync_state, updated_at),
    )


class SettingsService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session

    def stored(self, key: str) -> Any:
        """The value as it is kept (decimals as text), for the Settings screen."""
        return _stored(self.conn, key)[0]

    def set(self, key: str, value: Any) -> None:
        if self.session.role != "owner":
            raise PermissionDenied("Only the Owner changes settings")
        self.session.permissions.require("admin.settings", "edit", "Your role cannot change settings")
        new = check(key, value)
        with transaction(self.conn):
            old, version = _stored(self.conn, key)
            _write(self.conn, key, new, version, "pending", utc_now())
            enqueue(
                self.conn,
                rpc="sf_upsert_setting",
                entity="setting",
                entity_id=key,
                payload={"id": key, "key": key, "value": new, "base_version": version},
                author_id=self.session.user_id,
            )
            audit(
                self.conn,
                user_id=self.session.user_id,
                action="update",
                entity="setting",
                entity_id=key,
                # the logo itself would bloat the log
                detail={"old": "(image)" if old else "", "new": "(image)" if new else ""}
                if key == "factory_logo"
                else {"old": old, "new": new},
            )


def apply_server_result(conn: sqlite3.Connection, key: str, outcome: str, result: dict[str, Any]) -> None:
    """Called by the sync engine inside its transaction after the server answered."""
    if outcome in ("applied", "duplicate"):
        version = int(result.get("version", 0))
        rebase_pending(conn, "setting", key, version)
        still_pending = conn.execute(
            "SELECT 1 FROM outbox WHERE entity='setting' AND entity_id=? AND status NOT IN ('done', 'cancelled')",
            (key,),
        ).fetchone()
        conn.execute(
            "UPDATE setting SET version=?, sync_state=? WHERE key=?",
            (version, "pending" if still_pending else "synced", key),
        )
    else:
        conn.execute("UPDATE setting SET sync_state=? WHERE key=?", (outcome, key))


def on_resend(conn: sqlite3.Connection, key: str) -> None:
    conn.execute("UPDATE setting SET sync_state='pending' WHERE key=?", (key,))


def on_cancel(conn: sqlite3.Connection, key: str, never_created: bool, still_open: bool) -> None:
    """Every setting exists on the server, so a cancelled change is undone by downloading it again."""
    conn.execute("UPDATE setting SET sync_state=? WHERE key=?", ("pending" if still_open else "synced", key))
    if not still_open:
        conn.execute("DELETE FROM sync_cursor WHERE stream=?", (STREAM.name,))


def apply_server_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    _write(conn, row["key"], row["value"], row["version"], "synced", row.get("updated_at") or utc_now())


STREAM = Stream("settings", "sf_pull_settings", "setting", apply_server_row)
