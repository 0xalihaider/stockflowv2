"""Two PCs edit the same record (SYNC-09, SYNC-24): first to arrive wins, the other goes to Sync Conflicts.

The server is the fake of test_convergence, which checks versions as sf_upsert_party does; the real function's
refusal of a stale version is covered by supabase/tests/rpc_test.sql.
"""

import pytest
from test_convergence import Server, rows, sync

from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services.conflict_service import ConflictService
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.sync.outbox import counts

OWNER = Session.builtin("owner", "u1")


def party(name):
    return PartyInput(name, "Company", ("Buyer",))


@pytest.fixture
def two_pcs(qtbot, conn, db_path, tmp_path):
    """Both PCs hold the same party, as last synced."""
    path = tmp_path / "pc2.sqlite3"
    other = connect(path)
    migrate(other)
    server = Server()
    pid = PartyService(conn, OWNER).create(party("Start"))
    sync(qtbot, db_path, server)
    sync(qtbot, path, server)
    yield server, pid, (conn, db_path), (other, path)
    other.close()


@pytest.mark.parametrize("second_pc_was_offline", [True, False])
def test_first_to_arrive_wins_and_nothing_is_lost(qtbot, two_pcs, second_pc_was_offline):
    server, pid, (a, a_path), (b, b_path) = two_pcs
    PartyService(a, OWNER).update(pid, party("From PC A"))
    if second_pc_was_offline:  # both edit before either has sent; A reconnects first
        PartyService(b, OWNER).update(pid, party("From PC B"))
        sync(qtbot, a_path, server)
    else:  # A is online and has sent; B still edits its old copy
        sync(qtbot, a_path, server)
        PartyService(b, OWNER).update(pid, party("From PC B"))

    status = sync(qtbot, b_path, server)

    assert status["conflict"] == 1 and server.parties[pid]["party_name"] == "From PC A"
    [item] = ConflictService(b, OWNER).list_open()
    assert item.payload["party_name"] == "From PC B" and item.server_row["party_name"] == "From PC A"
    assert rows(b)[0][2] == "From PC B"  # B's work is still there to see

    ConflictService(b, OWNER).cancel(item.seq, "A is right")
    sync(qtbot, b_path, server)
    assert rows(a) == rows(b) and counts(b)["conflict"] == 0
