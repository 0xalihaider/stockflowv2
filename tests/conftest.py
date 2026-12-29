from __future__ import annotations

import os
from pathlib import Path

import keyring
import pytest
from PySide6.QtCore import QEvent
from PySide6.QtWidgets import QApplication

os.environ.setdefault("QT_QPA_PLATFORM", "offscreen")  # UI tests run headless in CI

from stockflow.infrastructure.db.connection import connect  # noqa: E402
from stockflow.infrastructure.db.migrations import migrate  # noqa: E402


@pytest.hookimpl(wrapper=True)
def pytest_runtest_teardown(item):
    """Destroy this test's widgets now.

    pytest-qt closes them and calls deleteLater, but processEvents() does not run deferred deletes outside an event
    loop. They piled up (260,000 widgets) until some later test first waited, which then spent over 30 s destroying
    them and timed out before its background result was handled.
    """
    result = yield
    if app := QApplication.instance():
        app.sendPostedEvents(None, QEvent.Type.DeferredDelete.value)
    return result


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


@pytest.fixture(autouse=True)  # no test may touch the real OS keyring
def vault(monkeypatch: pytest.MonkeyPatch) -> dict[tuple[str, str], str]:
    store: dict[tuple[str, str], str] = {}
    monkeypatch.setattr(keyring, "get_password", lambda s, k: store.get((s, k)))
    monkeypatch.setattr(keyring, "set_password", lambda s, k, v: store.__setitem__((s, k), v))
    monkeypatch.setattr(keyring, "delete_password", lambda s, k: store.pop((s, k), None))
    return store


@pytest.fixture
def money_rules_apply(monkeypatch: pytest.MonkeyPatch) -> None:
    """Switch off the temporary PD-91 policy, to test the hiding mechanism that returns when the policy ends."""
    monkeypatch.setattr("stockflow.domain.fields.MONEY_VISIBLE_ROLES", ())
