"""Write an outbox row inside the caller's transaction (SYNC-01)."""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import UTC, datetime
from decimal import Decimal
from typing import Any


def utc_now() -> str:
    return datetime.now(UTC).isoformat(timespec="milliseconds")


def _json_default(value: object) -> str:
    if isinstance(value, Decimal):
        return str(value)  # exact decimals travel as strings
    raise TypeError(f"not JSON serialisable: {type(value).__name__}")


def enqueue(
    conn: sqlite3.Connection,
    *,
    rpc: str,
    entity: str,
    entity_id: str,
    payload: dict[str, Any],
    client_doc_id: str | None = None,
) -> str:
    """Add one document to the outbox. Must run inside `transaction(conn)` with the business rows."""
    if not conn.in_transaction:
        raise RuntimeError("enqueue() must be called inside the same transaction as the business write")
    doc_id = client_doc_id or str(uuid.uuid4())
    body = dict(payload, client_doc_id=doc_id)
    conn.execute(
        "INSERT INTO outbox (client_doc_id, rpc, entity, entity_id, payload, created_at) VALUES (?,?,?,?,?,?)",
        (doc_id, rpc, entity, entity_id, json.dumps(body, default=_json_default), utc_now()),
    )
    return doc_id


def audit(
    conn: sqlite3.Connection, *, user_id: str | None, action: str, entity: str, entity_id: str, detail: dict[str, Any]
) -> None:
    conn.execute(
        "INSERT INTO audit_log (at_local, user_id, action, entity, entity_id, detail) VALUES (?,?,?,?,?,?)",
        (utc_now(), user_id, action, entity, entity_id, json.dumps(detail, default=_json_default)),
    )


def rebase_pending(conn: sqlite3.Connection, entity: str, entity_id: str, server_version: int) -> None:
    """After the server accepted version N, unsent later edits of the same record start from N.

    Safe because later rows of one record are never sent before earlier ones are done (SYNC-05), so a
    row still 'pending' with 0 attempts has never left this PC.
    """
    rows = conn.execute(
        "SELECT seq, payload FROM outbox WHERE entity=? AND entity_id=? AND status='pending' AND attempts=0",
        (entity, entity_id),
    ).fetchall()
    for seq, payload in rows:
        body = json.loads(payload)
        body["base_version"] = server_version
        conn.execute("UPDATE outbox SET payload=? WHERE seq=?", (json.dumps(body), seq))


def counts(conn: sqlite3.Connection) -> dict[str, int]:
    rows = conn.execute("SELECT status, count(*) FROM outbox WHERE status != 'done' GROUP BY status").fetchall()
    result = {"pending": 0, "retry": 0, "rejected": 0, "conflict": 0}
    result.update({r[0]: r[1] for r in rows})
    return result
