"""One program per database, a clear message for a damaged one, and restore that changes nothing when refused."""

import zipfile
from contextlib import closing
from pathlib import Path

import pytest

from stockflow import app
from stockflow.config import AppConfig, AppPaths, ConfigError
from stockflow.domain.errors import ValidationError
from stockflow.services import backup


def make_paths(tmp_path: Path) -> AppPaths:
    paths = AppPaths(tmp_path / "data", tmp_path / "config", tmp_path / "logs")
    paths.ensure()
    return paths


def test_only_one_program_holds_a_database(tmp_path):
    paths = make_paths(tmp_path)
    first = app.instance_lock(paths)
    assert first is not None
    assert app.instance_lock(paths) is None
    first.unlock()
    assert app.instance_lock(paths) is not None


def test_restore_is_refused_while_the_program_is_open(tmp_path, capsys):
    paths = make_paths(tmp_path)
    with closing(app.open_database(paths)) as conn:
        source = backup.make(conn, paths.backup_dir, paths.attachments_dir)
    held = app.instance_lock(paths)
    assert app.backup_command(paths, ["stockflow", "--restore", str(source)]) == 1
    assert "is open" in capsys.readouterr().out
    held.unlock()
    assert app.backup_command(paths, ["stockflow", "--restore", str(source)]) == 0


def test_a_damaged_database_is_explained_and_left_alone(tmp_path):
    paths = make_paths(tmp_path)
    paths.db_path.write_bytes(b"not a database" * 100)
    (paths.backup_dir / "stockflow-full-20261228-000000.zip").write_text("x")
    with pytest.raises(Exception) as caught:
        app.open_database(paths)
    message = app.startup_failure(paths, caught.value)
    assert "stockflow-full-20261228-000000.zip" in message and "--restore" in message
    assert paths.db_path.read_bytes() == b"not a database" * 100


def test_a_crafted_backup_changes_nothing(tmp_path):
    paths = make_paths(tmp_path)
    with closing(app.open_database(paths)) as conn:
        source = backup.make(conn, paths.backup_dir, paths.attachments_dir)
    with zipfile.ZipFile(source, "a") as archive:
        archive.writestr("attachments/../../outside.txt", "x")
    before = paths.db_path.read_bytes()
    with pytest.raises(ValidationError):
        backup.restore(source, paths.db_path, paths.attachments_dir, paths.backup_dir)
    assert paths.db_path.read_bytes() == before
    assert not (tmp_path / "outside.txt").exists()


def test_images_are_converted_without_pillow():
    """CVE-2026-137940 has no fixed Pillow: the program converts with Qt, so Pillow is not shipped."""
    root = Path(__file__).resolve().parents[1]
    assert 'name = "pillow"' not in (root / "uv.lock").read_text(encoding="utf-8")


def test_a_broken_settings_file_is_a_config_error(tmp_path):
    paths = make_paths(tmp_path)
    for text in ('supabase_url = "C:\\Users', 'sync_interval_seconds = "often"'):
        paths.config_file.write_text(text, encoding="utf-8")
        with pytest.raises(ConfigError):
            AppConfig.load(paths)
