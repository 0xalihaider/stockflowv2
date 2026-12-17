"""The outbox records who saved each document and what it depends on (SYNC-22, SYNC-24, SYNC-05)."""

import json
import uuid

import pytest

from stockflow.domain.session import Session
from stockflow.infrastructure.db import migrations
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.sync.outbox import enqueue


def party(name="Example Textiles"):
    return PartyInput(name, "Company", ("Buyer",))


def queued(conn):
    rows = conn.execute("SELECT client_doc_id, author_id, depends_on FROM outbox ORDER BY seq").fetchall()
    return [(r["client_doc_id"], r["author_id"], json.loads(r["depends_on"])) for r in rows]


def add(conn, entity_id, **extra):
    with transaction(conn):
        return enqueue(conn, rpc="sf_x", entity="x", entity_id=entity_id, payload={}, author_id="u1", **extra)


def test_service_records_author_and_chains_edits_of_one_record(conn):
    owner = PartyService(conn, Session.builtin("owner", "u1"))
    first = owner.create(party())
    owner.create(party("Other"))
    PartyService(conn, Session.builtin("owner", "u2")).update(first, party("Renamed"))

    (a, author_a, deps_a), (_, author_b, deps_b), (_, author_c, deps_c) = queued(conn)
    assert (author_a, author_b, author_c) == ("u1", "u1", "u2")
    assert (deps_a, deps_b, deps_c) == ([], [], [a])


def test_explicit_dependencies_are_kept_with_the_same_record_one(conn):
    sale = add(conn, "sale")
    original = add(conn, "return")
    add(conn, "return", depends_on=[sale, original])  # a repeat of the automatic one is stored once
    assert queued(conn)[-1][2] == [original, sale]


def test_uploaded_rows_are_not_depended_on(conn):
    add(conn, "a")
    conn.execute("UPDATE outbox SET status='done'")
    add(conn, "a")
    assert queued(conn)[-1][2] == []


def test_unknown_dependency_is_refused(conn):
    with pytest.raises(ValueError, match="unknown"):
        add(conn, "a", depends_on=[str(uuid.uuid4())])
    assert queued(conn) == []


def test_upgrade_keeps_queued_rows_and_fills_them_from_the_audit_log(tmp_path, monkeypatch):
    released = migrations.available()
    conn = connect(tmp_path / "old.sqlite3")
    with monkeypatch.context() as m:
        m.setattr(migrations, "available", lambda: released[:2])
        migrations.migrate(conn)
    # rows as version 2 wrote them: one outbox row and one audit row per save
    for doc, entity_id, user, status in [
        ("d1", "p1", "u1", "done"),
        ("d2", "p1", "u2", "rejected"),
        ("d3", "p2", None, "pending"),  # saved through the developer shortcut
        ("d4", "p1", "u3", "pending"),
    ]:
        conn.execute(
            "INSERT INTO outbox (client_doc_id, rpc, entity, entity_id, payload, status, created_at) "
            "VALUES (?,'sf_upsert_party','party',?,'{}',?,'t')",
            (doc, entity_id, status),
        )
        conn.execute(
            "INSERT INTO audit_log (at_local, user_id, action, entity, entity_id, detail) "
            "VALUES ('t',?,'update','party',?,'{}')",
            (user, entity_id),
        )
    conn.execute(  # a row with no matching audit entry: the author stays unknown
        "INSERT INTO outbox (client_doc_id, rpc, entity, entity_id, payload, created_at) "
        "VALUES ('d5','sf_x','other','o1','{}','t')"
    )

    migrations.migrate(conn, tmp_path / "bk")
    try:
        assert queued(conn) == [
            ("d1", "u1", []),
            ("d2", "u2", []),
            ("d3", None, []),
            ("d4", "u3", ["d2"]),
            ("d5", None, []),
        ]
        assert len(list((tmp_path / "bk").glob("*.sqlite3"))) == 1
    finally:
        conn.close()
