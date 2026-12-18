"""SQLite connection with the settings every connection needs (SYNC-02).

- foreign_keys=ON (off by default, per connection)
- journal_mode=WAL, synchronous=FULL (power cuts are common; FULL keeps committed outbox rows)
- busy_timeout so a second connection waits instead of failing
- explicit transactions: `with transaction(conn):` runs BEGIN IMMEDIATE ... COMMIT/ROLLBACK
- one connection per thread (sqlite3 check_same_thread default)
- Decimal stored as TEXT; columns declared DECTEXT or DECIMAL come back as Decimal. New columns use DECTEXT:
  SQLite gives DECIMAL numeric affinity and stores a float.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from decimal import Decimal
from pathlib import Path

sqlite3.register_adapter(Decimal, str)
for _name in ("DECTEXT", "DECIMAL"):
    sqlite3.register_converter(_name, lambda b: Decimal(b.decode()))

BUSY_TIMEOUT_MS = 5000


class _DecimalSum:
    """dsum(column): an exact SUM for DECTEXT columns. SUM() would add floats."""

    def __init__(self) -> None:
        self.total = Decimal(0)

    def step(self, value: object) -> None:
        if value is not None:
            self.total += Decimal(value.decode() if isinstance(value, bytes) else str(value))

    def finalize(self) -> str:
        return str(self.total)


def connect(path: Path | str) -> sqlite3.Connection:
    conn = sqlite3.connect(
        path,
        autocommit=True,  # we issue BEGIN/COMMIT ourselves (see transaction())
        detect_types=sqlite3.PARSE_DECLTYPES,
        timeout=BUSY_TIMEOUT_MS / 1000,
    )
    conn.row_factory = sqlite3.Row
    conn.create_aggregate("dsum", 1, _DecimalSum)  # type: ignore[arg-type]
    conn.execute("PRAGMA foreign_keys = ON")
    conn.execute(f"PRAGMA busy_timeout = {BUSY_TIMEOUT_MS}")
    mode = conn.execute("PRAGMA journal_mode = WAL").fetchone()[0]
    if str(mode).lower() != "wal" and str(path) != ":memory:":
        raise RuntimeError(f"WAL not available for {path} (network drive?). Keep the database on a local disk.")
    conn.execute("PRAGMA synchronous = FULL")
    return conn


@contextmanager
def transaction(conn: sqlite3.Connection) -> Iterator[sqlite3.Connection]:
    """One Save = one transaction. Takes the write lock up front (BEGIN IMMEDIATE)."""
    conn.execute("BEGIN IMMEDIATE")
    try:
        yield conn
    except BaseException:
        conn.execute("ROLLBACK")
        raise
    else:
        conn.execute("COMMIT")
