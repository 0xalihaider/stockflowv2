"""The Worker Ledger, the fourth book (P6R-05; BR-01, FIN-60, FIN-E1, INV-E1, SYNC-31, F-41, PD-47)."""

import sqlite3
import uuid
from decimal import Decimal

import pytest
from books_support import insert
from posting_support import DAY

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import books
from stockflow.services.book_sync import STREAMS
from stockflow.services.posting import EARNING_SOURCES, Posting, already_saved, line_id
from stockflow.services.reconciliation import reconcile
from stockflow.sync.engine import SyncEngine
from stockflow.sync.outbox import enqueue
from stockflow.sync.pull import pull_stream

BOOKS = ("stock_movement", "ledger_line", "cash_line", "worker_line")
NOTHING = (0, 0, 0, 0)
SAVED = (Decimal(500), Decimal(-1000), Decimal(-8000), Decimal("2000.10"))


@pytest.fixture
def account(conn):
    insert(conn, "account", "a1")


def document(conn, post_id=None, doc_id=None, *, wage="10000.10", paid="8000"):
    """A made-up document writing all four books: cloth in, a party owed, a weaver earns and is paid."""
    post_id, doc_id = post_id or str(uuid.uuid4()), doc_id or str(uuid.uuid4())
    with transaction(conn):
        if already_saved(conn, post_id):
            return post_id, doc_id
        post = Posting(conn, post_id=post_id, source_id=doc_id, source_no="X-1", on=DAY, user_id="u1")
        post.movement("bora", "tana_store", "500", "lbs", lot_id="lot-1")
        post.ledger("bora", "p1", credit="1000")
        post.cash("wages", "a1", money_out=paid)
        post.worker("salary_sheet", "w1", "earned", wage)
        post.worker("pay_worker", "w1", "paid", paid)
        enqueue(conn, rpc="sf_test", entity="test", entity_id=doc_id, payload={"id": doc_id}, author_id="u1",
                client_doc_id=post_id)  # fmt: skip
    return post_id, doc_id


def cancel(conn, doc_id):
    post_id = str(uuid.uuid4())
    with transaction(conn):
        post = Posting(conn, post_id=post_id, source_id=doc_id, source_no="X-1", on=DAY, user_id="u1")
        post.reverse(reason="typed wrong")
        enqueue(conn, rpc="sf_test_cancel", entity="test", entity_id=doc_id, payload={}, author_id="u1",
                client_doc_id=post_id)  # fmt: skip


def state(conn):
    return (
        books.stock_balance(conn, "tana_store", lot_id="lot-1"),
        books.party_balance(conn, "p1"),
        books.account_balance(conn, "a1"),
        books.worker_balance(conn, "w1"),
    )


def rows(conn):
    return {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in BOOKS}  # noqa: S608


def post_workers(conn, *lines, employee="w1"):
    with transaction(conn):
        post_id = str(uuid.uuid4())
        post = Posting(conn, post_id=post_id, source_id=post_id, source_no="W-1", on=DAY, user_id="u1")
        for kind, amount in lines:
            post.worker("test", employee, kind, amount)


def test_one_save_writes_all_four_books(conn, account):
    post_id, _ = document(conn)
    assert state(conn) == SAVED
    assert rows(conn) == {"stock_movement": 1, "ledger_line": 1, "cash_line": 1, "worker_line": 2}
    first = conn.execute("SELECT id FROM worker_line WHERE kind='earned'").fetchone()[0]
    assert first == line_id(post_id, "worker_line", 1)


@pytest.mark.parametrize("paid", [1.5, "-1", "0"])
def test_a_refused_worker_line_rolls_back_every_book(conn, account, paid):
    with pytest.raises(ValidationError), transaction(conn):
        post = Posting(conn, post_id="x", source_id="d", source_no="X", on=DAY, user_id="u1")
        post.movement("bora", "tana_store", "500", "lbs", lot_id="lot-1")
        post.ledger("bora", "p1", credit="1000")
        post.cash("wages", "a1", money_out="1")
        post.worker("pay_worker", "w1", "paid", paid)
    assert rows(conn) == dict.fromkeys(BOOKS, 0)


