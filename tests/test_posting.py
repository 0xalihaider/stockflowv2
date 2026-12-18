"""Shared posting (BR-01, INV-E1, FIN-E1, FIN-E6), locked months (BR-11) and refused entries (SYNC-24)."""

import uuid
from datetime import date
from decimal import Decimal

import pytest
from books_support import insert
from posting_support import DAY, cancel, purchase

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import books, gatepass
from stockflow.services.conflict_service import ConflictService
from stockflow.services.posting import Posting, line_id
from stockflow.sync.engine import SyncEngine

OWNER = Session.builtin("owner", "u1")
BOOKS = ("stock_movement", "ledger_line", "cash_line", "bill", "bill_allocation")


@pytest.fixture
def account(conn):
    insert(conn, "account", "a1", opening_balance="550000")


def rows(conn):
    return {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in BOOKS}  # noqa: S608


def state(conn):
    return (
        books.stock_balance(conn, "tana_store", lot_id="lot-1"),
        books.party_balance(conn, "p1"),
        books.account_balance(conn, "a1"),
    )


NOTHING = (0, 0, Decimal(550000))
SAVED = (Decimal(500), Decimal(-100000), Decimal(350000))


class Server:
    def __init__(self, answer):
        self.answer = answer

    def call_rpc(self, rpc, params, *, as_user=None):
        return {"status": self.answer, "reason": "no"}


def send(conn, answer):
    SyncEngine(conn, Server(answer), {}).run_once()


def test_one_save_writes_all_three_books(conn, account):
    purchase(conn)
    assert state(conn) == SAVED
    assert rows(conn) == {"stock_movement": 1, "ledger_line": 2, "cash_line": 1, "bill": 1, "bill_allocation": 1}


def test_a_failure_part_way_leaves_nothing(conn, account):
    with pytest.raises(ValidationError):
        purchase(conn, paid=1.5)  # refused at the fourth line: floats are never money
    assert rows(conn) == dict.fromkeys(BOOKS, 0) and state(conn) == NOTHING
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


def test_saving_the_same_form_again_adds_nothing(conn, account):
    post_id, doc_id = purchase(conn)
    purchase(conn, post_id, doc_id=doc_id)
    assert state(conn) == SAVED and rows(conn)["ledger_line"] == 2


def test_line_ids_are_the_same_on_pc_and_server():
    # md5 of "post|book|n": private.line_id in SQL must agree (supabase/tests/posting_test.sql pins the same value)
    assert line_id("11111111-1111-1111-1111-111111111111", "ledger_line", 1) == "49309a30-19eb-4b42-a072-d76d84bb9423"


def test_cancel_nets_every_book_to_zero_and_only_once(conn, account):
    _, doc_id = purchase(conn)
    cancel(conn, doc_id)
    assert state(conn) == NOTHING
    bill = conn.execute("SELECT id FROM bill").fetchone()[0]
    assert books.bill_state(conn, bill, DAY).status == "Cancelled"
    with pytest.raises(ValidationError, match="nothing"):
        cancel(conn, doc_id)


def test_a_bill_paid_by_another_document_cannot_be_cancelled_first(conn, account):
    _, doc_id = purchase(conn, paid="1000")
    bill = conn.execute("SELECT id FROM bill").fetchone()[0]
    with transaction(conn):
        pay = Posting(conn, post_id=str(uuid.uuid4()), source_id="pay-2", source_no="PAY-0002", on=DAY, user_id="u1")
        pay.allocate("payment", bill, "5")
    with pytest.raises(ValidationError, match="paid"):
        cancel(conn, doc_id)
    assert rows(conn)["stock_movement"] == 1


def test_an_allocation_cannot_exceed_the_balance(conn, account):
    purchase(conn)
    bill = conn.execute("SELECT id FROM bill").fetchone()[0]
    with pytest.raises(ValidationError, match="balance"), transaction(conn):
        Posting(conn, post_id=str(uuid.uuid4()), source_id="p2", source_no="P", on=DAY, user_id="u1").allocate(
            "payment", bill, "100001"
        )


def lock(conn, month="2026-12"):
    conn.execute("INSERT INTO month_lock (month, locked) VALUES (?, 1)", (month,))


def test_a_locked_month_takes_no_new_entry_cancel_or_gatepass(conn, account):
    _, doc_id = purchase(conn)
    lock(conn)
    with pytest.raises(ValidationError, match="locked"):
        purchase(conn)
    with pytest.raises(ValidationError, match="locked"):
        cancel(conn, doc_id, on=date(2027, 1, 2))  # dated outside, but it undoes December
    with pytest.raises(ValidationError, match="locked"), transaction(conn):
        gatepass.create(conn, gatepass.Gatepass("inward", DAY), user_id="u1")
    purchase(conn, on=date(2027, 1, 2))
    conn.execute("UPDATE month_lock SET locked=0")
    cancel(conn, doc_id)


@pytest.mark.parametrize("answer", ["rejected", "conflict"])
def test_a_refused_entry_leaves_the_totals_but_is_kept(conn, account, answer):
    purchase(conn)
    send(conn, answer)
    assert state(conn) == NOTHING
    assert rows(conn)["stock_movement"] == 1
    bill = conn.execute("SELECT id FROM bill").fetchone()[0]
    assert books.bill_state(conn, bill, DAY).status == "Refused"


def test_what_depends_on_a_refused_entry_does_not_count_either(conn, account):
    post_id, _ = purchase(conn)
    purchase(conn, depends_on=[post_id])
    send(conn, "rejected")
    assert state(conn) == NOTHING


def test_send_again_counts_it_again_and_cancel_does_not(conn, account):
    purchase(conn)
    send(conn, "rejected")
    service = ConflictService(conn, OWNER)
    service.resend(service.list_open()[0].seq, "try again")
    assert state(conn) == SAVED
    send(conn, "rejected")
    assert state(conn) == NOTHING
    service.cancel(service.list_open()[0].seq, "give up")
    assert state(conn) == NOTHING and rows(conn)["ledger_line"] == 2


def test_a_refused_cancel_puts_the_entry_back(conn, account):
    _, doc_id = purchase(conn)
    send(conn, "applied")
    cancel(conn, doc_id)
    send(conn, "rejected")
    assert state(conn) == SAVED
