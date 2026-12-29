"""How old this PC's copy is, so that a record missing here is not read as one that does not exist (SYNC-09)."""

from __future__ import annotations

import sqlite3
from datetime import datetime

from PySide6.QtWidgets import QComboBox

from stockflow.services.detail_service import LAST_SYNCED

_conn: sqlite3.Connection | None = None


def watch(conn: sqlite3.Connection) -> None:
    """The main window names the database whose downloads are reported."""
    global _conn
    _conn = conn


def _last() -> tuple[bool, datetime | None]:
    """(a database is being watched, when its last full download ended)."""
    if _conn is None:
        return False, None
    try:
        row = _conn.execute("SELECT value FROM app_setting WHERE key=?", (LAST_SYNCED,)).fetchone()
    except sqlite3.Error:  # closed: the window is going away
        return False, None
    return True, datetime.fromisoformat(row[0]).astimezone() if row else None


def note() -> str:
    watched, when = _last()
    if not watched:
        return ""
    age = f"Last full download: {when:%d-%m-%Y %H:%M}." if when else "No full download from the server yet."
    return f"Only what is on this PC is listed. {age}"


def mark(box: QComboBox) -> None:
    """A record picker: the age on hover, and in the box itself when there is nothing to pick."""
    watched, when = _last()
    if not watched:
        return
    box.setToolTip(note())
    empty = f"None as of {when:%d-%m %H:%M}" if when else "Nothing downloaded yet"
    box.setPlaceholderText(empty if not box.count() else "")