def test_unknown_kind_is_refused(conn):
    with pytest.raises(ValidationError, match="kind"):
        post_workers(conn, ("bonus", "1"))


def test_reversal_nets_each_book_to_zero_and_only_once(conn, account):
    _, doc_id = document(conn)
    cancel(conn, doc_id)
    assert state(conn) == NOTHING and rows(conn)["worker_line"] == 4
    assert not [f for f in reconcile(conn) if f.rule == "INV-R9"]
    with pytest.raises(ValidationError, match="nothing"):
        cancel(conn, doc_id)


@pytest.mark.parametrize("source", EARNING_SOURCES)
def test_fin64_a_reversal_leaves_earned_lines_to_the_adjustment(conn, source):
    with transaction(conn):
        post = Posting(conn, post_id="p", source_id="d", source_no="X-1", on=DAY, user_id="u1")
        post.worker(source, "w1", "earned", "5")
    with transaction(conn):
        Posting(conn, post_id="c", source_id="d", source_no="X-1", on=DAY, user_id="u1").reverse(
            reason="typed wrong", required=False
        )
    assert books.worker_balance(conn, "w1") == 5


def test_replay_adds_nothing(conn, account):
    post_id, doc_id = document(conn)
    document(conn, post_id, doc_id)
    assert state(conn) == SAVED and rows(conn)["worker_line"] == 2


def test_balance_is_f41(conn):
    """FORMULAS F-41: opening -2,000 + earned 10,000 - paid 8,000 = 0; then every other type."""
    post_workers(conn, ("opening", "-2000"), ("earned", "10000"), ("paid", "8000"))
    assert books.worker_balance(conn, "w1") == 0
    post_workers(
        conn, ("earned", "900.05"), ("adjustment", "50"), ("adjustment", "-25"), ("advance", "300"),
        ("loan", "100"), ("deduction", "10"), ("write_off", "7"), ("opening", "1"),
    )  # fmt: skip
    assert books.worker_balance(conn, "w1") == Decimal("900.05") + 50 - 25 - 300 - 100 - 10 + 7 + 1
    assert books.worker_balance(conn, "other") == 0


@pytest.mark.parametrize("sql", ["UPDATE worker_line SET amount='1'", "DELETE FROM worker_line"])
def test_worker_lines_are_append_only(conn, sql):
    post_workers(conn, ("earned", "5"))
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute(sql)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("INSERT OR REPLACE INTO worker_line SELECT * FROM worker_line")


class Server:
    def __init__(self, lines=()):
        self.lines = list(lines)

    def call_rpc(self, rpc, params, *, as_user=None):
        return {"status": "rejected", "reason": "no"}

    def pull(self, rpc, params):
        found = self.lines if rpc == "sf_pull_worker_lines" else []
        return [r for r in found if r["change_id"] > params["since"]]


def test_a_refused_entry_leaves_the_worker_balance(conn, account):
    document(conn)
    SyncEngine(conn, Server(), {}).run_once()
    assert state(conn) == NOTHING and rows(conn)["worker_line"] == 2


def test_sync31_pull_adds_other_pcs_lines_and_never_doubles_own(conn):
    post_workers(conn, ("earned", "100"))
    own = dict(conn.execute("SELECT * FROM worker_line").fetchone())
    own = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in own.items() if k != "client_doc_id"}
    other = own | {"id": "other", "amount": "-40.5", "kind": "advance"}
    stream = next(s for s in STREAMS if s.rpc == "sf_pull_worker_lines")
    pull_stream(conn, Server([own | {"change_id": 1}, other | {"change_id": 2}]), stream)
    assert books.worker_balance(conn, "w1") == Decimal("59.5")
