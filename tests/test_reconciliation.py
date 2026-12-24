"""The books must agree with each other (FIN-E4, INV-R identities)."""

import pytest
from books_support import insert
from posting_support import cancel, purchase

from stockflow.app import check_books
from stockflow.services.reconciliation import reconcile


@pytest.fixture
def books_(conn):
    insert(conn, "account", "a1", opening_balance="550000")
    purchase(conn)
    _, doc = purchase(conn)
    cancel(conn, doc)
    return conn


def movement(conn, row_id, quantity, **extra):
    row = {"id": row_id, "move_date": "2026-12-18", "place": "tana_store", "lot_id": "lot-1", "owner": "own",
           "quantity": quantity, "unit": "lbs", "source_type": "adjustment", "source_id": "x", "source_no": "x",
           "created_at": "t"} | extra  # fmt: skip
    conn.execute(f"INSERT INTO stock_movement ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",  # noqa: S608
                 list(row.values()))  # fmt: skip


def test_good_books_have_no_differences(books_):
    assert reconcile(books_) == []


def bill_of(conn):
    return conn.execute("SELECT id FROM bill ORDER BY rowid").fetchone()[0]


BREAKS = {
    "INV-05": lambda c: movement(c, "b", "-501"),
    "INV-R9": lambda c: movement(c, "b", "-1", reverses_id=c.execute("SELECT id FROM stock_movement").fetchone()[0]),
    "INV-R1": lambda c: movement(c, "b", "5", source_type="dispatch"),
    "INV-R8": lambda c: [
        movement(
            c,
            i,
            "100",
            place="grey_cloth",
            unit="m",
            than_id="t1",
            quality_id="q",
            grade="A",
            lot_id=None,
            source_type="doffing",
        )  # fmt: skip
        for i in ("b1", "b2")
    ],
    "FIN-E4 bill": lambda c: insert(c, "bill_allocation", "b", bill_id=bill_of(c), amount="999999"),
    "FIN-E4 ledger": lambda c: insert(c, "bill", "b", source_id="no-ledger", total="7"),
    "FIN-E4 account": lambda c: insert(c, "cash_line", "b", account_id="gone", money_in="1"),
}


@pytest.mark.parametrize("rule", BREAKS)
def test_a_broken_row_is_reported(books_, rule):
    BREAKS[rule](books_)
    assert rule in {f.rule for f in reconcile(books_)}


def test_the_command_reports_and_sets_the_exit_code(books_, db_path, capsys):
    assert check_books(db_path) == 0
    assert "agree" in capsys.readouterr().out
    movement(books_, "b", "-9999")
    assert check_books(db_path) == 1
    assert "INV-05" in capsys.readouterr().out
