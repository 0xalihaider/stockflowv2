"""Field Help store (PRD Part 4 §4.4, Part 14 §10.5; BR-18).

Read with `entry(conn, "screen.field")`, or `help_for(conn, session, key)` for what one user is shown. The shipped
texts are in `domain/field_help.py`, so help works offline. An Owner edit adds a version (kept for history); in a
version, None means the shipped text, and "Reset to default" is a version of all None. The formula and type are
never edited. Only the Owner writes (PERM-16); sf_set_field_help checks again.

`version` is the server's number, 0 until accepted. The current text is the newest unsent edit, else the highest
version; a cancelled edit is kept and ignored.
"""

from __future__ import annotations

import hashlib
import sqlite3
from dataclasses import dataclass
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.field_help import DEFAULTS, HelpText
from stockflow.domain.fields import FIELDS
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services.field_service import effective
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

ENTITY = "field_help"
EDITABLE = ("english", "urdu", "example", "used_in")
_NEWEST_FIRST = "ORDER BY sync_state='synced', CASE sync_state WHEN 'synced' THEN version END DESC, seq DESC"
_UNSENT = "('pending', 'conflict', 'rejected')"
_OLDEST_UNSENT = f"(SELECT min(seq) FROM field_help WHERE field_key=? AND sync_state IN {_UNSENT})"  # noqa: S608
_NEWEST_UNSENT = f"(SELECT max(seq) FROM field_help WHERE field_key=? AND sync_state IN {_UNSENT})"  # noqa: S608


@dataclass(frozen=True)
class HelpEntry:
    key: str
    english: str
    urdu: str
    example: str
    used_in: str
    formula: str
    type: str
    edited: bool
    version: int
    editable: bool | None = None  # may this user edit the field itself; None = no user asked


def stamp(item: HelpEntry) -> str:
    """Marks the texts an exported sheet was made from, so an old sheet cannot undo a later edit (BUG-21)."""
    return "v" + hashlib.sha256("\x1f".join(getattr(item, n) for n in EDITABLE).encode()).hexdigest()[:10]


def _current(conn: sqlite3.Connection, key: str) -> sqlite3.Row | None:
    sql = f"SELECT * FROM field_help WHERE field_key=? AND sync_state<>'cancelled' {_NEWEST_FIRST} LIMIT 1"  # noqa: S608
    row: sqlite3.Row | None = conn.execute(sql, (key,)).fetchone()
    return row


def entry(conn: sqlite3.Connection, key: str, *, editable: bool | None = None) -> HelpEntry:
    if key not in FIELDS:
        raise ValueError(f"unknown field {key}")
    shipped = DEFAULTS.get(key, HelpText())
    row = _current(conn, key)
    texts = {n: getattr(shipped, n) if row is None or row[n] is None else row[n] for n in EDITABLE}
    return HelpEntry(
        key=key,
        formula=shipped.formula,
        type=shipped.type,
        edited=row is not None and any(row[n] is not None for n in EDITABLE),
        version=row["version"] if row else 0,
        editable=editable,
        **texts,
    )


def help_for(conn: sqlite3.Connection, session: Session, key: str) -> HelpEntry | None:
    """None when the field is hidden from this user: its help is never shown (§4.4 rule 5)."""
    state = effective(conn, session, key)
    return entry(conn, key, editable=state.editable) if state.visible else None


def entries(conn: sqlite3.Connection) -> list[HelpEntry]:
    """Every field key with the text in use now."""
    return [entry(conn, key) for key in FIELDS]


def status(item: HelpEntry) -> str:
    """Default, Edited, or what is missing (§10.5)."""
    lacking = [n for n, v in (("English", item.english), ("Urdu", item.urdu)) if not v]
    if lacking:
        return f"Missing {' and '.join(lacking)}"
    return "Edited" if item.edited else "Default"


def missing(conn: sqlite3.Connection) -> list[str]:
    """The "Missing help" filter: keys without English or Urdu text, the Owner's edits counted."""
    return [e.key for e in entries(conn) if not (e.english and e.urdu)]


