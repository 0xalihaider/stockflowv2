"""Downloading the books (SYNC-11). Lines are only ever added; a line this PC already has (same id) is skipped."""

from __future__ import annotations

import sqlite3
from typing import Any

from stockflow.sync.pull import Stream


def _columns(conn: sqlite3.Connection, table: str, row: dict[str, Any]) -> dict[str, Any]:
    local = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    return {k: int(v) if isinstance(v, bool) else v for k, v in row.items() if k in local and k != "client_doc_id"}


def _append(table: str):  # type: ignore[no-untyped-def]
    def apply(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
        values = _columns(conn, table, row)
        inserted = conn.execute(
            f"INSERT INTO {table} ({', '.join(values)}) SELECT {', '.join('?' * len(values))} "  # noqa: S608
            f"WHERE NOT EXISTS (SELECT 1 FROM {table} WHERE id=?)",
            [*values.values(), row["id"]],
        ).rowcount
        if not inserted:  # this PC made the line and the server holds it too: it counts from now on
            conn.execute("INSERT OR IGNORE INTO confirmed_line (id) VALUES (?)", (row["id"],))

    return apply


def _month_lock(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    conn.execute(
        "INSERT INTO month_lock (month, locked) VALUES (?,?) ON CONFLICT (month) DO UPDATE SET locked=excluded.locked",
        (row["id"], int(row["locked"])),
    )


def _stream(table: str, apply: Any = None) -> Stream:
    plural = f"{table}es" if table.endswith("s") else f"{table}s"
    return Stream(plural, f"sf_pull_{plural}", table, apply or _append(table))


STREAMS = (
    _stream("month_lock", _month_lock),
    _stream("stock_movement"),
    _stream("ledger_line"),
    _stream("cash_line"),
    _stream("worker_line"),
    _stream("bill"),
    _stream("bill_void"),
    _stream("bill_allocation"),
    _stream("gatepass"),
    _stream("gatepass_event"),
)
