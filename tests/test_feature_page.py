"""Feature Control page (PF-03; PRD Part 14 §10.4, Part 4 §4.3; BR-17, PERM-16, CC-67)."""

import re
from dataclasses import replace

import pytest
from ops_support import OWNER, World
from PySide6.QtWidgets import QMessageBox

from stockflow.domain.features import SWITCHES
from stockflow.domain.session import Session
from stockflow.services.feature_service import apply_server_row, is_on
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.feature_control import FeatureControlPage

URDU = re.compile("[؀-ۿ]")


@pytest.fixture(autouse=True)
def boxes(monkeypatch):
    """No modal dialog may open: questions are recorded and answered from `boxes.answers` (default Yes)."""

    class Boxes:
        questions: list[str] = []
        warnings: list[str] = []
        answers: list[bool] = []

    seen = Boxes()
    seen.questions, seen.warnings, seen.answers = [], [], []

    def question(parent, title, text, *args):
        seen.questions.append(text)
        yes = seen.answers.pop(0) if seen.answers else True
        return QMessageBox.StandardButton.Yes if yes else QMessageBox.StandardButton.No

    monkeypatch.setattr(QMessageBox, "question", question)
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text: seen.warnings.append(text))
    return seen


def page_of(qtbot, conn, session=OWNER):
    page = FeatureControlPage(conn, session)
    qtbot.addWidget(page)
    return page


def cell(page, key, column):
    table, row = page.rows[key]
    return table.item(row, column).text()


def status(page, key):
    return cell(page, key, 3)


def test_every_switch_has_english_and_urdu_text_and_an_off_behaviour():
    for key, switch in SWITCHES.items():
        assert switch.description and switch.off_behaviour, key
        assert URDU.search(switch.description_ur), key


def test_the_list_shows_each_switch_and_legacy_ones_apart(qtbot, conn):
    page = page_of(qtbot, conn)
    assert set(page.rows) == set(SWITCHES) - {"legacy_gatepasses"}  # the only gatepass is on sales
    for key in page.rows:
        switch = SWITCHES[key]
        table, _ = page.rows[key]
        assert table is (page.legacy_table if switch.legacy else page.table)
        assert cell(page, key, 0) == switch.name
        assert cell(page, key, 1) == switch.description
        assert cell(page, key, 2) == switch.description_ur
        assert status(page, key).startswith("On" if switch.default else "Off")
        assert cell(page, key, 5) == switch.off_behaviour
    assert cell(page, "in_house_packing", 4) == SWITCHES["processing"].name
    assert cell(page, "cheques", 4) == "—"


def test_the_owner_switches_a_feature_off_and_on(qtbot, conn):
    page = page_of(qtbot, conn)
    page.toggle_buttons["cheques"].click()
    assert not is_on(conn, "cheques") and status(page, "cheques").startswith("Off")
    assert page.toggle_buttons["cheques"].text() == "Turn on"
    page.toggle_buttons["cheques"].click()
    assert is_on(conn, "cheques") and status(page, "cheques").startswith("On")


def test_switching_a_parent_off_asks_and_takes_the_children(qtbot, conn, boxes):
    page = page_of(qtbot, conn)
    boxes.answers = [False]
    page.toggle_buttons["processing"].click()
    assert is_on(conn, "processing") and SWITCHES["in_house_packing"].name in boxes.questions[0]
    page.toggle_buttons["processing"].click()
    assert not is_on(conn, "processing")
    assert status(page, "in_house_packing").startswith("Off")


def test_switching_a_child_on_asks_to_switch_the_parent_on(qtbot, conn, boxes):
    page = page_of(qtbot, conn)
    page.toggle_buttons["processing"].click()
    boxes.questions.clear()
    boxes.answers = [False]
    page.toggle_buttons["in_house_packing"].click()
    assert SWITCHES["processing"].name in boxes.questions[0]
    assert not is_on(conn, "processing") and not is_on(conn, "in_house_packing")
    page.toggle_buttons["in_house_packing"].click()
    assert is_on(conn, "processing") and is_on(conn, "in_house_packing")


def test_cc67_a_blocked_switch_lists_the_open_records_and_each_opens(qtbot, conn):
    world = World(conn)
    world.chain_to_loom()
    conn.execute(
        "INSERT INTO worker_line (id, entry_date, employee_id, kind, amount, source_type, source_id, source_no, "
        "created_at) VALUES ('w1','2026-12-10',?,'earned','5','test','w1','w1','2026-12-10')",
        (world.weaver,),
    )
    page = page_of(qtbot, conn)
    page.toggle_buttons["contract_pay"].click()
    assert is_on(conn, "contract_pay")
    assert "Akram" in page.blockers.item(0).text()
    assert SWITCHES["contract_pay"].name in page.blockers_label.text()
    page.blockers.itemActivated.emit(page.blockers.item(0))
    assert "Akram" in page.detail.windowTitle()


def test_cc67_check_lists_blockers_without_changing_anything(qtbot, conn):
    world = World(conn)
    world.chain_to_loom()
    page = page_of(qtbot, conn)
    page.check_buttons["cheques"].click()
    assert page.blockers.count() == 0 and "Nothing" in page.blockers_label.text()
    apply_server_row(conn, {"key": "cheques", "enabled": False, "version": 2})
    page.reload()
    assert status(page, "cheques").startswith("Off")


def test_offline_switch_off_is_refused_with_the_reason(qtbot, conn, boxes):
    page = page_of(qtbot, conn, replace(OWNER, offline=True))
    page.toggle_buttons["cheques"].click()
    assert is_on(conn, "cheques") and "connection" in boxes.warnings[0]


@pytest.mark.parametrize("role", ["owner", "manager", "accountant", "viewer"])
def test_the_screen_is_hidden_for_other_roles(qtbot, conn, role):
    window = MainWindow(conn, Session.builtin(role, "u1"))
    qtbot.addWidget(window)
    assert ("admin.feature_control" in window._items) == (role == "owner")
    if role == "owner":
        assert isinstance(window.page("admin.feature_control"), FeatureControlPage)


def test_a_custom_role_with_view_does_not_get_the_screen(qtbot, conn):
    owner = Session.builtin("owner", "u1")
    custom = Session(user_id="u2", role="custom", full_name="C", permissions=owner.permissions)
    window = MainWindow(conn, custom)
    qtbot.addWidget(window)
    assert "admin.feature_control" not in window._items