class FieldHelpService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session

    def _require_owner(self) -> None:
        if self.session.role != "owner" or not self.session.permissions.has_flag("edit_field_help"):
            raise PermissionDenied("Only the Owner changes help texts")

    def edit(
        self,
        key: str,
        *,
        english: str | None = None,
        urdu: str | None = None,
        example: str | None = None,
        used_in: str | None = None,
    ) -> None:
        """Change the given texts; None leaves one as it is."""
        self._require_owner()
        if key not in FIELDS:
            raise ValidationError("field", "no such field")
        shipped = DEFAULTS.get(key, HelpText())
        changes: dict[str, str | None] = {}
        for name, value in zip(EDITABLE, (english, urdu, example, used_in), strict=True):
            if value is None:
                continue
            value = value.strip()
            if not value and name in ("english", "urdu") and getattr(shipped, name):
                raise ValidationError(name, "cannot be empty; use Reset to default")
            changes[name] = None if value == getattr(shipped, name) else value
        self._save(key, changes)

    def reset(self, key: str) -> None:
        self._require_owner()
        if key not in FIELDS:
            raise ValidationError("field", "no such field")
        self._save(key, dict.fromkeys(EDITABLE))

    def history(self, key: str) -> list[dict[str, Any]]:
        """Every version, newest first; None in a text = the shipped one."""
        self._require_owner()
        sql = f"SELECT * FROM field_help WHERE field_key=? {_NEWEST_FIRST}"  # noqa: S608
        return [dict(row) for row in self.conn.execute(sql, (key,))]

    def import_texts(self, rows: list[dict[str, str]]) -> tuple[int, list[str], list[str]]:
        """A translator's sheet, one dict of `key` and EDITABLE texts per row. An empty cell leaves the text as it
        is; an unchanged one adds no version. A row whose `stamp` is not the current one was exported before a later
        edit and is left out. Returns (fields changed, unknown keys, keys edited since the export)."""
        self._require_owner()
        changed, unknown, stale = 0, [], []
        for row in rows:
            key = row.get("key", "").strip()
            if key not in FIELDS:
                if key:
                    unknown.append(key)
                continue
            before = entry(self.conn, key)
            texts = {n: row[n] for n in EDITABLE if row.get(n, "").strip()}
            made_from = row.get("stamp", "").strip()
            if made_from and made_from != stamp(before):
                if any(value != getattr(before, n) for n, value in texts.items()):
                    stale.append(key)
                continue
            self.edit(key, **texts)  # type: ignore[arg-type]
            changed += entry(self.conn, key) != before
        return changed, unknown, stale

    def _save(self, key: str, changes: dict[str, str | None]) -> None:
        with transaction(self.conn):
            row = _current(self.conn, key)
            old = {n: row[n] if row else None for n in EDITABLE}
            new = old | changes
            if new == old:
                return
            synced = self.conn.execute(
                "SELECT coalesce(max(version), 0) FROM field_help WHERE field_key=? AND sync_state='synced'", (key,)
            ).fetchone()[0]
            _insert(self.conn, key, 0, new, self.session.user_id, "pending", utc_now())
            audit(
                self.conn,
                user_id=self.session.user_id,
                action="Help text change",
                entity=ENTITY,
                entity_id=key,
                detail={"old": old, "new": new},
            )
            enqueue(
                self.conn,
                rpc="sf_set_field_help",
                entity=ENTITY,
                entity_id=key,
                payload={"id": key, "field_key": key, **new, "base_version": synced},
                author_id=self.session.user_id,
            )


def _insert(
    conn: sqlite3.Connection,
    key: str,
    version: int,
    texts: dict[str, Any],
    user_id: str | None,
    sync_state: str,
    updated_at: str,
) -> None:
    conn.execute(
        "INSERT INTO field_help (field_key, version, english, urdu, example, used_in, updated_by, sync_state, "
        "updated_at) VALUES (?,?,?,?,?,?,?,?,?) ON CONFLICT (field_key, version) WHERE version > 0 DO UPDATE SET "
        "english=excluded.english, urdu=excluded.urdu, example=excluded.example, used_in=excluded.used_in, "
        "updated_by=excluded.updated_by, sync_state=excluded.sync_state, updated_at=excluded.updated_at",
        (key, version, *(texts[n] for n in EDITABLE), user_id, sync_state, updated_at),
    )


def apply_server_result(conn: sqlite3.Connection, key: str, outcome: str, result: dict[str, Any]) -> None:
    """Called by the sync engine inside its transaction after the server answered (oldest edit first)."""
    if outcome not in ("applied", "duplicate") or "version" not in result:
        conn.execute(f"UPDATE field_help SET sync_state=? WHERE seq={_OLDEST_UNSENT}", (outcome, key))  # noqa: S608
        return
    rebase_pending(conn, ENTITY, key, result["version"])
    conn.execute(
        f"UPDATE OR REPLACE field_help SET version=?, sync_state='synced' WHERE seq={_OLDEST_UNSENT}",  # noqa: S608
        (result["version"], key),
    )


def on_resend(conn: sqlite3.Connection, key: str) -> None:
    """One new entry carries the latest texts; the unsent edits before it are replaced by it."""
    conn.execute(
        f"UPDATE field_help SET sync_state=CASE seq WHEN {_NEWEST_UNSENT} THEN 'pending' ELSE 'cancelled' END "  # noqa: S608
        f"WHERE field_key=? AND sync_state IN {_UNSENT}",
        (key, key),
    )


def on_cancel(conn: sqlite3.Connection, key: str, never_created: bool, still_open: bool) -> None:
    """A cancelled edit stays in the history; the text before it (or the server's) is current again."""
    which = f"seq={_OLDEST_UNSENT}" if still_open else f"field_key=? AND sync_state IN {_UNSENT}"
    conn.execute(f"UPDATE field_help SET sync_state='cancelled' WHERE {which}", (key,))  # noqa: S608


def apply_server_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    _insert(
        conn, row["field_key"], row["version"], row, row.get("updated_by"), "synced",
        row.get("updated_at") or utc_now(),
    )  # fmt: skip


STREAM = Stream("field_help", "sf_pull_field_help", ENTITY, apply_server_row)
