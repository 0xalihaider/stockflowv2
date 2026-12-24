"""The sync worker on its own thread, wired the way app.py wires it (P0-09)."""

import pytest
from PySide6.QtCore import QMetaObject, Qt, QThread

from stockflow.domain.session import Session
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.sync.engine import AuthRequired, TransientError
from stockflow.sync.worker import SyncWorker


def _raise(error):
    def fail():
        raise error

    return fail


class Gateway:
    def __init__(self):
        self.threads = []

    def pull(self, rpc, params):
        return []

    def call_rpc(self, rpc, params, *, as_user=None):
        self.threads.append(QThread.currentThread())
        return {"status": "applied", "version": 1, "party_code": "P-0001"}


def test_worker_syncs_on_its_own_thread_and_stops_cleanly(qtbot, conn, db_path):
    PartyService(conn, Session.builtin("owner", "u1")).create(PartyInput("Example Textiles", "Company", ("Buyer",)))
    gateway = Gateway()
    thread = QThread()
    worker = SyncWorker(db_path, gateway, interval_s=3600)
    worker.moveToThread(thread)
    thread.started.connect(worker.start)

    try:
        with qtbot.waitSignal(worker.status, timeout=5000) as emitted:
            thread.start()
        status = emitted.args[0]
        assert (status["online"], status["pending"], status["message"]) == (True, 0, "Synced")
        assert gateway.threads == [thread]  # not the UI thread
        assert conn.execute("SELECT sync_state, party_code FROM party").fetchone()[:] == ("synced", "P-0001")
    finally:
        QMetaObject.invokeMethod(worker, "stop", Qt.ConnectionType.BlockingQueuedConnection)
        thread.quit()
        assert thread.wait(5000)
    assert worker._conn is None


@pytest.mark.parametrize(
    ("check", "expected"),
    [
        (lambda: True, (True, False, "Synced")),
        (lambda: False, (True, True, "This user is no longer active")),
        (_raise(TransientError("down")), (False, False, "Server not reachable, will retry")),
        (_raise(AuthRequired("expired")), (True, False, "Sign in to sync")),
    ],
)
def test_each_sync_checks_the_signed_in_user(qtbot, conn, db_path, check, expected):
    worker = SyncWorker(db_path, Gateway(), interval_s=3600, check_user=check)
    with qtbot.waitSignal(worker.status) as emitted:
        worker.start()  # same thread: only the logic is under test here
    status = emitted.args[0]
    worker.stop()
    assert (status["online"], status.get("deactivated", False), status["message"]) == expected


def test_a_finished_download_records_last_synced(qtbot, conn, db_path):
    """PF-13: the Detail View shows how old the local copy is (PRD Part 4 §4.1)."""
    worker = SyncWorker(db_path, Gateway(), interval_s=3600)
    with qtbot.waitSignal(worker.status):
        worker.start()
    worker.stop()
    assert conn.execute("SELECT value FROM app_setting WHERE key='last_synced_at'").fetchone()


def test_cc68_each_sync_asks_what_to_take_off_this_pc_before_downloading(qtbot, conn, db_path):
    """PF-06: a field hidden after it reached this PC is removed at the next sync (PRD Part 4 §4.2)."""

    class Hiding(Gateway):
        asked: list[str] = []

        def pull(self, rpc, params):
            self.asked.append(rpc)
            return [{"key": "party.phone"}] if rpc == "sf_hidden_fields" else []

    PartyService(conn, Session.builtin("owner", "u1")).create(PartyInput("X", "Company", ("Buyer",), phone="0300"))
    conn.execute("UPDATE outbox SET status='done'")
    conn.execute("UPDATE party SET sync_state='synced'")
    gateway = Hiding()
    worker = SyncWorker(db_path, gateway, interval_s=3600)
    with qtbot.waitSignal(worker.status):
        worker.start()
    worker.stop()
    assert gateway.asked[0] == "sf_hidden_fields"
    assert conn.execute("SELECT phone FROM party WHERE party_name='X'").fetchone()[0] is None


class Network(Gateway):
    """A gateway whose connection can be cut."""

    up = True

    def reachable(self):
        return self.up

    def call_rpc(self, rpc, params, *, as_user=None):
        if not self.up:
            raise TransientError("ConnectError")
        return super().call_rpc(rpc, params, as_user=as_user)


def _run(worker):
    seen = []
    worker.status.connect(seen.append)
    worker.run_now() if worker._conn else worker.start()
    worker.status.disconnect()
    return seen[-1]


def test_entries_go_up_at_once_when_the_network_returns(conn, db_path):
    PartyService(conn, Session.builtin("owner", "u1")).create(PartyInput("X", "Company", ("Buyer",)))
    gateway = Network()
    worker = SyncWorker(db_path, gateway, interval_s=3600)
    gateway.up = False
    assert _run(worker)["pending"] == 1
    conn.execute("UPDATE outbox SET next_attempt_at='2999-01-01T00:00:00+00:00'")  # a long backoff
    gateway.up = True
    status = _run(worker)
    worker.stop()
    assert (status["pending"], status["message"]) == (0, "Synced")


def test_waiting_entries_are_never_called_synced(conn, db_path):
    PartyService(conn, Session.builtin("owner", "u1")).create(PartyInput("X", "Company", ("Buyer",)))
    conn.execute("UPDATE outbox SET status='retry', next_attempt_at='2999-01-01T00:00:00+00:00'")
    worker = SyncWorker(db_path, Network(), interval_s=3600)
    worker._reachable = True  # the server was there all along: the backoff stands
    status = _run(worker)
    worker.stop()
    assert status["message"] == "1 waiting to upload"


def test_no_session_and_no_network_reads_as_offline(conn, db_path):
    gateway = Network()
    gateway.up = False
    worker = SyncWorker(db_path, gateway, interval_s=3600, check_user=_raise(AuthRequired("no token")))
    status = _run(worker)
    worker.stop()
    assert (status["online"], status["message"]) == (False, "Server not reachable, will retry")


def test_the_owner_sets_this_pcs_number_code_in_settings(qtbot, conn):
    from stockflow.services.number_series import device_code
    from stockflow.ui.pages.settings import ThisPcTab

    tab = ThisPcTab(conn, Session.builtin("owner", "u1"))
    qtbot.addWidget(tab)
    tab.code.setText("a")
    tab.keep_btn.click()
    assert device_code(conn) == "A"
