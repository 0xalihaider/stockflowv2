"""The process dies during a Save, or after the server committed (SYNC-01, SYNC-06). A real process is ended."""

import json
import subprocess
import sys
import textwrap

from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services.party_service import apply_server_result
from stockflow.sync.engine import SyncEngine
from stockflow.sync.outbox import counts

PRELUDE = """
import json, os, sys
from pathlib import Path
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.services import party_service
from stockflow.sync.engine import SyncEngine

conn = connect(Path(sys.argv[1]))
party = party_service.PartyInput("Alpha", "Company", ("Buyer",))
service = party_service.PartyService(conn, Session.builtin("owner", "u1"))
"""

# a server that keeps what it was sent in a file, so it outlives the client process
SERVER = """
class Server:
    def __init__(self, file):
        self.file = Path(file)

    def call_rpc(self, rpc, params, *, as_user=None):
        held = json.loads(self.file.read_text()) if self.file.exists() else {}
        key = params["payload"]["client_doc_id"]
        if key in held:
            return {"status": "duplicate", "original_status": "applied", "version": 1, "party_code": "P-0001"}
        held[key] = params["payload"]["party_name"]
        self.file.write_text(json.dumps(held))
        if "die" in sys.argv:
            os._exit(9)  # committed on the server; the answer never arrives
        return {"status": "applied", "version": 1, "party_code": "P-0001"}
"""


def run(script, *args):
    code = PRELUDE + textwrap.dedent(script)
    return subprocess.run([sys.executable, "-c", code, *map(str, args)], timeout=60, check=False).returncode


def fresh(db_path):
    conn = connect(db_path)
    migrate(conn)
    conn.close()


def stored(db_path):
    conn = connect(db_path)
    try:
        assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"
        return tuple(conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("party", "outbox", "audit_log"))
    finally:
        conn.close()


def test_killed_in_the_middle_of_a_save_leaves_nothing(db_path):
    fresh(db_path)
    die_after_outbox = """
        real = party_service.audit
        party_service.audit = lambda *a, **k: os._exit(9)  # the party and outbox rows are written, not committed
        service.create(party)
    """
    assert run(die_after_outbox, db_path) == 9
    assert stored(db_path) == (0, 0, 0)


def test_killed_right_after_a_save_keeps_all_of_it(db_path):
    fresh(db_path)
    assert run("service.create(party)\nos._exit(9)", db_path) == 9
    assert stored(db_path) == (1, 1, 1)


def test_killed_after_the_server_committed_does_not_duplicate_on_resend(db_path, tmp_path):
    fresh(db_path)
    held = tmp_path / "server.json"
    send = SERVER + "service.create(party)\nSyncEngine(conn, Server(sys.argv[2]), {}).run_once()\n"
    assert run(send, db_path, held, "die") == 9 and len(json.loads(held.read_text())) == 1

    namespace: dict = {}
    exec("import json, os, sys\nfrom pathlib import Path\n" + SERVER, namespace)  # noqa: S102
    conn = connect(db_path)
    try:
        assert counts(conn)["pending"] == 1  # never marked done without the answer
        report = SyncEngine(conn, namespace["Server"](held), {"party": apply_server_result}).run_once()
        assert report.sent == 1 and counts(conn)["pending"] == 0
        assert conn.execute("SELECT sync_state, party_code FROM party").fetchone()[:] == ("synced", "P-0001")
    finally:
        conn.close()
    assert len(json.loads(held.read_text())) == 1
