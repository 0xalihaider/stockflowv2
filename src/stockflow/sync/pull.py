"""Pull side of the sync loop. Pure Python (no Qt) so it can be tested directly.

Each stream is one server function `rpc(since, max_rows)` returning rows ordered by `change_id`, which the server
issues in commit order, so a saved cursor never skips anything (SYNC-11). Client clocks play no part (SYNC-18).
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any, Protocol

from stockflow.infrastructure.db.connection import transaction

PAGE = 500


class PullGateway(Protocol):
    def pull(self, rpc: str, params: dict[str, Any]) -> list[dict[str, Any]]: ...


@dataclass(frozen=True)
class Stream:
    name: str  # key of the saved cursor
    rpc: str
    entity: str  # the outbox entity of the same records
    apply: Callable[[sqlite3.Connection, dict[str, Any]], None]  # insert or update one row; safe to repeat


def _has_unsent(conn: sqlite3.Connection, entity: str, entity_id: str) -> bool:
    found = conn.execute(
        "SELECT 1 FROM outbox WHERE entity=? AND entity_id=? AND status NOT IN ('done', 'cancelled') LIMIT 1",
        (entity, entity_id),
    ).fetchone()
    return found is not None


def pull_stream(conn: sqlite3.Connection, gateway: PullGateway, stream: Stream, page: int = PAGE) -> int:
    """Download everything newer than the saved cursor. Returns how many rows were applied.

    Each batch and its cursor are written in one transaction. A record with an unsent local edit is left alone
    (SYNC-10), and the saved cursor stays behind it so that the server's version is offered again later.
    """
    saved = conn.execute("SELECT cursor FROM sync_cursor WHERE stream=?", (stream.name,)).fetchone()
    since = saved[0] if saved else 0
    held: int | None = None  # the cursor may not pass this until the skipped row has been applied
    applied = 0
    while True:
        rows = gateway.pull(stream.rpc, {"since": since, "max_rows": page})
        newest = max((row["change_id"] for row in rows), default=since)
        if newest <= since:  # nothing new (also stops a server that ignores the cursor)
            return applied
        with transaction(conn):  # the unsent check is inside: a Save cannot slip in between it and the write
            for row in rows:
                if _has_unsent(conn, stream.entity, str(row["id"])):
                    before = row["change_id"] - 1
                    held = before if held is None else min(held, before)
                    conn.execute(  # kept so the Owner can compare the two
                        "INSERT OR REPLACE INTO server_copy (entity, entity_id, data) VALUES (?,?,?)",
                        (stream.entity, str(row["id"]), json.dumps(row)),
                    )
                else:
                    conn.execute(
                        "DELETE FROM server_copy WHERE entity=? AND entity_id=?", (stream.entity, str(row["id"]))
                    )
                    stream.apply(conn, row)
                    applied += 1
            conn.execute(
                "INSERT INTO sync_cursor (stream, cursor) VALUES (?,?) "
                "ON CONFLICT (stream) DO UPDATE SET cursor=excluded.cursor",
                (stream.name, newest if held is None else held),
            )
        if len(rows) < page:
            return applied
        since = newest
