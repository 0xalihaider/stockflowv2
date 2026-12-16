"""Numbered SQL migrations tracked with PRAGMA user_version.

- Files: stockflow/infrastructure/db/migrations/NNNN_name.sql, never edited once released.
- Each file runs in its own transaction together with the user_version bump.
- An existing database is backed up (SQLite online backup API) before it is migrated (SYNC-17).
"""

from __future__ import annotations

import logging
import re
import sqlite3
from datetime import UTC, datetime
from importlib import resources
from pathlib import Path

log = logging.getLogger(__name__)
_NAME = re.compile(r"^(\d{4})_[a-z0-9_]+\.sql$")


def available() -> list[tuple[int, str, str]]:
    pkg = resources.files("stockflow.infrastructure.db") / "migrations"
    found = []
    for entry in pkg.iterdir():
        m = _NAME.match(entry.name)
        if m:
            found.append((int(m.group(1)), entry.name, entry.read_text(encoding="utf-8")))
    found.sort()
    numbers = [n for n, _, _ in found]
    if numbers != list(range(1, len(numbers) + 1)):
        raise RuntimeError(f"migration numbers must be 1..N without gaps, got {numbers}")
    return found


def current_version(conn: sqlite3.Connection) -> int:
    return int(conn.execute("PRAGMA user_version").fetchone()[0])


def backup(conn: sqlite3.Connection, backup_dir: Path, label: str) -> Path:
    backup_dir.mkdir(parents=True, exist_ok=True)
    stamp = datetime.now(UTC).strftime("%Y%m%dT%H%M%SZ")
    target = backup_dir / f"stockflow-{label}-{stamp}.sqlite3"
    dest = sqlite3.connect(target)
    try:
        conn.backup(dest)
        ok = dest.execute("PRAGMA integrity_check").fetchone()[0]
        if ok != "ok":
            raise RuntimeError(f"backup integrity_check failed: {ok}")
    finally:
        dest.close()
    return target


def migrate(conn: sqlite3.Connection, backup_dir: Path | None = None) -> int:
    """Bring the database to the latest version. Returns the new version."""
    steps = available()
    version = current_version(conn)
    latest = steps[-1][0] if steps else 0
    if version > latest:
        raise RuntimeError(f"database version {version} is newer than this app ({latest}); install the newer app")
    pending = [s for s in steps if s[0] > version]
    if pending and version > 0 and backup_dir is not None:
        path = backup(conn, backup_dir, f"before-v{latest}")
        log.info("backup before migration: %s", path)
    for number, name, sql in pending:
        log.info("applying migration %s", name)
        try:
            conn.executescript(f"BEGIN IMMEDIATE;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
        except sqlite3.Error:
            if conn.in_transaction:
                conn.execute("ROLLBACK")
            raise
    fk = conn.execute("PRAGMA foreign_key_check").fetchall()
    if fk:
        raise RuntimeError(f"foreign key violations after migration: {fk[:5]}")
    return current_version(conn)
