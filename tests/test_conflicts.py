"""Refused and clashing entries: the Owner resends or cancels; nothing is deleted (SYNC-08, SYNC-09, BR-10)."""

import json

import pytest
from test_convergence import Server, rows, sync

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services.conflict_service import ConflictService
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.sync.outbox import counts, enqueue

OWNER = Session.builtin("owner", "u1")


class Refusing(Server):
    refuse: set[str] = set()

    def call_rpc(self, rpc, params, *, as_user=None):
        if params["payload"]["party_name"] in self.refuse:
            return {"status": "rejected", "reason": "name not allowed"}
        return super().call_rpc(rpc, params, as_user=as_user)


def party(name, city=""):
    return PartyInput(name, "Company", ("Buyer",), "", city)


def refused(qtbot, conn, db_path, name="Bad"):
    server = Refusing()
    server.refuse = {name}
    pid = PartyService(conn, OWNER).create(party(name))
    sync(qtbot, db_path, server)
    return server, pid


def statuses(conn):
    return [r[0] for r in conn.execute("SELECT status FROM outbox ORDER BY seq")]


def test_lists_what_needs_attention_with_reason_and_author(qtbot, conn, db_path):
    refused(qtbot, conn, db_path)
    PartyService(conn, OWNER).create(party("Still waiting"))
    [item] = ConflictService(conn, OWNER).list_open()
    assert (item.status, item.reason, item.author_id) == ("rejected", "name not allowed", "u1")
    assert item.payload["party_name"] == "Bad" and item.created_at


def test_only_the_owner_resolves_and_a_reason_is_required(qtbot, conn, db_path):
    refused(qtbot, conn, db_path)
    [item] = ConflictService(conn, OWNER).list_open()
    manager = ConflictService(conn, Session.builtin("manager", "u2"))
    for action in (manager.cancel, manager.resend):
        with pytest.raises(PermissionDenied):
            action(item.seq, "because")
    with pytest.raises(ValidationError):
        ConflictService(conn, OWNER).cancel(item.seq, "  ")
    assert statuses(conn) == ["rejected"]


def test_edit_and_resend_uses_a_new_id_and_keeps_the_old_row(qtbot, conn, db_path):
    server, pid = refused(qtbot, conn, db_path)
    PartyService(conn, OWNER).update(pid, party("Good"))  # the edit waits behind the refused create
    service = ConflictService(conn, OWNER)
    [item] = service.list_open()

    new_id = service.resend(item.seq, "renamed")

    assert new_id != item.client_doc_id and statuses(conn) == ["cancelled", "cancelled", "pending"]
    old = conn.execute("SELECT replaced_by, resolved_by, resolution_reason FROM outbox").fetchone()
    assert tuple(old) == (new_id, "u1", "renamed") and service.list_open() == []
    sync(qtbot, db_path, server)
    assert server.parties[pid]["party_name"] == "Good" and counts(conn)["pending"] == 0
    assert conn.execute("SELECT sync_state FROM party").fetchone()[0] == "synced"
    actions = [r[0] for r in conn.execute("SELECT action FROM audit_log")]
    assert "resend" in actions


def test_resending_over_a_conflict_starts_from_the_servers_version(qtbot, conn, db_path):
    server = Server()
    pid = PartyService(conn, OWNER).create(party("A"))
    sync(qtbot, db_path, server)
    server.parties[pid]["version"] = 5
    server.parties[pid]["party_name"] = "Theirs"
    PartyService(conn, OWNER).update(pid, party("Mine"))
    real = server.call_rpc

    def with_version(rpc, params, *, as_user=None):
        answer = real(rpc, params, as_user=as_user)
        return {**answer, "version": 5} if answer["status"] == "conflict" else answer

    server.call_rpc = with_version
    sync(qtbot, db_path, server)
    service = ConflictService(conn, OWNER)
    service.resend(service.list_open()[0].seq, "keep mine")
    sync(qtbot, db_path, server)
    assert (server.parties[pid]["party_name"], server.parties[pid]["version"]) == ("Mine", 6)


