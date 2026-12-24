"""Backup and restore of this PC's data: the database and the attached photos (P14-07, P14-11, SYNC-17).

The folder and the number of days are settings of this PC, not of the factory, so they stay in `app_setting`.
"""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
import zipfile
from datetime import date, datetime, timedelta
from pathlib import Path

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.migrations import backup as copy_database

PREFIX = "stockflow-full-"
DEFAULT_DAYS = 30
_DB = "stockflow.sqlite3"
_ATTACHMENTS = "attachments/"


def settings(conn: sqlite3.Connection, default_folder: Path) -> tuple[Path, int]:
    found = dict(conn.execute("SELECT key, value FROM app_setting WHERE key IN ('backup_folder', 'backup_days')"))
    return Path(found.get("backup_folder") or default_folder), int(found.get("backup_days") or DEFAULT_DAYS)


def save_settings(conn: sqlite3.Connection, folder: str, days: int) -> None:
    if days < 1:
        raise ValidationError("backup_days", "keep at least 1 day")
    with conn:
        for key, value in (("backup_folder", folder.strip()), ("backup_days", str(days))):
            conn.execute(
                "INSERT INTO app_setting (key, value) VALUES (?, ?) "
                "ON CONFLICT (key) DO UPDATE SET value=excluded.value",
                (key, value),
            )


def make(conn: sqlite3.Connection, folder: Path, attachments: Path) -> Path:
    """One zip holding a checked copy of the database and every attached file."""
    folder.mkdir(parents=True, exist_ok=True)
    target = folder / f"{PREFIX}{datetime.now():%Y%m%d-%H%M%S}.zip"
    partial = target.with_suffix(".part")  # a half-written zip is never taken for a backup
    with tempfile.TemporaryDirectory(dir=folder) as scratch:
        database = copy_database(conn, Path(scratch), "full")
        with zipfile.ZipFile(partial, "w", zipfile.ZIP_DEFLATED) as out:
            out.write(database, _DB)
            for path in sorted(attachments.rglob("*")) if attachments.is_dir() else []:
                if path.is_file():
                    out.write(path, _ATTACHMENTS + path.relative_to(attachments).as_posix())
    partial.replace(target)
    target.chmod(0o600)
    return target


def prune(folder: Path, days: int, today: date | None = None) -> int:
    """Remove our own backups older than `days`. The newest one always stays."""
    limit = f"{PREFIX}{(today or date.today()) - timedelta(days=days):%Y%m%d}"
    old = [p for p in sorted(folder.glob(f"{PREFIX}*.zip"))[:-1] if p.name < limit]
    for path in old:
        path.unlink()
    return len(old)


def due(folder: Path, today: date | None = None) -> bool:
    return not any(folder.glob(f"{PREFIX}{today or date.today():%Y%m%d}-*.zip"))


def run_daily(conn: sqlite3.Connection, default_folder: Path, attachments: Path) -> Path | None:
    folder, days = settings(conn, default_folder)
    if not due(folder):
        return None
    target = make(conn, folder, attachments)
    prune(folder, days)
    return target


def unsent(database: Path) -> int:
    """Entries on this PC that the server does not have yet."""
    if not database.exists():
        return 0
    conn = sqlite3.connect(database)
    try:
        return int(conn.execute("SELECT count(*) FROM outbox WHERE status NOT IN ('done', 'cancelled')").fetchone()[0])
    finally:
        conn.close()


def restore(source: Path, database: Path, attachments: Path, keep_in: Path, *, force: bool = False) -> Path | None:
    """Put a backup back. The app must be closed. What is there now is copied to `keep_in` first, and unsent
    entries stop the restore unless `force`: offline work is never lost by accident. Returns that safety copy."""
    waiting = unsent(database)
    if waiting and not force:
        raise ValidationError("restore", f"{waiting} entries are not sent to the server yet: sync first, or force")
    with zipfile.ZipFile(source) as archive, tempfile.TemporaryDirectory(dir=database.parent) as scratch:
        names = archive.namelist()
        if _DB not in names:
            raise ValidationError("restore", "this is not a StockFlow backup")
        restored = Path(archive.extract(_DB, scratch))
        check = sqlite3.connect(restored)
        try:
            if check.execute("PRAGMA integrity_check").fetchone()[0] != "ok":
                raise ValidationError("restore", "the database in this backup is damaged")
        finally:
            check.close()
        safety = None
        if database.exists():
            current = sqlite3.connect(database)
            try:
                safety = copy_database(current, keep_in, "before-restore")
            finally:
                current.close()
        for extra in ("-wal", "-shm"):
            Path(f"{database}{extra}").unlink(missing_ok=True)
        shutil.move(restored, database)
        root = attachments.resolve()
        for name in names:
            if name.startswith(_ATTACHMENTS) and not name.endswith("/"):
                target = (root / name.removeprefix(_ATTACHMENTS)).resolve()
                if not target.is_relative_to(root):  # a crafted zip must not write elsewhere
                    raise ValidationError("restore", "this backup holds a path outside the attachments folder")
                target.parent.mkdir(parents=True, exist_ok=True)
                with archive.open(name) as got, target.open("wb") as put:
                    shutil.copyfileobj(got, put)
    return safety
