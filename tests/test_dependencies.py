"""A document waits for the documents it depends on (SYNC-24, SYNC-05)."""

from datetime import UTC, datetime, timedelta

from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.engine import OtherUser, SyncEngine, TransientError
from stockflow.sync.outbox import enqueue


class Server:
    def __init__(self):
        self.refuse: set[str] = set()
        self.drop: set[str] = set()
        self.sent: list[str] = []

    def call_rpc(self, rpc, params, *, as_user=None):
        name = params["payload"]["name"]
        if as_user != "u1":
            raise OtherUser
        if name in self.drop:
            raise TransientError("timeout")
        if name in self.refuse:
            return {"status": "rejected", "reason": "than already sold"}
        self.sent.append(name)
        return {"status": "applied"}


def add(conn, name, *, author="u1", depends_on=()):
    with transaction(conn):
        return enqueue(
            conn,
            rpc="sf_x",
            entity=name,
            entity_id=name,
            payload={"name": name},
            author_id=author,
            depends_on=depends_on,
        )


def run(conn, server, **kwargs):
    return SyncEngine(conn, server, {}).run_once(**kwargs)


def test_a_return_against_a_refused_sale_waits_until_the_sale_is_resolved(conn):
    sale = add(conn, "sale")
    back = add(conn, "return", depends_on=[sale])
    add(conn, "refund", depends_on=[back])  # a chain waits as a whole
    add(conn, "unrelated")
    server = Server()
    server.refuse = {"sale"}

    report = run(conn, server)

    assert server.sent == ["unrelated"] and (report.rejected, report.skipped_blocked) == (1, 2)
    assert run(conn, server).skipped_blocked == 2 and server.sent == ["unrelated"]  # still held on later runs
    conn.execute("UPDATE outbox SET status='done' WHERE client_doc_id=?", (sale,))  # resolved
    assert run(conn, server).sent == 2 and server.sent == ["unrelated", "return", "refund"]


def test_waits_for_a_document_saved_by_someone_who_is_not_signed_in(conn):
    sale = add(conn, "sale", author="u2")
    add(conn, "return", depends_on=[sale])
    server = Server()
    report = run(conn, server)
    assert server.sent == [] and (report.waiting_author, report.skipped_blocked) == (1, 1)


def test_waits_for_a_document_still_being_retried(conn):
    sale = add(conn, "sale")
    add(conn, "return", depends_on=[sale])
    server = Server()
    server.drop = {"sale"}
    run(conn, server)
    server.drop = set()
    assert run(conn, server).skipped_blocked == 1 and server.sent == []  # the sale is not due yet
    assert run(conn, server, now=datetime.now(UTC) + timedelta(minutes=20)).sent == 2
    assert server.sent == ["sale", "return"]
