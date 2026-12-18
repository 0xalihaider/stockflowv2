"""Possible duplicates (SYNC-25): likely repeats the server cannot refuse. A warning only, never a block.

Each screen registers its rule for its document type; a rule returns one line per matching entry.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date
from typing import Any

from stockflow.domain.money import display, to_decimal

Rule = Callable[[sqlite3.Connection, dict[str, Any]], list[str]]
RULES: dict[str, Rule] = {}


def register(doc_type: str, rule: Rule) -> None:
    RULES[doc_type] = rule


def find(conn: sqlite3.Connection, doc_type: str, data: dict[str, Any]) -> list[str]:
    rule = RULES.get(doc_type)
    return rule(conn, data) if rule else []


def _line(number: str, on: str, amount: object) -> str:
    return f"{number} on {date.fromisoformat(on):%d-%m-%Y}: Rs {display(to_decimal(amount))}"


def _same_payment(conn: sqlite3.Connection, data: dict[str, Any]) -> list[str]:
    """Same party, amount and day."""
    rows = conn.execute(
        "SELECT source_no, entry_date, debit FROM ledger_line_live AS l WHERE source_type='payment' AND party_id=? "
        "AND entry_date=? AND reverses_id IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM ledger_line_live WHERE reverses_id=l.id)",
        (data["party_id"], data["date"].isoformat()),
    )
    amount = to_decimal(data["amount"])
    return [_line(r["source_no"], r["entry_date"], r["debit"]) for r in rows if to_decimal(r["debit"]) == amount]


def _same_bill(conn: sqlite3.Connection, data: dict[str, Any]) -> list[str]:
    """Same supplier, total and day."""
    rows = conn.execute(
        "SELECT source_no, bill_date, total FROM bill_live WHERE direction='payable' AND party_id=? AND bill_date=? "
        "AND id NOT IN (SELECT bill_id FROM bill_void_live)",
        (data["party_id"], data["date"].isoformat()),
    )
    total = to_decimal(data["total"])
    return [_line(r["source_no"], r["bill_date"], r["total"]) for r in rows if r["total"] == total]


register("payment", _same_payment)
register("purchase_bill", _same_bill)
