"""Locked months (BR-11, FIN-E8). The server enforces this with triggers; this is the same check before saving."""

from __future__ import annotations

import sqlite3
from datetime import date

from stockflow.domain.errors import ValidationError


def check_month_open(conn: sqlite3.Connection, on: date | str) -> None:
    month = str(on)[:7]
    if conn.execute("SELECT 1 FROM month_lock WHERE month=? AND locked=1", (month,)).fetchone():
        raise ValidationError("date", f"{month} is locked; the Owner must unlock it first")
