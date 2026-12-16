from __future__ import annotations

import os
from pathlib import Path

import pytest

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # UI tests run headless in CI

from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402


@pytest.fixture
def db_path(tmp_path: Path) -> Path:
    return tmp_path / "test.sqlite3"


@pytest.fixture
def conn(db_path: Path):
    c = connect(db_path)
    migrate(c, db_path.parent / "backups")
    yield c
    c.close()


@pytest.fixture(autouse=True)
def isolated_home(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    monkeypatch.setenv("STOCKFLOW_HOME", str(tmp_path / "home"))
    for name in ("ENVIRONMENT", "SUPABASE_URL", "SUPABASE_PUBLISHABLE_KEY", "SYNC_INTERVAL_SECONDS"):
        monkeypatch.delenv(f"STOCKFLOW_{name}", raising=False)
