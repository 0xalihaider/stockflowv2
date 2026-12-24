"""PF-15: "viewed by" on sensitive screens (PRD Part 4 §4.1, Part 14 §10.6; BR-10, PERM-11, PERM-18)."""

import copy
import json

import pytest
from ops_support import OWNER, World

from stockflow.domain import fields
from stockflow.services import view_log
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.ops import TYPES
from stockflow.services.settings_service import SettingsService
from stockflow.ui.pages.detail_view import DetailView


@pytest.fixture
def w(conn):
    return World(conn)


def views(conn):
    rows = conn.execute("SELECT * FROM outbox WHERE rpc='sf_record_view' ORDER BY seq").fetchall()
    return [(r["author_id"], json.loads(r["payload"])) for r in rows]


def salary_sheet(w, monkeypatch, lot="T-031"):
    """Salary sheets are not built yet (PY steps): an entry stands in under their screen name."""
    kind = copy.copy(TYPES["bora_entry"])
    object.__setattr__(kind, "menu", "payroll.salary_sheet")
    monkeypatch.setitem(TYPES, "salary_sheet", kind)
    monkeypatch.setitem(fields.FIELDS, "salary_sheet.notes", fields.FIELDS["bora_entry.notes"])
    monkeypatch.setitem(fields._REVEALED_BY, "salary_sheet.notes", ())
    doc = w.bora(lines=[w.line(lot, "Tana")])
    w.conn.execute("UPDATE document SET doc_type='salary_sheet' WHERE id=?", (doc,))
    return Ref(DOCUMENT, doc)


def opened(qtbot, w, refs):
    view = DetailView(w.conn, OWNER, lambda n: refs[n] if 0 <= n < len(refs) else None)
    qtbot.addWidget(view)
    return view


def test_viewing_a_salary_detail_view_logs_one_row_offline_when_the_setting_is_on(qtbot, w, monkeypatch):
    ref = salary_sheet(w, monkeypatch)
    view = opened(qtbot, w, [ref])
    view.show_ref()  # a refresh of the same viewing
    assert [(who, p["screen"], p["record_id"]) for who, p in views(w.conn)] == [("u1", "salary_sheet", ref.id)]
    assert views(w.conn)[0][1]["viewed_at"] and views(w.conn)[0][1]["client_doc_id"]


def test_each_new_viewing_logs_again_but_moving_does_not_flood(qtbot, w, monkeypatch):
    first, second = salary_sheet(w, monkeypatch), salary_sheet(w, monkeypatch, "T-099")
    view = opened(qtbot, w, [first, second])
    view.step(1)
    view.step(-1)
    assert [p["record_id"] for _, p in views(w.conn)] == [first.id, second.id, first.id]
    opened(qtbot, w, [first])
    assert len(views(w.conn)) == 4


def test_nothing_is_logged_when_the_setting_is_off(qtbot, w, monkeypatch):
    SettingsService(w.conn, OWNER).set("log_sensitive_views", False)
    opened(qtbot, w, [salary_sheet(w, monkeypatch)])
    assert views(w.conn) == []


def test_an_ordinary_detail_view_writes_nothing_PERM_18(qtbot, w):
    ref = Ref(DOCUMENT, w.bora())
    before = w.conn.total_changes
    opened(qtbot, w, [ref])
    assert w.conn.total_changes == before


@pytest.mark.parametrize("screen", ["salary_sheet", "contract_sheet", "cost_sheet"])
def test_every_sensitive_screen_is_logged(conn, screen):
    view_log.log_view(conn, OWNER, screen, "2026-12")
    assert [p["screen"] for _, p in views(conn)] == [screen]
