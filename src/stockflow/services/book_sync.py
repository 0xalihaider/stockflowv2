"""Downloading the books (SYNC-11). Lines are only ever added; a line this PC already has (same id) is skipped."""

from __future__ import annotations

import logging
import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.engine import PullRefused, TransientError
from stockflow.sync.pull import PullGateway, Stream

log = logging.getLogger(__name__)


def _columns(conn: sqlite3.Connection, table: str, row: dict[str, Any]) -> dict[str, Any]:
    local = {r[1] for r in conn.execute(f"PRAGMA table_info({table})")}
    return {k: int(v) if isinstance(v, bool) else v for k, v in row.items() if k in local and k != "client_doc_id"}


_FIGURES = ("quantity", "debit", "credit", "money_in", "money_out", "total", "amount", "rate")
_SERVER = "~server"  # id of the server's figures when this PC already holds the line with other ones


def _figure(value: Any) -> Decimal:
    return Decimal(str(value)).quantize(Decimal("0.000001"))


def _differs(conn: sqlite3.Connection, table: str, values: dict[str, Any]) -> bool:
    local = conn.execute(f"SELECT * FROM {table} WHERE id=?", (values["id"],)).fetchone()  # noqa: S608
    for name in _FIGURES:
        theirs, ours = values.get(name), local[name] if name in local.keys() else None  # noqa: SIM118
        if theirs is not None and ours is not None and _figure(theirs) != _figure(ours):
            return True
    return False


def _supersede(conn: sqlite3.Connection, line_id: str) -> bool:
    return conn.execute("INSERT OR IGNORE INTO superseded_line (id) VALUES (?)", (line_id,)).rowcount == 1


_BOOKS = ("stock_movement", "ledger_line", "cash_line", "worker_line", "bill", "bill_allocation")
_HELD_RPC, _BATCH = "sf_lines_held", 500  # the server answers at most this many ids at once


def differences(conn: sqlite3.Connection, user_id: str, gateway: PullGateway | None = None) -> int:
    """Stop counting lines the server never made; return how many. Call only after every download finished.

    Such a line belongs to an entry the server accepted and was never downloaded: the server worked the entry out
    differently (another PC got there first). Only the Owner is sent every line (PD-91), so for anyone else a missing
    one means nothing until the server is asked whether it holds that id. Nothing is deleted; a line that arrives
    later counts again.
    """
    role = conn.execute("SELECT role FROM session_profile WHERE user_id=?", (user_id,)).fetchone()
    if not role:
        return 0
    unsent = [
        (table, r[0])
        for table in _BOOKS
        for r in conn.execute(
            f"SELECT id FROM {table} WHERE id NOT IN (SELECT id FROM confirmed_line) "  # noqa: S608
            "AND id NOT IN (SELECT id FROM superseded_line) AND client_doc_id IN "
            "(SELECT client_doc_id FROM outbox WHERE entity='document' AND status='done')"
        )
    ]
    held: set[str] = set()
    if role[0] != "owner":
        if gateway is None:
            return 0
        try:
            for start in range(0, len(unsent), _BATCH):
                ids = [line_id for _, line_id in unsent[start : start + _BATCH]]
                held |= {str(r["id"]) for r in gateway.pull(_HELD_RPC, {"ids": ids})}
        except PullRefused, TransientError:  # no answer, or a server without 20270200 (PGRST202): change nothing
            log.warning("the server cannot say which lines it holds", exc_info=True)
            return 0
    with transaction(conn):
        for line_id in held:
            conn.execute("INSERT OR IGNORE INTO confirmed_line (id) VALUES (?)", (line_id,))
        return sum(_supersede(conn, line_id) for _, line_id in unsent if line_id not in held)


def _append(table: str):  # type: ignore[no-untyped-def]
    def apply(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
        values = _columns(conn, table, row)
        if values.get("reverses_id"):  # a reversal of a corrected line reverses the server's figures
            copy = f"{values['reverses_id']}{_SERVER}"
            if conn.execute(f"SELECT 1 FROM {table} WHERE id=?", (copy,)).fetchone():  # noqa: S608
                values["reverses_id"] = copy
        line_id = row["id"]
        held = conn.execute(f"SELECT 1 FROM {table} WHERE id=?", (line_id,)).fetchone()  # noqa: S608
        if held and table != "bill" and _differs(conn, table, values):  # SYNC-02: count the server's figures
            _supersede(conn, line_id)
            line_id = values["id"] = f"{line_id}{_SERVER}"
        else:  # also a line that was set aside as missing and has arrived after all
            conn.execute(
                "DELETE FROM superseded_line WHERE id=? AND NOT EXISTS (SELECT 1 FROM "  # noqa: S608
                f"{table} WHERE id=?)",
                (line_id, f"{line_id}{_SERVER}"),
            )
        inserted = conn.execute(
            f"INSERT INTO {table} ({', '.join(values)}) SELECT {', '.join('?' * len(values))} "  # noqa: S608
            f"WHERE NOT EXISTS (SELECT 1 FROM {table} WHERE id=?)",
            [*values.values(), line_id],
        ).rowcount
        if not inserted or line_id != row["id"]:  # the server holds it: it counts from now on
            conn.execute("INSERT OR IGNORE INTO confirmed_line (id) VALUES (?)", (line_id,))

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
