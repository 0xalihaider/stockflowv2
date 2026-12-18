"""A made-up document that writes all three books, the way real documents will."""

import uuid
from datetime import date

from stockflow.infrastructure.db.connection import transaction
from stockflow.services.posting import Posting, already_saved
from stockflow.sync.outbox import enqueue

DAY = date(2026, 12, 18)


def purchase(conn, post_id=None, *, doc_id=None, paid="200000", on=DAY, depends_on=()):
    """500 lbs of tana for 300,000, part paid in cash. Returns (post_id, doc_id)."""
    post_id = post_id or str(uuid.uuid4())
    doc_id = doc_id or str(uuid.uuid4())
    with transaction(conn):
        if already_saved(conn, post_id):
            return post_id, doc_id
        post = Posting(conn, post_id=post_id, source_id=doc_id, source_no="BE-0001", on=on, user_id="u1")
        post.movement("bora", "tana_store", "500", "lbs", lot_id="lot-1")
        post.ledger("bora", "p1", credit="300000")
        bill = post.bill("bora", "payable", "p1", bill_no="BE-0001", due_date=on, total="300000")
        post.ledger("payment", "p1", debit=paid)
        post.cash("payment", "a1", money_out=paid)
        post.allocate("payment", bill, paid)
        enqueue(
            conn,
            rpc="sf_test_purchase",
            entity="purchase",
            entity_id=doc_id,
            payload={"id": doc_id, "post_id": post_id},
            author_id="u1",
            client_doc_id=post_id,
            depends_on=depends_on,
        )
    return post_id, doc_id


def cancel(conn, doc_id, on=DAY):
    post_id = str(uuid.uuid4())
    with transaction(conn):
        post = Posting(conn, post_id=post_id, source_id=doc_id, source_no="BE-0001", on=on, user_id="u1")
        post.reverse(reason="typed wrong")
        enqueue(
            conn,
            rpc="sf_test_cancel",
            entity="purchase",
            entity_id=doc_id,
            payload={"id": doc_id, "post_id": post_id},
            author_id="u1",
            client_doc_id=post_id,
        )
    return post_id
