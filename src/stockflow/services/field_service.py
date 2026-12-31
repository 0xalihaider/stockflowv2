"""Field Visibility data (PRD Part 4 §4.2, Part 14 §10.3; ADR-0004 §2).

Read with `effective(conn, session, "screen.field")` or `states(conn, session, "screen")`; pass another user's
Session to see what that user sees. Only the Owner writes rules (PERM-16); sf_set_field_rule checks again.

Services enforce them here. Reads drop hidden keys (`hidden`, `without`); saves go through `Locks`. A shipped
default (cost list, pay flag) only hides what is read, so a Manager still types a new rate as before (PF-05).
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Collection
from decimal import Decimal, InvalidOperation
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.fields import FIELDS, LEVELS, State, refusal, resolve, usable
from stockflow.domain.session import Session
from stockflow.domain.units import TYPED
from stockflow.infrastructure.db.connection import transaction
from stockflow.services.settings_service import read
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

ENTITY = "field_rule"


def _rules(conn: sqlite3.Connection, column: str, value: str | None) -> dict[str, str]:
    rows = conn.execute(
        f"SELECT field_key, level FROM field_rule WHERE {column}=? AND level IS NOT NULL",  # noqa: S608
        (value,),
    )
    return {r["field_key"]: r["level"] for r in rows}


def _resolver(conn: sqlite3.Connection, session: Session, *, stored: bool = False) -> Any:
    """`stored` takes the rules as saved, without the temporary money policy (`fields.usable`)."""
    role = "" if stored else session.role
    args: dict[str, Any] = {
        "user_rules": usable(_rules(conn, "user_id", session.user_id), role),
        "role_rules": usable(_rules(conn, "role", session.role), role),
        "flags": session.permissions.flags,
        "cost_fields": set(read(conn, "cost_fields")),
        "role": session.role,
    }
    return lambda key: resolve(key, **args)


def effective(conn: sqlite3.Connection, session: Session, key: str) -> State:
    """What this user may do with one field. Screen permissions narrow it further (§4.2)."""
    if key not in FIELDS:
        raise ValueError(f"unknown field {key}")
    return _resolver(conn, session)(key)


def states(conn: sqlite3.Connection, session: Session, screen: str) -> dict[str, State]:
    """Every field of one screen, by field name."""
    one = _resolver(conn, session)
    found = {key.split(".", 1)[1]: one(key) for key in FIELDS if key.split(".", 1)[0] == screen}
    if not found:
        raise ValueError(f"unknown screen {screen}")
    return found


# -- enforcement --------------------------------------------------------------------------------------------------
LINE_KEYS = ("lines", "beams_in")  # the data keys that hold rows of fields
_LINE_IDS = ("id", "lot_id", "than_id", "item_id")
_ROW_KEYS = (*LINE_KEYS, "allocations", "lots")


def hidden(conn: sqlite3.Connection, session: Session, screen: str, *, ruled_only: bool = False) -> frozenset[str]:
    """Names not to show. `ruled_only` for a saved entry on this PC: a default never strips what was typed here
    (the server already strips what it sends, PD-39)."""
    found = states(conn, session, screen).items()
    names = frozenset(n for n, s in found if not s.visible and (s.ruled or not ruled_only))
    return names | {typed for name, typed in TYPED.items() if screen == "bora_entry" and name in names}


# as private.money_blind on the server, plus opening balances: the server also holds back a party's opening line
_BOOK_MONEY = ("amount", "bill_total", "bill", "paid_now", "opening_balance")
INCOMPLETE = "Some entries are hidden from your role, so these figures are not complete."


def books_warning(conn: sqlite3.Connection, session: Session) -> str:
    """PD-91: a rule hiding an amount also keeps that entry's bill, ledger and cash lines off this user's PC, so
    balances and totals built from them are partial. "" when nothing is held back.

    A server without migration 20270203 still holds lines back for a rule this app ignores, so the saved rules are
    read; once the server has told this PC what it hides (`field_scrub`), its answer decides."""
    one = _resolver(conn, session, stored=True)
    told = conn.execute("SELECT value FROM app_setting WHERE key='hidden_fields'").fetchone()
    server = None if told is None else set(json.loads(told[0]))
    for key in FIELDS:
        if key.rsplit(".", 1)[1] in _BOOK_MONEY:
            state = one(key)
            if state.ruled and not state.visible and (server is None or key in server):
                return INCOMPLETE
    return ""


def without(data: dict[str, Any], names: Collection[str]) -> dict[str, Any]:
    """`data`, its lines and its allocations without those fields."""
    if "allocated" in names and isinstance(data.get("allocations"), list):  # they add up to it (PERM-15)
        data = data | {"allocations": [without(line, {"amount"}) for line in data["allocations"]]}
    return {
        k: [without(line, names) for line in v] if k in _ROW_KEYS and isinstance(v, list) else v
        for k, v in data.items()
        if k not in names
    }


def same(a: Any, b: Any) -> bool:
    if a == b or str(a) == str(b):  # == for mappings: the server may order their keys differently
        return True
    try:
        return Decimal(str(a)) == Decimal(str(b))
    except InvalidOperation:
        return False


class Locks:
    """The fields of one screen the Owner's rules keep this user from writing (PERM-13, PERM-14).

    `clean` replaces them with the saved value, or drops them so that the builder's default applies; `check`
    then refuses a typed value that differs from what would be saved. A required field with no safe default is
    typed on a new entry even when View only (nothing could be saved otherwise) and locked from then on.
    """

    def __init__(self, conn: sqlite3.Connection, session: Session, screen: str, old: dict[str, Any] | None) -> None:
        found = states(conn, session, screen) if any(k.startswith(f"{screen}.") for k in FIELDS) else {}
        self.old = old
        self.levels = {
            n: s.level
            for n, s in found.items()
            if s.ruled
            and not s.editable
            and (old is not None or not FIELDS[f"{screen}.{n}"].required or FIELDS[f"{screen}.{n}"].default)
        }
        if screen == "bora_entry":
            self.levels |= {typed: self.levels[name] for name, typed in TYPED.items() if name in self.levels}

    def clean(self, data: dict[str, Any]) -> dict[str, Any]:
        if not self.levels:
            return data
        out = self._row(data, self.old)
        for key in LINE_KEYS:
            if isinstance(data.get(key), list):
                before = (self.old or {}).get(key) or []
                out[key] = [self._row(line, _match(line, before)) for line in data[key]]
        return out

    def _row(self, row: dict[str, Any], old: dict[str, Any] | None) -> dict[str, Any]:
        out = {k: v for k, v in row.items() if k not in self.levels}
        out |= {n: old[n] for n in self.levels if old is not None and n in old}
        return out

    def check(self, typed: dict[str, Any], built: dict[str, Any]) -> None:
        if not self.levels:
            return
        self._check(typed, built)
        for key in LINE_KEYS:
            for line, result in zip(typed.get(key) or [], built.get(key) or [], strict=False):
                self._check(line, result)

    def _check(self, typed: dict[str, Any], built: dict[str, Any]) -> None:
        for name, level in self.levels.items():
            value = typed.get(name)
            # a form sends blanks for what it does not show; emptying a View only value is still a change
            if value is None or (level == "hidden" and (value == "" or value is False)):
                continue
            if self.old is None and (value == "" or value is False):
                continue
            if not same(value, built.get(name)):
                raise ValidationError(name, "your role cannot change this")


def _match(line: dict[str, Any], before: list[dict[str, Any]]) -> dict[str, Any] | None:
    for key in _LINE_IDS:
        if line.get(key):
            return next((x for x in before if x.get(key) == line[key]), None)
    return None


class FieldService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session

    def set(self, key: str, level: str | None, *, role: str | None = None, user_id: str | None = None) -> None:
        """Set the rule of a role, or the exception of one user. `level` None removes it."""
        if self.session.role != "owner" or not self.session.permissions.has_flag("manage_fields"):
            raise PermissionDenied("Only the Owner changes Field Visibility")
        if key not in FIELDS:
            raise ValidationError("field", "no such field")
        if level is not None and level not in LEVELS:
            raise ValidationError(key, "must be editable, view or hidden")
        if bool(role) == bool(user_id):
            raise ValidationError(key, "choose a role or one user")
        rule_id = f"{key}|role:{role}" if role else f"{key}|user:{user_id}"
        with transaction(self.conn):
            target = role
            if user_id:
                found = self.conn.execute("SELECT role FROM session_profile WHERE user_id=?", (user_id,)).fetchone()
                target = found["role"] if found else None  # not known here: the server checks
            costs = set(read(self.conn, "cost_fields"))
            reason = refusal(key, level, for_owner=target == "owner", cost_fields=costs, role=target or "")
            if reason:
                raise ValidationError(key, reason)
            row = self.conn.execute("SELECT level, version FROM field_rule WHERE id=?", (rule_id,)).fetchone()
            old, version = (row["level"], row["version"]) if row else (None, 0)
            if old == level:
                return
            _write(self.conn, rule_id, key, role, user_id, level, version, "pending", utc_now())
            audit(
                self.conn,
                user_id=self.session.user_id,
                action="Field visibility change",
                entity=ENTITY,
                entity_id=rule_id,
                detail={"old": old, "new": level},
            )
            enqueue(
                self.conn,
                rpc="sf_set_field_rule",
                entity=ENTITY,
                entity_id=rule_id,
                payload={
                    "id": rule_id,
                    "field_key": key,
                    "role": role,
                    "user_id": user_id,
                    "level": level,
                    "base_version": version,
                },
                author_id=self.session.user_id,
            )


def _write(
    conn: sqlite3.Connection,
    rule_id: str,
    key: str,
    role: str | None,
    user_id: str | None,
    level: str | None,
    version: int,
    sync_state: str,
    updated_at: str,
) -> None:
    conn.execute(
        "INSERT INTO field_rule (id, field_key, role, user_id, level, version, sync_state, updated_at) "
        "VALUES (?,?,?,?,?,?,?,?) ON CONFLICT (id) DO UPDATE SET level=excluded.level, version=excluded.version, "
        "sync_state=excluded.sync_state, updated_at=excluded.updated_at",
        (rule_id, key, role, user_id, level, version, sync_state, updated_at),
    )


def apply_server_result(conn: sqlite3.Connection, rule_id: str, outcome: str, result: dict[str, Any]) -> None:
    """Called by the sync engine inside its transaction after the server answered."""
    if outcome not in ("applied", "duplicate") or "version" not in result:
        conn.execute("UPDATE field_rule SET sync_state=? WHERE id=?", (outcome, rule_id))
        return
    rebase_pending(conn, ENTITY, rule_id, result["version"])
    still_pending = conn.execute(
        "SELECT 1 FROM outbox WHERE entity=? AND entity_id=? AND status NOT IN ('done', 'cancelled')",
        (ENTITY, rule_id),
    ).fetchone()
    conn.execute(
        "UPDATE field_rule SET version=?, sync_state=? WHERE id=?",
        (result["version"], "pending" if still_pending else "synced", rule_id),
    )


def on_resend(conn: sqlite3.Connection, rule_id: str) -> None:
    conn.execute("UPDATE field_rule SET sync_state='pending' WHERE id=?", (rule_id,))


def on_cancel(conn: sqlite3.Connection, rule_id: str, never_created: bool, still_open: bool) -> None:
    """A rule the server never had goes back to none; otherwise the server's rule is downloaded again."""
    if still_open:
        conn.execute("UPDATE field_rule SET sync_state='pending' WHERE id=?", (rule_id,))
        return
    if never_created:
        conn.execute("UPDATE field_rule SET level=NULL, version=0, sync_state='synced' WHERE id=?", (rule_id,))
    else:
        conn.execute("UPDATE field_rule SET sync_state='synced' WHERE id=?", (rule_id,))
    conn.execute("DELETE FROM sync_cursor WHERE stream=?", (STREAM.name,))


def apply_server_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    _write(
        conn, row["id"], row["field_key"], row["role"], row["user_id"], row["level"], row["version"], "synced",
        row.get("updated_at") or utc_now(),
    )  # fmt: skip


STREAM = Stream("field_rules", "sf_pull_field_rules", ENTITY, apply_server_row)
