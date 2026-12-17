"""Download engine: cursors, one transaction per batch, unsent local edits kept (SYNC-10, SYNC-11, SYNC-18)."""

import pytest

from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import enqueue
from stockflow.sync.pull import Stream, pull_stream


def apply_note(conn, row):
    conn.execute(
        "INSERT INTO note (id, body) VALUES (?,?) ON CONFLICT (id) DO UPDATE SET body=excluded.body",
        (row["id"], row["body"]),
    )


NOTES = Stream("notes", "sf_pull_notes", "note", apply_note)


class Server:
    def __init__(self, *rows):
        self.rows = [{"id": i, "body": body, "change_id": n} for n, (i, body) in enumerate(rows, start=1)]
        self.asked: list[int] = []

    def pull(self, rpc, params):
        self.asked.append(params["since"])
        newer = sorted((r for r in self.rows if r["change_id"] > params["since"]), key=lambda r: r["change_id"])
        return newer[: params["max_rows"]]


@pytest.fixture(autouse=True)
def note_table(conn):
    conn.execute("CREATE TABLE note (id TEXT PRIMARY KEY, body TEXT NOT NULL)")


def notes(conn):
    return dict(conn.execute("SELECT id, body FROM note ORDER BY id").fetchall())


def cursor(conn):
    row = conn.execute("SELECT cursor FROM sync_cursor WHERE stream='notes'").fetchone()
    return row[0] if row else 0


def test_pulls_every_page_and_resumes_from_the_cursor(conn):
    server = Server(("a", "1"), ("b", "2"), ("c", "3"))
    assert pull_stream(conn, server, NOTES, page=2) == 3
    assert notes(conn) == {"a": "1", "b": "2", "c": "3"} and cursor(conn) == 3 and server.asked == [0, 2]
    server.rows.append({"id": "a", "body": "changed", "change_id": 4})
    assert pull_stream(conn, server, NOTES, page=2) == 1
    assert server.asked[-1] == 3 and notes(conn)["a"] == "changed"


def test_a_crash_mid_batch_leaves_the_batch_and_cursor_untouched(conn):
    def apply_then_fail(c, row):
        apply_note(c, row)
        if row["id"] == "d":
            raise RuntimeError("power cut")

    server = Server(("a", "1"), ("b", "2"), ("c", "3"), ("d", "4"))
    with pytest.raises(RuntimeError):
        pull_stream(conn, server, Stream("notes", "f", "note", apply_then_fail), page=2)
    assert notes(conn) == {"a": "1", "b": "2"} and cursor(conn) == 2  # the first batch stays, the second is gone
    assert pull_stream(conn, server, NOTES, page=2) == 2 and len(notes(conn)) == 4


def test_a_server_row_never_overwrites_an_unsent_local_edit(conn):
    conn.execute("INSERT INTO note VALUES ('a', 'mine')")
    with transaction(conn):
        enqueue(conn, rpc="f", entity="note", entity_id="a", payload={}, author_id="u1")
    server = Server(("a", "theirs"), ("b", "2"), ("c", "3"))

    assert pull_stream(conn, server, NOTES, page=2) == 2
    assert notes(conn) == {"a": "mine", "b": "2", "c": "3"}
    assert cursor(conn) == 0  # held behind the skipped row, so it is offered again
    conn.execute("UPDATE outbox SET status='done'")
    pull_stream(conn, server, NOTES, page=2)
    assert notes(conn)["a"] == "theirs" and cursor(conn) == 3


def test_a_server_that_ignores_the_cursor_cannot_loop_forever(conn):
    class Stuck:
        def pull(self, rpc, params):
            return [{"id": "a", "body": "1", "change_id": 1}]

    assert pull_stream(conn, Stuck(), NOTES, page=1) == 1
