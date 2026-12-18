"""Two PCs end up with the same parties through the server (SYNC-11)."""

from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.sync.engine import PullRefused
from stockflow.sync.worker import SyncWorker
from stockflow.ui.main_window import MainWindow


class Server:
    def __init__(self):
        self.parties: dict[str, dict] = {}
        self.change_id = 0

    def call_rpc(self, rpc, params, *, as_user=None):
        p = params["payload"]
        old = self.parties.get(p["id"])
        if (old["version"] if old else 0) != p["base_version"]:
            return {"status": "conflict", "reason": "changed on another computer"}
        self.change_id += 1
        row = self.parties[p["id"]] = {
            "id": p["id"],
            "party_code": old["party_code"] if old else f"P-{len(self.parties) + 1:04d}",
            "party_name": p["party_name"],
            "party_type": p["party_type"],
            "roles": p["roles"],
            "phone": p["phone"],
            "city": p["city"],
            "credit_limit": p["credit_limit"],  # text, as sf_pull_parties sends it
            "active": True,
            "version": p["base_version"] + 1,
            "change_id": self.change_id,
            "created_at": "2026-12-17T00:00:00+00:00",
            "updated_at": "2026-12-17T00:00:00+00:00",
        }
        return {"status": "applied", "version": row["version"], "party_code": row["party_code"]}

    def pull(self, rpc, params):
        if rpc != "sf_pull_parties":
            return []
        newer = sorted(
            (r for r in self.parties.values() if r["change_id"] > params["since"]), key=lambda r: r["change_id"]
        )
        return newer[: params["max_rows"]]


def sync(qtbot, path, server):
    worker = SyncWorker(path, server, interval_s=3600)
    with qtbot.waitSignal(worker.status) as emitted:
        worker.start()
    worker.stop()
    return emitted.args[0]


def rows(conn):
    columns = "id, party_code, party_name, roles, city, credit_limit, version, sync_state"
    return [tuple(r) for r in conn.execute(f"SELECT {columns} FROM party ORDER BY party_name")]


def test_two_pcs_converge(qtbot, conn, db_path, tmp_path):
    other_path = tmp_path / "other.sqlite3"
    other = connect(other_path)
    migrate(other)
    server = Server()
    owner = Session.builtin("owner", "u1")
    pid = PartyService(conn, owner).create(PartyInput("Alpha", "Company", ("Buyer",), "1", "Lahore", "1234567.89"))
    PartyService(other, owner).create(PartyInput("Beta", "Person", ("Supplier",)))

    sync(qtbot, db_path, server)
    assert sync(qtbot, other_path, server)["pulled"] == 2  # Alpha, and its own Beta coming back
    sync(qtbot, db_path, server)
    assert rows(conn) == rows(other) and [r[2] for r in rows(conn)] == ["Alpha", "Beta"]
    assert str(rows(other)[0][5]) == "1234567.89"

    PartyService(other, owner).update(pid, PartyInput("Alpha Mills", "Company", ("Buyer",), "1", "Multan", "5"))
    sync(qtbot, other_path, server)
    assert sync(qtbot, db_path, server)["pulled"] == 1
    assert rows(conn) == rows(other) and rows(conn)[0][2] == "Alpha Mills"
    assert sync(qtbot, db_path, server)["pulled"] == 0
    other.close()


def test_a_refused_download_is_reported_and_keeps_the_upload(qtbot, conn, db_path):
    class Refusing(Server):
        def pull(self, rpc, params):
            raise PullRefused("42501: permission denied")

    PartyService(conn, Session.builtin("owner", "u1")).create(PartyInput("Alpha", "Company", ("Buyer",)))
    status = sync(qtbot, db_path, Refusing())
    assert status["message"] == "Could not download changes (see log)" and status["pending"] == 0


def test_the_parties_screen_shows_downloaded_rows(qtbot, conn):
    window = MainWindow(conn, Session.builtin("owner", "u1"))
    qtbot.addWidget(window)
    model = window.page("masters.parties").model
    conn.execute(
        "INSERT INTO party (id, party_name, party_type, created_at, updated_at) "
        "VALUES ('x', 'From PC 2', 'Company', 't', 't')"
    )
    window.on_sync_status({"online": True, "pulled": 1})
    assert model.rowCount() == 1
