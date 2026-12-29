"""Phase 14: backup and restore, upgrade with unsent rows, device codes, local permissions, version, rounding."""

import os
import sqlite3
import zipfile
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from ops_support import World

import stockflow
from stockflow.config import AppPaths
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import PLACES, display, places_of
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import backup as copy_database
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services import backup
from stockflow.services.number_series import set_device_code

ROOT = Path(__file__).resolve().parents[1]


def waiting(conn):
    return conn.execute("SELECT count(*) FROM outbox WHERE status NOT IN ('done', 'cancelled')").fetchone()[0]


def test_backup_then_restore_brings_back_the_books_and_the_photos(conn, db_path, tmp_path):
    World(conn).bora()
    photos = tmp_path / "attachments"
    (photos / "a").mkdir(parents=True)
    (photos / "a" / "x.webp").write_bytes(b"photo")
    made = backup.make(conn, tmp_path / "backups", photos)
    conn.close()
    target, restored_photos = tmp_path / "other" / "stockflow.sqlite3", tmp_path / "other" / "attachments"
    target.parent.mkdir()
    assert backup.restore(made, target, restored_photos, tmp_path / "safety") is None
    again = sqlite3.connect(target)
    assert again.execute("SELECT count(*) FROM document").fetchone()[0] == 1
    again.close()
    assert (restored_photos / "a" / "x.webp").read_bytes() == b"photo"


def test_restore_never_drops_unsent_entries_unless_forced(conn, db_path, tmp_path):
    world = World(conn)
    made = backup.make(conn, tmp_path / "backups", tmp_path / "none")
    world.bora()
    conn.close()
    with pytest.raises(ValidationError, match="not sent"):
        backup.restore(made, db_path, tmp_path / "attachments", tmp_path / "safety")
    safety = backup.restore(made, db_path, tmp_path / "attachments", tmp_path / "safety", force=True)
    assert safety and safety.exists()


def test_a_damaged_database_can_be_restored_and_is_kept(conn, db_path, tmp_path):
    World(conn).bora()
    made = backup.make(conn, tmp_path / "backups", tmp_path / "none")
    conn.close()
    damaged = b"not a database" * 1000
    db_path.write_bytes(damaged)
    with pytest.raises(ValidationError, match="damaged"):  # unsent entries cannot be counted: ask first
        backup.restore(made, db_path, tmp_path / "attachments", tmp_path / "safety")
    assert db_path.read_bytes() == damaged
    safety = backup.restore(made, db_path, tmp_path / "attachments", tmp_path / "safety", force=True)
    assert safety and safety.read_bytes() == damaged
    restored = connect(db_path)
    assert restored.execute("SELECT count(*) FROM outbox").fetchone()[0] > 0
    restored.close()


def test_a_crafted_backup_cannot_write_outside_the_folder(conn, db_path, tmp_path):
    good = backup.make(conn, tmp_path / "backups", tmp_path / "none")
    with zipfile.ZipFile(good, "a") as out:
        out.writestr("attachments/../../escape.txt", "x")
    with pytest.raises(ValidationError):
        backup.restore(good, tmp_path / "new.sqlite3", tmp_path / "attachments", tmp_path / "safety")
    assert not (tmp_path.parent / "escape.txt").exists()


def test_old_backups_are_pruned_and_the_newest_stays(tmp_path):
    for stamp in ("20260101-000000", "20261201-000000"):
        (tmp_path / f"{backup.PREFIX}{stamp}.zip").write_bytes(b"")
    assert backup.prune(tmp_path, 30, date(2027, 6, 1)) == 1
    assert [p.name for p in tmp_path.iterdir()] == [f"{backup.PREFIX}20261201-000000.zip"]


def test_unsent_rows_survive_an_upgrade(conn, db_path, tmp_path):
    World(conn).bora()
    before = waiting(conn)
    conn.close()
    again = connect(db_path)
    migrate(again, tmp_path / "backups")
    assert before and waiting(again) == before


def test_two_pcs_with_device_codes_never_share_a_number_cc70(tmp_path):
    numbers = []
    for code in ("A", "B"):
        pc = connect(tmp_path / f"{code}.sqlite3")
        migrate(pc)
        world = World(pc)
        set_device_code(pc, world.svc.session, code)
        world.bora()
        numbers.append(pc.execute("SELECT doc_no FROM document").fetchone()[0])
    assert len(set(numbers)) == 2


@pytest.mark.skipif(os.name != "posix", reason="Windows per-user folders carry their own access list")
def test_the_data_folder_is_for_this_user_only(tmp_path):
    paths = AppPaths(tmp_path / "data", tmp_path / "config", tmp_path / "logs")
    paths.ensure()
    assert paths.data_dir.stat().st_mode & 0o077 == 0


def test_one_version_everywhere():
    assert f'version = "{stockflow.__version__}"' in (ROOT / "pyproject.toml").read_text()
    assert f"## {stockflow.__version__}" in (ROOT / "CHANGELOG.md").read_text()


def test_quantities_round_at_display_only():
    assert (places_of("bags_lbs"), places_of("meters"), places_of("thans")) == (
        PLACES["lbs"], PLACES["meters"], PLACES["pieces"])  # fmt: skip
    assert display(Decimal("10.456"), 1) == "10.5"


def test_the_copy_an_upgrade_writes_can_be_restored_as_it_is(conn, db_path, tmp_path):
    """Found in the installed program: --restore took only zip backups, not stockflow-before-v*.sqlite3."""
    conn.execute("INSERT INTO app_setting (key, value) VALUES ('probe', 'before')")
    copy = copy_database(conn, tmp_path / "copies", "before-v99")
    conn.execute("UPDATE app_setting SET value='after' WHERE key='probe'")
    conn.close()
    safety = backup.restore(copy, db_path, tmp_path / "attachments", tmp_path / "keep")
    with sqlite3.connect(db_path) as again:
        assert again.execute("SELECT value FROM app_setting WHERE key='probe'").fetchone()[0] == "before"
    assert safety and safety.exists()
