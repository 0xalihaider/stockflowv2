"""Offline-first behaviour: atomic outbox, retries, duplicates, conflicts, rejections (SYNC-01..10)."""

import json
import random
from datetime import UTC, datetime, timedelta

import pytest

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.session import Session
from stockflow.services.party_service import PartyInput, PartyService, apply_server_result
from stockflow.sync.engine import AuthRequired, SyncEngine, TransientError
from stockflow.sync.outbox import counts

APPLIERS = {"party": apply_server_result}


class FakeServer:
    """Idempotent by client_doc_id, optimistic version per party, like the Supabase RPC."""

    def __init__(self):
        self.applied: dict[str, dict] = {}
        self.parties: dict[str, dict] = {}
        self.down = False
        self.fail_after_apply = False
        self.reject = ""  # reason: refuse the next documents, like a permission or rule check
        self.calls = 0

    def call_rpc(self, rpc, params, *, as_user=None):
        self.calls += 1
        if self.down:
            raise TransientError("ConnectError")
        p = params["payload"]
        if p["client_doc_id"] in self.applied:
            stored = self.applied[p["client_doc_id"]]
            return dict(stored, status="duplicate", original_status=stored["status"])
        result = self.applied[p["client_doc_id"]] = self._handle(p)
        if self.fail_after_apply:
            self.fail_after_apply = False
            raise TransientError("timeout after commit")
        return result

    def _handle(self, p):
        if self.reject:
            return {"status": "rejected", "reason": self.reject}
        current = self.parties.get(p["id"])
        if (current["version"] if current else 0) != p["base_version"]:
            return {"status": "conflict", "reason": "changed on another computer", "version": current["version"]}
        version = (current["version"] if current else 0) + 1
        code = current["party_code"] if current else f"P-{len(self.parties) + 1:04d}"
        self.parties[p["id"]] = {"version": version, "party_code": code, "name": p["party_name"]}
        return {"status": "applied", "version": version, "party_code": code}


def party(name="Example Textiles"):
    return PartyInput(name, "Company", ("Buyer",), "0300", "Faisalabad")


def engine(conn, server):
    return SyncEngine(conn, server, APPLIERS, rng=random.Random(1))


def later(minutes=20):
    return datetime.now(UTC) + timedelta(minutes=minutes)


def test_offline_create_writes_row_outbox_and_audit_together(conn):
    pid = PartyService(conn, Session.builtin("owner", "u1")).create(party())
    assert conn.execute("SELECT sync_state FROM party WHERE id=?", (pid,)).fetchone()[0] == "pending"
    assert counts(conn)["pending"] == 1
    assert conn.execute("SELECT count(*) FROM audit_log").fetchone()[0] == 1


def test_failed_insert_leaves_nothing_behind(conn):
    svc = PartyService(conn, Session.builtin("owner", "u1"))
    conn.execute("CREATE TRIGGER boom BEFORE INSERT ON audit_log BEGIN SELECT RAISE(ABORT, 'disk'); END")
    with pytest.raises(Exception, match="disk"):
        svc.create(party())
    assert conn.execute("SELECT count(*) FROM party").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


def test_viewer_and_manager_permissions(conn):
    with pytest.raises(PermissionDenied):
        PartyService(conn, Session.builtin("viewer", "u1")).create(party())
    pid = PartyService(conn, Session.builtin("manager", "u1")).create(party())
    with pytest.raises(PermissionDenied):
        PartyService(conn, Session.builtin("manager", "u1")).update(pid, party("New name"))


def test_sync_success_gets_server_code_and_version(conn):
    server = FakeServer()
    pid = PartyService(conn, Session.builtin("owner", "u1")).create(party())
    report = engine(conn, server).run_once()
    assert report.sent == 1
    row = conn.execute("SELECT party_code, version, sync_state FROM party WHERE id=?", (pid,)).fetchone()
    assert tuple(row) == ("P-0001", 1, "synced")
    assert counts(conn) == {"pending": 0, "retry": 0, "rejected": 0, "conflict": 0}


def test_network_down_keeps_outbox_and_backs_off(conn):
    server = FakeServer()
    server.down = True
    PartyService(conn, Session.builtin("owner", "u1")).create(party("A"))
    PartyService(conn, Session.builtin("owner", "u1")).create(party("B"))
    report = engine(conn, server).run_once()
    assert report.stopped_reason == "offline" and server.calls == 1  # does not hammer a dead network
    row = conn.execute("SELECT status, attempts, next_attempt_at FROM outbox ORDER BY seq").fetchone()
    assert row["status"] == "retry" and row["attempts"] == 1 and row["next_attempt_at"]
    server.down = False
    assert engine(conn, server).run_once().sent == 1  # only B: A is not due yet ...
    assert engine(conn, server).run_once(now=later()).sent == 1  # ... A goes after its backoff
    assert len(server.parties) == 2


