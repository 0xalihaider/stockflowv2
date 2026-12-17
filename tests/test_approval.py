"""Entries of an inactive or unknown author: the Owner approves or cancels them (SYNC-22, ADR-0002)."""

import json

import pytest
from test_conflicts import party, statuses
from test_conflicts_screen import cells

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import permission_service
from stockflow.services.conflict_service import ConflictService
from stockflow.services.party_service import PartyService, apply_server_result
from stockflow.sync.engine import OtherUser, SyncEngine
from stockflow.ui.pages.conflicts import ConflictsDialog

OWNER = Session.builtin("owner", "u1")
MANAGER = Session.builtin("manager", "u2")


class Server:
    def __init__(self):
        self.calls: list[tuple[str, dict]] = []

    def call_rpc(self, rpc, params, *, as_user=None):
        if as_user != "u1":
            raise OtherUser
        self.calls.append((rpc, params))
        return {"status": "applied", "version": 1, "party_code": "P-0001"}


def upload(conn):
    server = Server()
    SyncEngine(conn, server, {"party": apply_server_result}).run_once()
    return server.calls


@pytest.fixture
def queued_by_a_leaver(conn):
    permission_service.save_session(conn, Session("u2", "Imran", "manager", MANAGER.permissions))
    PartyService(conn, MANAGER).create(party("Queued"))
    conn.execute("UPDATE session_profile SET inactive=1 WHERE user_id='u2'")


def test_an_active_users_entry_just_waits_for_them(conn):
    PartyService(conn, MANAGER).create(party("Queued"))
    assert ConflictService(conn, OWNER).list_open() == []


def test_approve_sends_it_as_the_owner_naming_both(conn, queued_by_a_leaver):
    service = ConflictService(conn, OWNER)
    [item] = service.list_open()
    assert item.needs_approval and item.author_name == "Imran"
    assert upload(conn) == []  # held until approved
    with pytest.raises(PermissionDenied):
        ConflictService(conn, MANAGER).approve(item.seq, "x")
    with pytest.raises(ValidationError):
        service.approve(item.seq, " ")

    service.approve(item.seq, "checked")

    assert service.list_open() == []
    [(rpc, params)] = upload(conn)
    assert rpc == "sf_approve_entry" and params["payload"]["client_doc_id"] == item.client_doc_id
    assert (params["p_rpc"], params["p_author"], params["p_reason"]) == ("sf_upsert_party", "u2", "checked")
    assert statuses(conn) == ["done"]


def test_cancel_keeps_the_record_and_tells_the_server(conn, queued_by_a_leaver):
    service = ConflictService(conn, OWNER)
    service.cancel(service.list_open()[0].seq, "not wanted")

    assert statuses(conn) == ["cancelled", "pending"] and service.list_open() == []
    assert conn.execute("SELECT count(*) FROM party").fetchone()[0] == 1
    [(rpc, params)] = upload(conn)
    payload = params["payload"]
    assert rpc == "sf_record_resolution" and (payload["author_id"], payload["reason"]) == ("u2", "not wanted")
    assert payload["cancelled_doc_id"] == conn.execute("SELECT client_doc_id FROM outbox ORDER BY seq").fetchone()[0]


def test_an_entry_with_no_recorded_author_can_be_approved(conn):
    PartyService(conn, Session.builtin("owner")).create(party("Old"))
    service = ConflictService(conn, OWNER)
    service.approve(service.list_open()[0].seq, "mine")
    assert upload(conn)[0][1]["p_author"] is None


def test_resending_another_persons_refused_entry_names_both(conn):
    PartyService(conn, MANAGER).create(party("Refused"))
    conn.execute("UPDATE outbox SET status='rejected', attempts=1, last_error='PERM'")
    service = ConflictService(conn, OWNER)
    service.resend(service.list_open()[0].seq, "I agree")
    [(rpc, params)] = upload(conn)
    assert rpc == "sf_approve_entry" and params["p_author"] == "u2"
    detail = [json.loads(r[0]) for r in conn.execute("SELECT detail FROM audit_log WHERE action='resend'")]
    assert detail[0]["author_id"] == "u2"


def test_approve_from_the_screen(qtbot, conn, queued_by_a_leaver):
    dialog = ConflictsDialog(conn, OWNER)
    qtbot.addWidget(dialog)
    [row] = cells(dialog.table)
    assert row[1] == "Needs approval" and row[3] == "Imran" and "no longer active" in row[2]
    assert dialog.approve_btn.isEnabled() and not dialog.resend_btn.isEnabled()
    dialog.reason.setText("checked")
    dialog.approve_btn.click()
    assert cells(dialog.table) == [] and upload(conn)[0][0] == "sf_approve_entry"


def test_approving_an_entry_takes_its_photos_along(conn, queued_by_a_leaver):
    record = conn.execute("SELECT id FROM party").fetchone()[0]
    conn.execute(
        "INSERT INTO attachment (id, owner_entity, owner_id, sha256, local_path, byte_size, author_id, created_at) "
        "VALUES ('f', 'party', ?, 'x', 'x.webp', 1, 'u2', 't')",
        (record,),
    )
    service = ConflictService(conn, OWNER)
    service.approve(service.list_open()[0].seq, "checked")
    assert conn.execute("SELECT author_id FROM attachment").fetchone()[0] == "u1"
