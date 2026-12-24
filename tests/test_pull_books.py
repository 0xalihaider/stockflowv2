"""Downloaded book rows (SYNC-11): a PC never doubles its own lines, and gets other PCs' lines."""

from decimal import Decimal

from books_support import insert
from posting_support import purchase

from stockflow.services import books, masters
from stockflow.services.book_sync import STREAMS as BOOKS
from stockflow.sync.pull import pull_stream

STREAMS = (masters.stream_of(masters.ACCOUNT), *BOOKS)


class Server:
    def __init__(self, tables):
        self.tables = tables

    def pull(self, rpc, params):
        rows = self.tables.get(rpc.removeprefix("sf_pull_"), [])
        return [r for r in rows if r["change_id"] > params["since"]][: params["max_rows"]]


def as_server(conn, table):
    """What the server would send back for the rows this PC posted."""
    out = []
    for n, row in enumerate(conn.execute(f"SELECT * FROM {table}"), 1):  # noqa: S608
        sent = {k: (str(v) if isinstance(v, Decimal) else v) for k, v in dict(row).items() if k != "client_doc_id"}
        out.append(sent | {"change_id": n})
    return out


def pull_all(conn, server):
    return sum(pull_stream(conn, server, stream) for stream in STREAMS)


def test_every_book_has_a_stream():
    assert {s.rpc.removeprefix("sf_pull_") for s in STREAMS} == {
        "accounts", "month_locks", "stock_movements", "ledger_lines", "cash_lines", "bills", "bill_voids",
        "bill_allocations", "gatepasses", "gatepass_events", "worker_lines",
    }  # fmt: skip


def test_own_lines_are_not_doubled_and_others_arrive(conn, db_path, tmp_path):
    insert(conn, "account", "a1", opening_balance="550000")
    purchase(conn)
    server = Server(
        {
            "stock_movements": as_server(conn, "stock_movement"),
            "ledger_lines": as_server(conn, "ledger_line"),
            "accounts": [{"id": "a2", "name": "Bank", "type": "Bank", "opening_balance": "10.5",
                          "opening_date": "2026-12-01", "active": True, "version": 1, "change_id": 1}],
            "month_locks": [{"id": "2026-11", "month": "2026-11-01", "locked": True, "change_id": 1}],
        }
    )  # fmt: skip
    pull_all(conn, server)
    assert books.party_balance(conn, "p1") == -100000
    assert books.stock_balance(conn, "tana_store", lot_id="lot-1") == 500
    assert books.account_balance(conn, "a2") == Decimal("10.5")
    assert conn.execute("SELECT month, locked FROM month_lock").fetchone()[:] == ("2026-11", 1)
