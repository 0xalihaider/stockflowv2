"""Sync safety: a server that is unreachable is retried, and this PC counts the server's book figures.

SYNC-01/07: a save counts as uploaded only when the server holds what this PC holds.
"""

import pytest
from ops_support import World

from stockflow.infrastructure.supabase_gateway import _TRANSIENT_PG_CODES
from stockflow.services import book_sync
from stockflow.sync.engine import PullRefused, TransientError

ME = "u1"


@pytest.mark.parametrize("code", ["PGRST000", "PGRST001", "PGRST002", "PGRST003"])
def test_a_database_the_server_cannot_reach_is_retried_not_refused(code):
    from postgrest.exceptions import APIError

    from stockflow.config import AppConfig
    from stockflow.infrastructure.supabase_gateway import SupabaseGateway

    class Down:
        def rpc(self, *_):
            raise APIError({"code": code, "message": "no connection", "details": None, "hint": None})

    gateway = SupabaseGateway(AppConfig(supabase_url="http://x", supabase_publishable_key="sb_publishable_x"))
    gateway._client = Down()
    assert code in _TRANSIENT_PG_CODES
    with pytest.raises(TransientError):
        gateway._rpc("sf_save_document", {})


@pytest.fixture
def uploaded(conn):
    """One Bora saved here and accepted by the server; nothing downloaded yet."""
    w = World(conn)
    w.bora()
    conn.execute("UPDATE outbox SET status='done'")
    conn.execute(
        "INSERT OR REPLACE INTO session_profile (user_id, full_name, role, synced_at) VALUES (?,?,?,?)",
        (ME, "O", "owner", "x"),
    )
    return w


def download(conn, change=None):
    """The server's copy of every line this PC made, as the pull would apply it."""
    for stream in book_sync.STREAMS:
        if stream.entity == "month_lock":
            continue
        for row in [dict(r) for r in conn.execute(f"SELECT * FROM {stream.entity}")]:  # noqa: S608
            stream.apply(conn, change(stream.entity, row) if change else row)


def counted(conn):
    rows = conn.execute("SELECT place, round(sum(quantity), 6) FROM stock_movement_live GROUP BY place ORDER BY place")
    return [tuple(r) for r in rows]


def test_an_identical_download_changes_nothing(conn, uploaded):
    before = counted(conn)
    download(conn)
    assert book_sync.differences(conn, ME) == 0
    assert counted(conn) == before


def test_a_line_the_server_worked_out_differently_counts_the_server_figure(conn, uploaded):
    line, before = conn.execute("SELECT id, quantity FROM stock_movement LIMIT 1").fetchone()
    change = lambda t, r: r | {"quantity": 1.5} if r["id"] == line else r  # noqa: E731
    download(conn, change)
    download(conn, change)  # the same page again changes nothing
    assert [
        float(r[0]) for r in conn.execute("SELECT quantity FROM stock_movement_live WHERE id LIKE ?", (line + "%",))
    ] == [1.5]
    assert conn.execute("SELECT quantity FROM stock_movement WHERE id=?", (line,)).fetchone()[0] == before  # kept


def test_a_line_the_server_never_made_stops_counting_for_the_owner_only(conn, uploaded):
    conn.execute("UPDATE session_profile SET role='manager' WHERE user_id=?", (ME,))
    assert book_sync.differences(conn, ME) == 0  # a Manager is not sent every line
    conn.execute("UPDATE session_profile SET role='owner' WHERE user_id=?", (ME,))
    assert book_sync.differences(conn, ME) > 0
    assert counted(conn) == []
    download(conn)  # it arrives after all: counted again
    assert counted(conn)


class Server:
    """Answers sf_lines_held for the lines it made."""

    def __init__(self, ids=(), refuse=False):
        self.ids, self.refuse, self.asked = set(ids), refuse, []

    def pull(self, rpc, params):
        assert rpc == "sf_lines_held"
        if self.refuse:
            raise PullRefused("PGRST202: no such function")
        self.asked += params["ids"]
        return [{"id": i} for i in params["ids"] if i in self.ids]


def test_sync03_a_manager_pc_stops_counting_only_what_the_server_says_it_lacks(conn, uploaded):
    conn.execute("UPDATE session_profile SET role='manager' WHERE user_id=?", (ME,))
    lines = [r[0] for r in conn.execute("SELECT id FROM stock_movement ORDER BY id")]
    lost = lines[0]
    every = [r[0] for t in book_sync._BOOKS for r in conn.execute(f"SELECT id FROM {t}")]  # noqa: S608
    server = Server(set(every) - {lost})
    assert book_sync.differences(conn, ME, server) == 1
    live = {r[0] for r in conn.execute("SELECT id FROM stock_movement_live")}
    assert live == set(lines) - {lost}
    server.asked = []
    assert book_sync.differences(conn, ME, server) == 0 and server.asked == []  # settled: not asked again


def test_sync03_an_older_server_changes_nothing(conn, uploaded):
    conn.execute("UPDATE session_profile SET role='manager' WHERE user_id=?", (ME,))
    before = counted(conn)
    assert book_sync.differences(conn, ME, Server(refuse=True)) == 0
    assert counted(conn) == before


def test_sync03_a_server_without_the_function_is_not_taken_for_a_dead_network(conn, uploaded):
    """The real gateway reports a missing function (PGRST202) as TransientError, not PullRefused."""

    class Old:
        def pull(self, rpc, params):
            raise TransientError("PGRST202")

    conn.execute("UPDATE session_profile SET role='manager' WHERE user_id=?", (ME,))
    before = counted(conn)
    assert book_sync.differences(conn, ME, Old()) == 0 and counted(conn) == before
