"""The uninstaller's data removal: only StockFlow's own files and sign-ins, and unsent work is counted first."""

from contextlib import closing

from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services import uninstall

URL = "https://a.supabase.co"


def make_database(folder, unsent=0, user="u1"):
    folder.mkdir(parents=True, exist_ok=True)
    with closing(connect(folder / "stockflow.sqlite3")) as conn:
        migrate(conn, folder / "backups")
        conn.execute("INSERT INTO app_setting (key, value) VALUES ('bound_server', ?)", (URL,))
        conn.execute(
            "INSERT INTO session_profile (user_id, full_name, role, synced_at) VALUES (?, 'N', 'owner', 'x')", (user,)
        )
        for n in range(unsent):
            conn.execute(
                "INSERT INTO outbox (client_doc_id, rpc, entity, entity_id, payload, depends_on, created_at) "
                "VALUES (?, 'r', 'party', ?, '{}', '[]', 'x')",
                (f"d{n}", f"e{n}"),
            )


def test_unsent_entries_of_every_server_are_counted(tmp_path):
    root = tmp_path / "StockFlow"
    make_database(root, unsent=2)
    make_database(root / "projects" / "other", unsent=1)
    assert uninstall.unsent_count(root) == 3
    assert uninstall.known_servers_and_users(root, "https://b") == ({URL, "https://b"}, {"u1"})


def test_only_stockflow_files_are_deleted(tmp_path):
    root = tmp_path / "StockFlow"
    make_database(root)
    make_database(root / "projects" / "other")
    mine = ["attachments/2026/p.webp", "Logs/stockflow.log.1", "backups/stockflow-full-20261228-1.zip"]
    others = ["notes.txt", "backups/family.zip", "Logs/other.log", "projects/other/keep.docx"]
    for name in mine + others:
        (root / name).parent.mkdir(parents=True, exist_ok=True)
        (root / name).write_text("x")
    assert uninstall.purge_files(root, backups=True)
    left = sorted(p.relative_to(root).as_posix() for p in root.rglob("*") if p.is_file())
    assert left == sorted(others)


def test_an_empty_data_folder_disappears_and_another_folder_is_refused(tmp_path):
    root = tmp_path / "StockFlow"
    make_database(root)
    assert uninstall.purge_files(root, backups=True) and not root.exists()
    make_database(tmp_path / "Documents")
    assert not uninstall.purge_files(tmp_path / "Documents")
    assert (tmp_path / "Documents" / "stockflow.sqlite3").exists()


def test_only_sign_ins_of_this_installation_are_selected():
    ours = [f"{URL}:refresh_token:u1", f"{URL}:last_user", f"{URL}:offline_name:a@b.pk", "https://z:offline:u1"]
    theirs = ["https://z:last_user", "https://z:offline_name:u1", "someone@example.com"]
    listed = [(f"{key}@StockFlow", key) for key in ours + theirs]
    listed += [("git:https://github.com", f"{URL}:last_user")]  # another program's entry
    assert uninstall.our_targets(listed, {URL}, {"u1"}) == [f"{key}@StockFlow" for key in ours]


def test_backups_stay_unless_they_are_asked_for(tmp_path):
    root = tmp_path / "StockFlow"
    make_database(root)
    make_database(root / "projects" / "other")
    kept = [root / "backups" / "stockflow-full-20261228-1.zip", root / "projects" / "other" / "backups" / "b.txt"]
    for path in kept:
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text("x")
    assert uninstall.purge_files(root)
    assert all(path.exists() for path in kept)
    assert not (root / "stockflow.sqlite3").exists()


def test_purge_needs_the_confirmation_argument(tmp_path, monkeypatch):
    root = tmp_path / "StockFlow"
    make_database(root)
    monkeypatch.setattr(uninstall, "data_root", lambda: root)
    monkeypatch.setattr(uninstall, "stored_credentials", list)
    assert uninstall.command(["StockFlow.exe", "--purge-data"]) == 2
    assert (root / "stockflow.sqlite3").exists()
    assert uninstall.command(["StockFlow.exe", "--purge-data", "--confirmed"]) == 0
    assert not (root / "stockflow.sqlite3").exists()
