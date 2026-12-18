"""Ledger, cash, bills and gatepasses (BR-03, BR-04, FIN-04, FIN-05, BR-70, BR-72)."""

import sqlite3
from datetime import date
from decimal import Decimal

import pytest
from books_support import insert

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import books, gatepass

TODAY = date(2026, 12, 18)


def refused(conn, statement):
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(statement)


def test_party_balance_is_debits_minus_credits_to_the_last_digit(conn):
    insert(conn, "ledger_line", "1", debit="180000.000000000001")
    insert(conn, "ledger_line", "2", credit="100000")
    insert(conn, "ledger_line", "3", credit="0.1", party_id="p2")
    assert books.party_balance(conn, "p1") == Decimal("80000.000000000001")
    assert books.party_balance(conn, "p2") == Decimal("-0.1")
    assert books.party_balance(conn, "nobody") == 0


@pytest.mark.parametrize("values", [{}, {"debit": "5", "credit": "5"}, {"debit": "-5"}, {"debit": "x"}])
def test_a_ledger_line_is_a_debit_or_a_credit(conn, values):
    with pytest.raises(sqlite3.IntegrityError):
        insert(conn, "ledger_line", "1", **values)


def test_account_balance_is_opening_plus_in_minus_out(conn):
    insert(conn, "account", "a1", opening_balance="550000")
    insert(conn, "cash_line", "1", money_out="200000")
    insert(conn, "cash_line", "2", money_in="0.30")
    assert books.account_balance(conn, "a1") == Decimal("350000.30")
    with pytest.raises(sqlite3.IntegrityError):
        insert(conn, "cash_line", "3", money_in="1", money_out="1")


@pytest.mark.parametrize("table", ["ledger_line", "cash_line", "bill", "bill_allocation"])
def test_the_books_cannot_be_changed_or_removed(conn, table):
    insert(conn, "bill", "b1")
    amounts = {"ledger_line": {"debit": "1"}, "cash_line": {"money_in": "1"}, "bill_allocation": {"amount": "1"}}
    if table != "bill":
        insert(conn, table, "r1", **amounts[table])
    refused(conn, f"UPDATE {table} SET source_no='changed'")  # noqa: S608
    refused(conn, f"DELETE FROM {table}")  # noqa: S608
    refused(conn, f"INSERT OR REPLACE INTO {table} SELECT * FROM {table}")  # noqa: S608


@pytest.mark.parametrize(
    ("paid", "today", "status", "overdue"),
    [
        ([], TODAY, "Unpaid", False),
        (["2500"], TODAY, "Partly Paid", False),
        (["2500", "2500"], date(2027, 1, 1), "Paid", False),
        ([], date(2027, 1, 1), "Unpaid", True),
        ([], date(2026, 12, 31), "Unpaid", False),
        (["2500", "-2500"], TODAY, "Unpaid", False),
    ],
)
def test_bill_paid_balance_and_status_come_from_allocations(conn, paid, today, status, overdue):
    insert(conn, "bill", "b1")
    for number, amount in enumerate(paid):
        insert(conn, "bill_allocation", str(number), amount=amount)
    state = books.bill_state(conn, "b1", today)
    assert (state.paid, state.balance) == (sum(map(Decimal, paid)), 5000 - sum(map(Decimal, paid)))
    assert (state.status, state.overdue) == (status, overdue)


def test_a_voided_bill_is_cancelled_and_owes_nothing(conn):
    insert(conn, "bill", "b1")
    conn.execute("INSERT INTO bill_void (id, bill_id, void_date, reason, created_at) VALUES ('v','b1','d','r','t')")
    state = books.bill_state(conn, "b1", date(2027, 1, 1))
    assert (state.status, state.balance, state.overdue) == ("Cancelled", 0, False)


def make_pass(conn, direction="outward", source_type="sizing_input", **extra):
    with transaction(conn):
        return gatepass.create(
            conn,
            gatepass.Gatepass(direction, TODAY, source_type=source_type, source_id="s1", source_no="SI-001", **extra),
            user_id="u1",
        )


def test_a_gatepass_takes_its_series_and_links_to_its_source(conn):
    first, second = make_pass(conn), make_pass(conn, "inward", "bora")
    rows = conn.execute("SELECT id, gatepass_no, source_no FROM gatepass ORDER BY gatepass_no").fetchall()
    assert [tuple(r) for r in rows] == [(second, "GP-IN-001", "SI-001"), (first, "GP-OUT-001", "SI-001")]


@pytest.mark.parametrize(("source_type", "returnable"), [("sizing_input", True), ("sales_invoice", False)])
def test_returnable_defaults_follow_the_source(conn, source_type, returnable):
    pass_id = make_pass(conn, source_type=source_type)
    assert gatepass.return_status(conn, pass_id) == ("Pending" if returnable else "")


def test_a_returnable_gatepass_is_marked_returned_once(conn):
    pass_id = make_pass(conn)
    with transaction(conn):
        gatepass.mark_returned(conn, pass_id, source_id="so1", user_id="u1")
    assert gatepass.return_status(conn, pass_id) == "Returned"
    with pytest.raises(ValidationError, match="already"), transaction(conn):
        gatepass.mark_returned(conn, pass_id, source_id="so2", user_id="u1")
    refused(conn, "DELETE FROM gatepass")
    refused(conn, "UPDATE gatepass_event SET kind='left_gate'")


def test_a_gatepass_needs_the_save_transaction(conn):
    with pytest.raises(RuntimeError, match="transaction"):
        gatepass.create(conn, gatepass.Gatepass("outward", TODAY), user_id=Session.builtin("owner").user_id)
