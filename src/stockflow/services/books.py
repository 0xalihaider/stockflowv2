"""Balances worked out from the books (BR-02, BR-03, BR-04, FIN-04, FIN-05). Nothing here is ever stored."""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass
from datetime import date
from decimal import Decimal

ZERO = Decimal(0)


def _sum(conn: sqlite3.Connection, sql: str, *args: object) -> Decimal:
    return Decimal(conn.execute(sql, args).fetchone()[0] or 0)  # NULL when there are no rows


def party_balance(conn: sqlite3.Connection, party_id: str) -> Decimal:
    """Positive = they owe us (F-25)."""
    sql = "SELECT dsum(debit) FROM ledger_line_live WHERE party_id=?"
    credit = "SELECT dsum(credit) FROM ledger_line_live WHERE party_id=?"
    return _sum(conn, sql, party_id) - _sum(conn, credit, party_id)


def cloth_held(conn: sqlite3.Connection, party_id: str) -> Decimal:
    """Meters of our or client cloth now at this processor (§8.1): the sum of its movements (INV-01)."""
    return _sum(
        conn,
        "SELECT dsum(quantity) FROM stock_movement_live WHERE place='at_processor' AND processor_party_id=?",
        party_id,
    )


def account_balance(conn: sqlite3.Connection, account_id: str) -> Decimal:
    opening = conn.execute("SELECT opening_balance FROM account WHERE id=?", (account_id,)).fetchone()
    money_in = _sum(conn, "SELECT dsum(money_in) FROM cash_line_live WHERE account_id=?", account_id)
    money_out = _sum(conn, "SELECT dsum(money_out) FROM cash_line_live WHERE account_id=?", account_id)
    return (opening[0] if opening else ZERO) + money_in - money_out


def worker_balance(conn: sqlite3.Connection, employee_id: str) -> Decimal:
    """F-41: earned + adjustments - advances - paid - deductions. Positive = we owe the worker (PD-47)."""
    return _sum(conn, "SELECT dsum(amount) FROM worker_line_live WHERE employee_id=?", employee_id)


STOCK_KEYS = ("lot_id", "beam_id", "than_id", "quality_id", "grade", "loom_id", "sizing_party_id",
              "sizing_input_id", "waste_source", "owner", "owner_party_id", "unit",
              "printed_lot_id", "packed_lot_id", "fent_lot_id", "design_id", "processor_party_id", "issue_id",
              "input_stage", "sale_id")  # fmt: skip


def stock_balance(conn: sqlite3.Connection, place: str, **keys: str) -> Decimal:
    """What is at a place (BR-02), narrowed by lot, beam, than, owner and so on."""
    if unknown := set(keys) - set(STOCK_KEYS):
        raise ValueError(f"not a stock key: {unknown}")
    where = "".join(f" AND {k}=?" for k in keys)  # names checked above, values bound
    sql = f"SELECT dsum(quantity) FROM stock_movement_live WHERE place=?{where}"  # noqa: S608
    return _sum(conn, sql, place, *keys.values())


@dataclass(frozen=True)
class BillState:
    total: Decimal
    paid: Decimal
    balance: Decimal
    status: str  # Unpaid, Partly Paid, Paid, Cancelled, Refused (SYNC-24)
    overdue: bool


def bill_state(conn: sqlite3.Connection, bill_id: str, today: date) -> BillState:
    bill = conn.execute("SELECT total, due_date FROM bill WHERE id=?", (bill_id,)).fetchone()
    if bill is None:
        raise ValueError(f"no such bill: {bill_id}")
    total: Decimal = bill["total"]
    paid = _sum(conn, "SELECT dsum(amount) FROM bill_allocation_live WHERE bill_id=?", bill_id)
    if not conn.execute("SELECT 1 FROM bill_live WHERE id=?", (bill_id,)).fetchone():
        return BillState(total, paid, ZERO, "Refused", False)
    if conn.execute("SELECT 1 FROM bill_void_live WHERE bill_id=?", (bill_id,)).fetchone():
        return BillState(total, paid, ZERO, "Cancelled", False)
    status = "Unpaid" if paid == 0 else "Partly Paid" if paid < total else "Paid"
    balance = total - paid
    return BillState(total, paid, balance, status, balance > 0 and today > date.fromisoformat(bill["due_date"]))