def test_cancelling_a_refused_new_record_keeps_it_but_takes_it_off_the_list(qtbot, conn, db_path):
    server, pid = refused(qtbot, conn, db_path)
    PartyService(conn, OWNER).update(pid, party("Bad still"))  # cannot exist without the create
    service = ConflictService(conn, OWNER)
    service.cancel(service.list_open()[0].seq, "duplicate entry")

    assert statuses(conn) == ["cancelled", "cancelled"] and counts(conn)["rejected"] == 0
    assert conn.execute("SELECT active, sync_state FROM party").fetchone()[:] == (0, "rejected")
    assert PartyService(conn, OWNER).list_page() == []
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 2  # nothing is deleted
    assert sync(qtbot, db_path, server)["message"] == "Synced" and server.parties == {}


def test_cancelling_a_refused_edit_brings_back_the_servers_values_and_unblocks(qtbot, conn, db_path):
    server = Refusing()
    server.refuse = {"Bad"}
    pid = PartyService(conn, OWNER).create(party("Original"))
    sync(qtbot, db_path, server)
    PartyService(conn, OWNER).update(pid, party("Bad"))
    sync(qtbot, db_path, server)
    service = ConflictService(conn, OWNER)

    service.cancel(service.list_open()[0].seq, "not wanted")
    sync(qtbot, db_path, server)
    assert rows(conn)[0][2] == "Original" and rows(conn)[0][-1] == "synced"

    PartyService(conn, OWNER).update(pid, party("Bad"))
    PartyService(conn, OWNER).update(pid, party("Later", "Multan"))  # blocked behind the refused edit
    sync(qtbot, db_path, server)
    service.cancel(service.list_open()[0].seq, "not wanted")
    sync(qtbot, db_path, server)
    assert server.parties[pid]["party_name"] == "Later" and counts(conn)["pending"] == 0


def _document(conn, name, depends_on=()):
    with transaction(conn):
        return enqueue(conn, rpc="f", entity=name, entity_id=name, payload={}, author_id="u1", depends_on=depends_on)


def _refuse(conn, doc_id):
    conn.execute("UPDATE outbox SET status='rejected', attempts=1 WHERE client_doc_id=?", (doc_id,))


def test_dependants_follow_a_resend(conn):
    sale = _document(conn, "sale")
    _document(conn, "return", [sale])
    _refuse(conn, sale)
    service = ConflictService(conn, OWNER)
    new_id = service.resend(service.list_open()[0].seq, "fixed")
    assert json.loads(conn.execute("SELECT depends_on FROM outbox WHERE entity='return'").fetchone()[0]) == [new_id]


def test_dependants_of_a_cancelled_document_are_listed_until_cancelled(conn):
    sale = _document(conn, "sale")
    back = _document(conn, "return", [sale])
    _document(conn, "refund", [back])
    _refuse(conn, sale)
    service = ConflictService(conn, OWNER)
    service.cancel(service.list_open()[0].seq, "sold twice")

    [item] = service.list_open()
    assert (item.entity, item.waiting_on) == ("return", sale)
    with pytest.raises(ValidationError):
        service.resend(item.seq, "no")
    service.cancel(item.seq, "its sale was cancelled")
    assert [i.entity for i in service.list_open()] == ["refund"]


def test_an_entry_that_is_only_waiting_to_upload_cannot_be_resolved(conn):
    _document(conn, "sale")
    seq = conn.execute("SELECT seq FROM outbox").fetchone()[0]
    with pytest.raises(ValidationError):
        ConflictService(conn, OWNER).cancel(seq, "no")


def test_sync08_entries_waiting_on_a_refused_one_are_listed_under_it(conn):
    sale = _document(conn, "sale")
    back = _document(conn, "return", [sale])
    _document(conn, "refund", [back])  # a chain
    _document(conn, "unrelated")
    _refuse(conn, sale)
    service = ConflictService(conn, OWNER)

    assert [i.entity for i in service.list_open()] == ["sale"]  # the count stays what the Owner can act on
    assert [(child.entity, root.entity) for child, root in service.held()] == [("return", "sale"), ("refund", "sale")]
    with pytest.raises(ValidationError):
        service.cancel(service.held()[0][0].seq, "resolve the sale first")

    service.resend(service.list_open()[0].seq, "fixed")
    assert service.held() == []  # released: they now wait only for the new upload