def test_duplicate_after_lost_response_is_not_applied_twice(conn):
    server = FakeServer()
    server.fail_after_apply = True
    PartyService(conn, Session.builtin("owner", "u1")).create(party())
    engine(conn, server).run_once()
    assert len(server.applied) == 1 and counts(conn)["retry"] == 1
    report = engine(conn, server).run_once(now=later())
    assert report.sent == 1 and len(server.parties) == 1 and len(server.applied) == 1


def _resend_after_lost_reply(conn, server):
    """The server answers, the reply is lost, the same client_doc_id is sent again."""
    server.fail_after_apply = True
    engine(conn, server).run_once()
    assert counts(conn)["retry"] == 1
    return engine(conn, server).run_once(now=later())


def test_lost_reply_of_a_rejection_is_not_marked_synced(conn):
    server = FakeServer()
    server.reject = "PERM: role may not add parties"
    PartyService(conn, Session.builtin("owner", "u1")).create(party())
    report = _resend_after_lost_reply(conn, server)
    assert (report.sent, report.rejected) == (0, 1) and counts(conn)["rejected"] == 1
    assert conn.execute("SELECT sync_state FROM party").fetchone()[0] == "rejected"
    assert conn.execute("SELECT last_error FROM outbox").fetchone()[0] == "PERM: role may not add parties"


def test_lost_reply_of_a_conflict_is_not_marked_synced(conn):
    server = FakeServer()
    pid = PartyService(conn, Session.builtin("owner", "u1")).create(party())
    server.parties[pid] = {"version": 5, "party_code": "P-0009", "name": "Other PC"}
    report = _resend_after_lost_reply(conn, server)
    assert (report.sent, report.conflict) == (0, 1) and counts(conn)["conflict"] == 1
    assert conn.execute("SELECT sync_state FROM party").fetchone()[0] == "conflict"


def test_duplicate_without_original_status_is_kept(conn):
    class Unclear:
        def call_rpc(self, rpc, params, *, as_user=None):
            return {"status": "duplicate"}

    PartyService(conn, Session.builtin("owner", "u1")).create(party())
    assert engine(conn, Unclear()).run_once().rejected == 1 and counts(conn)["rejected"] == 1


def test_two_offline_edits_rebase_and_apply_in_order(conn):
    server = FakeServer()
    svc = PartyService(conn, Session.builtin("owner", "u1"))
    pid = svc.create(party("A"))
    svc.update(pid, party("A2"))
    svc.update(pid, party("A3"))
    assert engine(conn, server).run_once().sent == 3
    assert server.parties[pid] == {"version": 3, "party_code": "P-0001", "name": "A3"}
    assert conn.execute("SELECT sync_state, version FROM party").fetchone()[:] == ("synced", 3)


def test_conflict_parks_record_and_blocks_its_later_edits(conn):
    server = FakeServer()
    svc = PartyService(conn, Session.builtin("owner", "u1"))
    pid = svc.create(party("A"))
    engine(conn, server).run_once()
    server.parties[pid]["version"] = 5  # someone else edited it on another PC
    svc.update(pid, party("Mine"))
    svc.update(pid, party("Mine again"))
    other = svc.create(party("Other"))
    report = engine(conn, server).run_once()
    assert report.conflict == 1 and report.skipped_blocked == 1 and report.sent == 1
    assert conn.execute("SELECT sync_state FROM party WHERE id=?", (pid,)).fetchone()[0] == "conflict"
    assert conn.execute("SELECT sync_state FROM party WHERE id=?", (other,)).fetchone()[0] == "synced"
    assert counts(conn)["conflict"] == 1 and counts(conn)["pending"] == 1  # nothing discarded (SYNC-08)


def test_rejection_is_kept_with_reason(conn):
    class Rejecting(FakeServer):
        def call_rpc(self, rpc, params, *, as_user=None):
            return {"status": "rejected", "reason": "PERM-02: role may not add parties"}

    PartyService(conn, Session.builtin("owner", "u1")).create(party())
    report = engine(conn, Rejecting()).run_once()
    assert report.rejected == 1
    row = conn.execute("SELECT status, last_error, server_result FROM outbox").fetchone()
    assert row["status"] == "rejected" and "PERM-02" in row["last_error"]
    assert json.loads(row["server_result"])["status"] == "rejected"


def test_auth_required_stops_without_touching_outbox(conn):
    class NoAuth(FakeServer):
        def call_rpc(self, rpc, params, *, as_user=None):
            raise AuthRequired("PGRST301")

    PartyService(conn, Session.builtin("owner", "u1")).create(party())
    assert engine(conn, NoAuth()).run_once().stopped_reason == "auth"
    assert counts(conn)["pending"] == 1
