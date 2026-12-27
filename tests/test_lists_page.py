"""MS-07 (BR-88, BR-14): the Lists page; production and doffing take shifts, stop reasons and grades from it."""

import ast
from datetime import date
from decimal import Decimal
from pathlib import Path

import pytest
from ops_support import OWNER, World
from PySide6.QtWidgets import QMessageBox

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services import detail_service, masters
from stockflow.services.masters import LIST_ITEM, LOOM, MasterService, list_options
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.document_page import DocumentPage

D = date(2026, 12, 10)
SERVICES = Path(masters.__file__).parent

_WINDOWS: list[MainWindow] = []  # qtbot keeps only a weak reference


@pytest.fixture(autouse=True)
def warned(monkeypatch):
    shown: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text: shown.append(text))
    return shown


@pytest.fixture
def w(conn):
    return World(conn)


def window(qtbot, conn, role="owner"):
    win = MainWindow(conn, Session.builtin(role, "u1"))
    qtbot.addWidget(win)
    _WINDOWS.append(win)
    return win


def page_of(win, key):
    win.open_page(key)
    page = win.page(key)
    page.reload()
    return page


def lists(conn):
    return MasterService(conn, OWNER, LIST_ITEM)


def item_id(conn, kind, code):
    return conn.execute("SELECT id FROM list_item WHERE kind=? AND code=?", (kind, code)).fetchone()[0]


def add(conn, kind, name, **extra):
    return lists(conn).create({"kind": kind, "name": name, **extra})


def combo(page, name):
    editor = page.form.field(name).editor
    return {editor.itemData(i): editor.itemText(i) for i in range(editor.count())}


def fill(page, **values):
    for name, value in values.items():
        page.form.field(name).set_value(value)


def test_the_lists_page_adds_a_stop_reason_seen_on_the_production_forms(qtbot, conn, w):
    w.chain_to_loom()
    win = window(qtbot, conn)
    page = page_of(win, "masters.lists")
    fill(page, kind="stop_reason", name="Oil leak")
    page.save()
    assert ("Oil leak", "Oil leak") in list_options(conn, "stop_reason")

    production = page_of(win, "operations.daily_production")
    assert combo(production.entries, "stop_reason")["Oil leak"] == "Oil leak"
    production.date.set_value(D)
    column = next(c for c in production.grid.model.columns if c.name == "stop_reason")
    assert ("Oil leak", "Oil leak") in column.options
    assert w.production(stop_reason="Oil leak")


def test_the_form_shows_only_the_fields_of_the_chosen_list(qtbot, conn):
    page = page_of(window(qtbot, conn), "masters.lists")
    extras = ("hours", "sale_rate_pct", "disposal_action")

    def shown():
        return [n for n in extras if not page.form.field(n).isHidden()]

    assert page.form.field("code").isHidden()  # fixed by the service
    for kind, wanted in (("shift", ["hours"]), ("grade", ["sale_rate_pct"]), ("waste_type", ["disposal_action"]),
                         ("job", [])):  # fmt: skip
        fill(page, kind=kind)
        assert shown() == wanted
    page.load(item_id(conn, "shift", "Night"))
    assert shown() == ["hours"] and not page.form.field("kind").editor.isEnabled()
    page.new()
    assert page.form.field("kind").editor.isEnabled()


def test_a_new_grade_and_shift_are_offered_and_saved(qtbot, conn, w):
    w.chain_to_loom()
    win = window(qtbot, conn)
    add(conn, "grade", "C")
    add(conn, "shift", "Evening", hours="8")
    doffing = page_of(win, "operations.doffing")
    assert "C" in combo(doffing, "grade") and doffing.form.field("grade").value() == "A"
    w.save("doffing", {"date": D, "loom_id": w.loom, "meters": "50", "grade": "C"})
    production = page_of(win, "operations.daily_production")
    assert combo(production.entries, "shift")["Evening"] == "Evening (8 h)"
    assert production.shift.editor.findData("Evening") >= 0
    w.production(shift="Evening", meters="20")


def test_a_deactivated_value_is_refused_on_new_entries_and_kept_on_saved_ones(qtbot, conn, w, monkeypatch):
    w.chain_to_loom()
    doc = w.production(shift="Night")
    than = w.save("doffing", {"date": D, "loom_id": w.loom, "meters": "50", "grade": "B"})
    for kind, code in (("shift", "Night"), ("stop_reason", "Power cut"), ("grade", "B")):
        lists(conn).set_active(item_id(conn, kind, code), False)
    with pytest.raises(ValidationError, match="shift"):
        w.production(date=date(2026, 12, 11), shift="Night", stop_min="0")
    with pytest.raises(ValidationError, match="stop_reason"):
        w.production(date=date(2026, 12, 11))
    with pytest.raises(ValidationError, match="grade"):
        w.save("doffing", {"date": D, "loom_id": w.loom, "meters": "5", "grade": "B"})

    monkeypatch.setattr(DocumentPage, "confirm", lambda *a: True)  # doffed more than logged: save anyway
    win = window(qtbot, conn)
    for key, doc_id, expected in (
        ("operations.daily_production", doc, {"shift": "Night", "stop_reason": "Power cut"}),
        ("operations.doffing", than, {"grade": "B"}),
    ):
        page = page_of(win, key)
        page = getattr(page, "entries", page)
        page.load(doc_id)
        assert {n: page.form.field(n).value() for n in expected} == expected
        fill(page, reason="typo")
        page.save()
        assert page.message.text().startswith("Saved"), page.message.text()
        assert {n: page.service.get(doc_id)["data"][n] for n in expected} == expected
        page.new()
        assert all(code not in combo(page, name) for name, code in expected.items())


def test_the_last_active_item_of_a_list_stays(conn):
    night, morning = item_id(conn, "shift", "Night"), item_id(conn, "shift", "Morning")
    lists(conn).set_active(night, False)
    with pytest.raises(ValidationError, match="last active"):
        lists(conn).set_active(morning, False)
    lists(conn).update(morning, {"hours": "8"})  # other edits still work
    lists(conn).set_active(night, True)
    lists(conn).set_active(morning, False)


def test_a_renamed_value_reads_by_its_new_name(conn, w):
    w.chain_to_loom()
    doc = w.production()
    lists(conn).update(item_id(conn, "stop_reason", "Power cut"), {"name": "No electricity"})
    found = detail_service.detail(conn, OWNER, detail_service.Ref(detail_service.DOCUMENT, doc))
    assert "No electricity" in [value for _, value in found.summary]


def test_loom_speed_uses_the_shifts_of_the_list(conn, w):
    service = MasterService(conn, OWNER, LOOM)
    loom = dict(service.get(w.loom), efficiency_target=Decimal(100))
    before = masters.loom_speed(conn, loom, w.quality)["expected_m_day"]
    lists(conn).set_active(item_id(conn, "shift", "Night"), False)
    assert masters.loom_speed(conn, loom, w.quality)["expected_m_day"] == before / 2


def test_no_grade_or_stop_reason_literal_is_left_in_services():
    # "Fent" is not here: it is the fixed grade of every fents lot (BR-45), not something the Owner lists
    literals = {"Warp break", "Weft break", "Power cut", "Rag", "Morning", "Night"}
    for path in SERVICES.rglob("*.py"):
        tree = ast.parse(path.read_text(encoding="utf-8"))
        names = {n.id for n in ast.walk(tree) if isinstance(n, ast.Name)}
        assert not names & {"GRADES", "STOP_REASONS"}, path
        found = {n.value for n in ast.walk(tree) if isinstance(n, ast.Constant) and isinstance(n.value, str)}
        assert not found & literals, path
