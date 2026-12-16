import shutil
import sqlite3

import pytest

from stockflow.infrastructure.db import migrations
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.infrastructure.db.migrations import available, migrate


def test_connection_pragmas(conn):
    assert conn.execute("PRAGMA foreign_keys").fetchone()[0] == 1
    assert conn.execute("PRAGMA journal_mode").fetchone()[0] == "wal"
    assert conn.execute("PRAGMA synchronous").fetchone()[0] == 2  # FULL (SYNC-02)
    assert conn.execute("PRAGMA busy_timeout").fetchone()[0] >= 5000


def test_migrations_reach_latest_and_are_idempotent(conn, db_path):
    latest = available()[-1][0]
    assert conn.execute("PRAGMA user_version").fetchone()[0] == latest
    assert migrate(conn, db_path.parent / "backups") == latest  # second run does nothing
    assert conn.execute("PRAGMA integrity_check").fetchone()[0] == "ok"


def test_newer_database_is_refused(conn):
    conn.execute("PRAGMA user_version = 999")
    with pytest.raises(RuntimeError, match="newer"):
        migrate(conn)


def test_transaction_rolls_back_on_error(conn):
    with pytest.raises(ZeroDivisionError), transaction(conn):
        conn.execute("INSERT INTO app_setting VALUES ('a', '1')")
        1 / 0  # noqa: B018
    assert conn.execute("SELECT count(*) FROM app_setting").fetchone()[0] == 0


def test_second_writer_waits_then_fails_cleanly(db_path, conn):
    other = connect(db_path)
    other.execute("PRAGMA busy_timeout = 100")
    with transaction(conn):
        conn.execute("INSERT INTO app_setting VALUES ('k', 'v')")
        with pytest.raises(sqlite3.OperationalError, match="locked"):
            other.execute("BEGIN IMMEDIATE")
    other.close()


def test_upgrade_backs_up_populated_database_and_backup_restores(conn, db_path, tmp_path, monkeypatch):
    released = migrations.available()
    conn.execute("INSERT INTO app_setting (key, value) VALUES ('factory', 'before upgrade')")
    old_version = migrations.current_version(conn)
    next_step = (old_version + 1, f"{old_version + 1:04d}_test.sql", "DELETE FROM app_setting;")
    monkeypatch.setattr(migrations, "available", lambda: [*released, next_step])

    assert migrations.migrate(conn, tmp_path / "bk") == old_version + 1
    assert conn.execute("SELECT count(*) FROM app_setting").fetchone()[0] == 0

    [saved] = (tmp_path / "bk").glob("*.sqlite3")
    restored_path = tmp_path / "restored.sqlite3"
    shutil.copy(saved, restored_path)
    restored = connect(restored_path)
    try:
        assert migrations.current_version(restored) == old_version
        assert restored.execute("SELECT value FROM app_setting WHERE key='factory'").fetchone()[0] == "before upgrade"
    finally:
        restored.close()
