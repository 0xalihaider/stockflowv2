"""Each entry is uploaded only under the session of the person who saved it (SYNC-22, PERM-E5)."""

import pytest
from test_gateway import FakeClient, gateway

from stockflow.domain.session import Session
from stockflow.services.party_service import PartyInput, PartyService, apply_server_result
from stockflow.sync.engine import OtherUser, SyncEngine
from stockflow.sync.outbox import counts
from stockflow.sync.worker import SyncWorker


class Server:
    """Like the real gateway: it sends only as the person who is signed in."""

    def __init__(self, user_id):
        self.user_id = user_id
        self.sent: list[tuple[str, str]] = []  # (signed-in user, party name)

    def pull(self, rpc, params):
        return []

    def call_rpc(self, rpc, params, *, as_user=None):
        if as_user != self.user_id:
            raise OtherUser
        self.sent.append((self.user_id, params["payload"]["party_name"]))
        return {"status": "applied", "version": len(self.sent), "party_code": f"P-{len(self.sent):04d}"}


def save(conn, role, user_id, name):
    return PartyService(conn, Session.builtin(role, user_id)).create(PartyInput(name, "Company", ("Buyer",)))


def run(conn, server, **kwargs):
    return SyncEngine(conn, server, {"party": apply_server_result}).run_once(**kwargs)


def test_a_managers_entry_waits_and_is_never_sent_as_the_owner(conn):
    save(conn, "manager", "manager-1", "Saved by manager")
    save(conn, "owner", "owner-1", "Saved by owner")
    server = Server("owner-1")

    report = run(conn, server)

    assert server.sent == [("owner-1", "Saved by owner")]
    assert (report.sent, report.waiting_author) == (1, 1) and counts(conn)["pending"] == 1
    assert conn.execute("SELECT attempts, last_error FROM outbox ORDER BY seq").fetchone()[:] == (0, None)
    server.user_id = "manager-1"
    assert run(conn, server).sent == 1 and server.sent[-1] == ("manager-1", "Saved by manager")


def test_later_edits_of_a_waiting_record_wait_too(conn):
    pid = save(conn, "manager", "manager-1", "First")
    PartyService(conn, Session.builtin("owner", "owner-1")).update(pid, PartyInput("Renamed", "Company", ("Buyer",)))
    server = Server("owner-1")

    report = run(conn, server)

    assert server.sent == [] and (report.waiting_author, report.skipped_blocked) == (1, 1)


def test_an_entry_with_no_recorded_author_is_not_sent(conn):
    save(conn, "owner", None, "Nobody")
    server = Server(None)
    assert run(conn, server).waiting_author == 1 and server.sent == []


def test_waiting_entries_do_not_use_up_the_batch(conn):
    for n in range(3):
        save(conn, "manager", "manager-1", f"M{n}")
    save(conn, "owner", "owner-1", "Mine")
    server = Server("owner-1")
    assert run(conn, server, limit=2).sent == 1


def test_status_says_entries_are_waiting_for_their_author(qtbot, conn, db_path):
    save(conn, "manager", "manager-1", "Saved by manager")
    worker = SyncWorker(db_path, Server("owner-1"), interval_s=3600)
    with qtbot.waitSignal(worker.status) as emitted:
        worker.start()
    worker.stop()
    status = emitted.args[0]
    assert status["pending"] == 1 and status["message"] == "1 waiting for the person who saved it to sign in"


def test_gateway_sends_only_as_the_signed_in_user():
    client = FakeClient(data={"status": "applied"})
    g = gateway(client)  # signed in as u-1
    assert g.call_rpc("f", {}, as_user="u-1") == {"status": "applied"}
    client.error = AssertionError("nothing may be sent")
    with pytest.raises(OtherUser):
        g.call_rpc("f", {}, as_user="u-2")
