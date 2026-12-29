"""One local database per server, so a PC pointed at another Supabase project never shows or uploads its data.

The database in the data folder itself (the only one before this module) belongs to the server it was filled
from. Any other server gets `projects/<host>/` with its own database, attachments and backups. Nothing is moved
or deleted: going back to the first server opens its database again, with its unsent entries.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable
from contextlib import closing
from dataclasses import replace
from pathlib import Path
from urllib.parse import urlsplit

import keyring
from keyring.errors import KeyringError

from stockflow.config import AppPaths
from stockflow.domain.errors import ValidationError

# app_setting: the server this database was filled from. An unreleased build wrote "server_url" on the strength
# of any one sign-in, so that key is not trusted.
SERVER_KEY = "bound_server"
KnownUser = Callable[[str, str], bool]


def signed_in_here(url: str, user_id: str) -> bool:
    """True if this PC holds a sign-in of this person for this server (both are keyed by URL in the keyring)."""
    try:
        return any(
            keyring.get_password("StockFlow", f"{url}:{kind}:{user_id}") for kind in ("refresh_token", "offline")
        )
    except KeyringError:
        return False


def _rows(database: Path, sql: str) -> list[tuple]:
    with closing(sqlite3.connect(f"{database.resolve().as_uri()}?mode=ro", uri=True)) as conn:
        try:
            return conn.execute(sql).fetchall()
        except sqlite3.OperationalError as exc:
            if "no such table" not in str(exc):
                raise
            return []  # a database from before that table existed


def _belongs(database: Path, url: str, known_user: KnownUser) -> bool:
    if not database.exists():
        return True
    bound = _rows(database, "SELECT value FROM app_setting WHERE key='bound_server'")
    if bound:
        return bound[0][0] == url
    # Who uploaded from this database says which server it talked to; a later sign-in to another server does not.
    # Any doubt means "not this server's": it gets its own folder and downloads again, and nothing is lost.
    users = _rows(database, "SELECT DISTINCT author_id FROM outbox WHERE status='done' AND author_id IS NOT NULL")
    users = users or _rows(database, "SELECT user_id FROM session_profile")
    if users:
        return all(known_user(url, user_id) for (user_id,) in users)
    return not _rows(database, "SELECT 1 FROM outbox LIMIT 1")  # nothing of anyone's in it yet


def paths_for_server(paths: AppPaths, url: str, known_user: KnownUser = signed_in_here) -> AppPaths:
    """The paths to use with this server. Without a server (offline-only build) they do not change."""
    if not url:
        return paths
    host = re.sub(r"[^a-z0-9]+", "-", urlsplit(url).netloc.lower()).strip("-")
    own = replace(paths, data_dir=paths.data_dir / "projects" / host)
    try:
        if _belongs(paths.db_path, url, known_user):
            return paths
    except sqlite3.OperationalError:
        raise  # locked or unreadable for now: not a reason to open another database
    except sqlite3.DatabaseError:
        if not own.db_path.exists():
            return paths  # damaged: startup says so and `--restore` puts it back
    return own


def bind(conn: sqlite3.Connection, url: str) -> None:
    """Record the server of this database. Refuses a database (a restored backup) of another server."""
    if not url:
        return
    conn.execute("INSERT OR IGNORE INTO app_setting (key, value) VALUES (?,?)", (SERVER_KEY, url))
    bound = conn.execute("SELECT value FROM app_setting WHERE key=?", (SERVER_KEY,)).fetchone()[0]
    if bound != url:
        raise ValidationError("server", f"The data on this PC belongs to {bound}, not to {url}. Nothing was changed.")


def unsent_elsewhere(base: AppPaths, used: AppPaths) -> int:
    """Entries waiting in the first database while another server is in use."""
    if used.db_path == base.db_path or not base.db_path.exists():
        return 0
    found = _rows(base.db_path, "SELECT count(*) FROM outbox WHERE status NOT IN ('done', 'cancelled')")
    return found[0][0] if found else 0
