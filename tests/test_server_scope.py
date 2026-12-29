"""Pointing the app at another Supabase project never shows or uploads the first project's data (SYNC-20, SYNC-22)."""

from contextlib import closing

import pytest
from test_offline_sync import FakeServer, engine, party

from stockflow.config import AppPaths
from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services import server_scope
from stockflow.services.party_service import PartyService
from stockflow.sync.outbox import counts

OLD, NEW = "https://old.supabase.co", "https://new.supabase.co"
OWNER = Session.builtin("owner", "u1")


def known(url, user_id):  # this PC has only ever signed in to the old project
    return (url, user_id) == (OLD, "u1")


def open_for(base, url):
    paths = server_scope.paths_for_server(base, url, known)
    paths.ensure()
    conn = connect(paths.db_path)
    migrate(conn, paths.backup_dir)
    server_scope.bind(conn, url)
    return paths, conn


def names(conn):
    return [r[0] for r in conn.execute("SELECT party_name FROM party ORDER BY party_name")]


@pytest.fixture
def base():
    """A database as the app left it before it was tied to a server: a signed-in user and one unsent entry."""
    paths = AppPaths.default()
    paths.ensure()
    with closing(connect(paths.db_path)) as conn:
        migrate(conn, paths.backup_dir)
        conn.execute(
            "INSERT INTO session_profile (user_id, full_name, role, synced_at) VALUES ('u1', 'Owner', 'owner', 'x')"
        )
        PartyService(conn, OWNER).create(party("Old unsent"))
    return paths


def test_another_project_gets_an_empty_database_and_the_old_one_is_kept(base):
    paths, conn = open_for(base, NEW)
    with closing(conn):
        assert paths.db_path != base.db_path and names(conn) == []
        server = FakeServer()
        engine(conn, server).run_once()
        assert server.calls == 0  # the old project's unsent entry is not uploaded here
    assert server_scope.unsent_elsewhere(base, paths) == 1


def test_the_first_project_keeps_its_database_and_uploads_what_waited(base):
    paths, conn = open_for(base, OLD)
    with closing(conn):
        assert paths == base and names(conn) == ["Old unsent"]
        server = FakeServer()
        engine(conn, server).run_once()
        assert [p["name"] for p in server.parties.values()] == ["Old unsent"]


def test_offline_entry_survives_restart_and_project_switch_and_uploads_once(base):
    _, conn = open_for(base, NEW)
    server = FakeServer()
    server.down = True
    with closing(conn):
        PartyService(conn, OWNER).create(party("New offline"))
        engine(conn, server).run_once()
    open_for(base, OLD)[1].close()  # switch away and back
    _, conn = open_for(base, NEW)
    with closing(conn):
        assert names(conn) == ["New offline"] and counts(conn)["retry"] == 1
        server.down, server.fail_after_apply = False, True  # saved by the server, the reply is lost
        conn.execute("UPDATE outbox SET next_attempt_at=NULL")
        engine(conn, server).run_once()
        conn.execute("UPDATE outbox SET next_attempt_at=NULL")
        engine(conn, server).run_once()
        assert [p["name"] for p in server.parties.values()] == ["New offline"]
        assert counts(conn) == {"pending": 0, "retry": 0, "rejected": 0, "conflict": 0}


def test_offline_only_uses_the_first_database(base):
    assert server_scope.paths_for_server(base, "", known) == base


def test_a_database_of_another_project_is_refused(base):
    open_for(base, OLD)[1].close()
    with closing(connect(base.db_path)) as conn, pytest.raises(ValidationError):
        server_scope.bind(conn, NEW)


def test_keyring_sign_in_decides_who_the_database_belongs_to(vault):
    assert not server_scope.signed_in_here(NEW, "u1")
    vault["StockFlow", f"{OLD}:offline:u1"] = "x"
    assert server_scope.signed_in_here(OLD, "u1") and not server_scope.signed_in_here(NEW, "u1")


def test_a_new_project_sign_in_on_old_data_does_not_hand_it_over(base):
    """The real failure: the app without server scoping opened the old database with the new project."""
    with closing(connect(base.db_path)) as conn:
        engine(conn, FakeServer()).run_once()  # u1 uploaded it to the old project
        conn.execute(
            "INSERT INTO session_profile (user_id, full_name, role, synced_at) VALUES ('u2', 'N', 'owner', 'x')"
        )
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('server_url', ?)", (NEW,))  # the wrong binding

    def both(url, user_id):
        return (url, user_id) in {(OLD, "u1"), (NEW, "u2")}

    assert server_scope.paths_for_server(base, NEW, both) != base
    assert server_scope.paths_for_server(base, OLD, both) == base


def test_a_damaged_database_is_left_to_startup_and_restore(tmp_path):
    """Found in the packaged program: the server check read the file first and the program crashed."""
    paths = AppPaths(data_dir=tmp_path / "data", config_dir=tmp_path / "config", log_dir=tmp_path / "logs")
    paths.data_dir.mkdir(parents=True)
    paths.db_path.write_text("this is not a database")
    assert server_scope.paths_for_server(paths, "https://a.example", lambda *_: False) == paths
    own = paths.data_dir / "projects" / "a-example"
    own.mkdir(parents=True)
    (own / paths.db_path.name).touch()  # this server has its own database already: keep using that one
    assert server_scope.paths_for_server(paths, "https://a.example", lambda *_: False).data_dir == own
