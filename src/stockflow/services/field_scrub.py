"""Take off this PC what the signed-in user may no longer see (PRD Part 4 §4.2 rule 6, PERM-E7, SYNC-29).

The server says which fields it no longer sends (`sf_hidden_fields`). Those values are removed from the local copy
of what the server already holds, and every download starts again: a field that became visible comes back.
Anything not yet on the server is left alone (SYNC-10), and no record is deleted: only values. The books are
append-only and keep the lines they already had (the server sends no new ones, the screens hide the amounts).
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Collection
from typing import Any

from stockflow.infrastructure.db.connection import transaction
from stockflow.services.field_service import without
from stockflow.services.masters import MASTERS, Master, default_of
from stockflow.services.party_service import PARTY
from stockflow.sync.pull import PullGateway

RPC = "sf_hidden_fields"
KEY = "hidden_fields"  # app_setting: what this PC's copy was last cleaned for
_PAID = ("amount", "allocated", "advance", "balance")  # of the payment a hidden Paid Now made
_SENT = ("done", "cancelled")  # outbox rows that will not be sent again
_UNSENT = f"SELECT entity_id FROM outbox WHERE entity=? AND status NOT IN {_SENT}"  # noqa: S608


def refresh(conn: sqlite3.Connection, gateway: PullGateway) -> bool:
    """Ask the server, clean if the answer changed. Returns whether it did."""
    keys = sorted({str(row["key"]) for row in gateway.pull(RPC, {}) if "key" in row})
    saved = conn.execute("SELECT value FROM app_setting WHERE key=?", (KEY,)).fetchone()
    if saved is None and not keys:  # keep the answer: `books_warning` must know nothing is held back
        with transaction(conn):
            conn.execute("INSERT INTO app_setting (key, value) VALUES (?, '[]')", (KEY,))
        return False
    if keys == (json.loads(saved[0]) if saved else []):
        return False
    with transaction(conn):
        _clean(conn, keys)
        conn.execute("DELETE FROM sync_cursor")
        conn.execute("DELETE FROM server_copy")  # a cache of server rows; downloaded again without the fields
        conn.execute(
            "INSERT INTO app_setting (key, value) VALUES (?,?) ON CONFLICT (key) DO UPDATE SET value=excluded.value",
            (KEY, json.dumps(keys)),
        )
    return True


def _clean(conn: sqlite3.Connection, keys: Collection[str]) -> None:
    hidden: dict[str, set[str]] = {}
    for key in keys:
        screen, name = key.split(".", 1)
        hidden.setdefault(screen, set()).add(name)
    _documents(conn, hidden)
    for master in (*MASTERS.values(), PARTY):
        if names := hidden.get(master.entity):
            _master(conn, master, names)


def _documents(conn: sqlite3.Connection, hidden: dict[str, set[str]]) -> None:
    unsent = {r[0] for r in conn.execute(_UNSENT, ("document",))}
    rows = conn.execute(
        "SELECT d.id, d.doc_type, d.parent_id, d.data, p.doc_type AS parent_type FROM document AS d "
        "LEFT JOIN document AS p ON p.id = d.parent_id WHERE d.sync_state='synced'"
    ).fetchall()
    for row in rows:
        if row["id"] in unsent or row["parent_id"] in unsent:
            continue
        names = hidden.get(row["doc_type"], set()) | hidden.get("*", set())
        if "paid_now" in hidden.get(row["parent_type"] or "", set()) and row["doc_type"] == "payment":
            names |= set(_PAID)
        if not names:
            continue
        data = json.loads(row["data"])
        kept = without(data, names)
        if kept != data:
            conn.execute("UPDATE document SET data=? WHERE id=?", (json.dumps(kept), row["id"]))
        _history(conn, "document", row["id"], names)


def _master(conn: sqlite3.Connection, master: Master, names: set[str]) -> None:
    table = master.entity
    unsent = {r[0] for r in conn.execute(_UNSENT, (table,))}
    ids = [
        r[0]
        for r in conn.execute(f"SELECT id FROM {table} WHERE sync_state='synced'")  # noqa: S608
        if r[0] not in unsent
    ]
    columns = {r[1]: r for r in conn.execute(f"PRAGMA table_info({table})")}
    for f in master.fields:
        if f.name not in names or f.name not in columns:
            continue
        value: Any = None
        if columns[f.name][3]:  # NOT NULL: the field's safe default stands in
            value = default_of(conn, f)
            value = "" if value is None else str(value)
        conn.executemany(f"UPDATE {table} SET {f.name}=? WHERE id=?", [(value, i) for i in ids])  # noqa: S608
    if table == "employee":  # pay is kept apart: a copy of the server's rows only
        if "rate" in names:
            conn.executemany("DELETE FROM employee_pay WHERE id=?", [(i,) for i in ids])
        else:
            for f in master.fields:
                if f.pay and f.name in names:
                    conn.executemany(f"UPDATE employee_pay SET {f.name}=NULL WHERE id=?", [(i,) for i in ids])  # noqa: S608
    for record_id in ids:
        _history(conn, table, record_id, names)


def _history(conn: sqlite3.Connection, entity: str, entity_id: str, names: set[str]) -> None:
    """The same values in what was sent and in this PC's audit trail."""
    for seq, payload in conn.execute(
        f"SELECT seq, payload FROM outbox WHERE entity=? AND entity_id=? AND status IN {_SENT}",  # noqa: S608
        (entity, entity_id),
    ).fetchall():
        conn.execute("UPDATE outbox SET payload=? WHERE seq=?", (json.dumps(_strip(json.loads(payload), names)), seq))
    for row_id, detail in conn.execute(
        "SELECT id, detail FROM audit_log WHERE entity=? AND entity_id=? AND detail IS NOT NULL", (entity, entity_id)
    ).fetchall():
        kept = _strip(json.loads(detail), names)
        conn.execute("UPDATE audit_log SET detail=? WHERE id=?", (json.dumps(kept), row_id))


def _strip(value: Any, names: set[str]) -> Any:
    if isinstance(value, dict):
        return {k: _strip(v, names) for k, v in value.items() if k not in names}
    if isinstance(value, list):
        return [_strip(v, names) for v in value]
    return value
