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
