"""P4-04, 07, 10, 13, 16, 19: the master screens."""

from datetime import date

import pytest
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.masters import MasterService
from stockflow.services.settings_service import SettingsService
from stockflow.ui.main_window import MainWindow

OWNER = Session.builtin("owner", "u1")


@pytest.fixture(autouse=True)
def no_message_boxes(monkeypatch):
    shown: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text: shown.append(text))
    return shown


_WINDOWS: list[MainWindow] = []  # qtbot keeps only a weak reference


def open_page(qtbot, conn, key, role="owner"):
    window = MainWindow(conn, Session.builtin(role, "u1"))
    qtbot.addWidget(window)
    _WINDOWS.append(window)
    window.show()
    window.open_page(key)
    return window.page(key)


def fill(page, **values):
    for name, value in values.items():
        page.form.field(name).set_value(value)


def cells(page, row=0):
    model = page.model
    return {
        model.headerData(c, Qt.Orientation.Horizontal): model.data(model.index(row, c))
        for c in range(model.columnCount())
    }


def test_parties_add_edit_deactivate_and_balances(qtbot, conn):
    page = open_page(qtbot, conn, "masters.parties")
    fill(page, party_name="Mills", roles=["Buyer"], credit_limit="300,000", opening_balance="80000",
         contact_person="Bilal", cnic="35", credit_days="30")  # fmt: skip
    page.save()
    row = cells(page)
    assert (row["Current Balance"], row["Available Credit"], row["Sync"]) == ("80,000.00", "220,000.00", "pending")
    assert page.form.field("party_name").value() == ""  # ready for the next one
    pid = page.model.row(0)["id"]
    page.load(pid)
    assert page.form.field("contact_person").value() == "Bilal"
    fill(page, city="Multan")
    page.save()
    assert cells(page)["City"] == "Multan"
    page.load(pid)
    assert page.active_btn.text() == "Deactivate"
    page.toggle_active()
    assert cells(page)["Active"] == "No"
    page.load(pid)
    assert page.active_btn.text() == "Reactivate"


def test_a_clicked_row_is_loaded_into_the_form(qtbot, conn):
    MasterService(conn, OWNER, masters.EXPENSE_HEAD).create({"name": "AAA", "cost_group": "Fixed"})
    page = open_page(qtbot, conn, "masters.expense_heads")
    page.table.clicked.emit(page.model.index(0, 0))
    page.detail.edit_btn.click()  # the row opens the Detail View first (Part 4 §4.1)
    assert page.form.field("name").value() == "AAA"


def test_parties_for_a_manager(qtbot, conn):
    page = open_page(qtbot, conn, "masters.parties", "manager")
    assert "Current Balance" not in cells_headers(page)
    assert page.form.field("credit_limit").editor.isReadOnly()
    assert page.form.field("opening_balance").isHidden()
    fill(page, party_name="Plain", roles=["Other"])
    page.save()
    assert page.model.rowCount() == 1
    page.table.clicked.emit(page.model.index(0, 0))
    assert not page.detail.edit_btn.isVisible()
    assert page.form.field("party_name").value() == ""  # a manager cannot edit


def cells_headers(page):
    return [page.model.headerData(c, Qt.Orientation.Horizontal) for c in range(page.model.columnCount())]


def test_typing_q01_shows_the_derived_values(qtbot, conn):
    page = open_page(qtbot, conn, "masters.qualities")
    for name, text in {"tana_count": "30", "bana_count": "30", "epi": "76", "ppi": "68", "width_in": "63"}.items():
        qtbot.keyClicks(page.form.field(name).editor, text)
    fill(page, tana_yarn_type="Cotton", bana_yarn_type="Cotton", weave="Plain")
    shown = {k: page.form.field(k).editor.text() for k in ("total_ends", "gsm", "reed_width", "yarn_lbs_m")}
    assert shown == {"total_ends": "4,788", "gsm": "119", "reed_width": "66.15", "yarn_lbs_m": "0.4322"}
    assert page.form.field("tana_crimp_pct").value() == 8
    page.save()
    row = cells(page)
    assert (row["Quality"], row["Total Ends"], row["GSM"], row["Sync"]) == (
        '30×30 / 76×68 / 63"', "4,788", "119", "pending")  # fmt: skip


def test_a_bad_entry_is_shown_beside_its_field(qtbot, conn, no_message_boxes):
    page = open_page(qtbot, conn, "masters.looms")
    fill(page, loom_no="L-07", loom_type="Air Jet", width_in="wide", rpm="900")
    page.save()
    assert "number" in page.form.field("width_in").error.text() and page.model.rowCount() == 0
    fill(page, width_in="72", loom_no="")
    page.save()
    assert page.form.field("loom_no").error.text() == "required" and not no_message_boxes


def test_loom_defaults_follow_type_and_settings(qtbot, conn):
    SettingsService(conn, OWNER).set("efficiency_targets", {"Normal Power Loom": "80", "Air Jet": "85"})
    MasterService(conn, OWNER, masters.QUALITY).create(
        {"tana_count": "30", "tana_yarn_type": "Cotton", "bana_count": "30", "bana_yarn_type": "Cotton",
         "epi": "76", "ppi": "68", "width_in": "63", "weave": "Plain"})  # fmt: skip
    page = open_page(qtbot, conn, "masters.looms")
    fill(page, loom_no="L-07", loom_type="Normal Power Loom", width_in="72")
    assert (page.form.field("rpm").value(), page.form.field("efficiency_target").value()) == (144, 80)
    fill(page, loom_type="Air Jet")
    assert page.form.field("rpm").value() is None and page.form.field("efficiency_target").value() == 85
    fill(page, loom_type="Normal Power Loom", rpm="140")
    page.form.field("preview_quality").editor.setCurrentIndex(0)
    assert page.form.field("max_m_hour").editor.text() == "3.14"
    assert page.form.field("expected_m_day").editor.text() == "60.2"
    page.save()
    assert (cells(page)["Status"], cells(page)["RPM"]) == ("Idle", "140")


def test_employees_hide_pay_from_a_manager(qtbot, conn):
    page = open_page(qtbot, conn, "masters.employees", "accountant")
    fill(page, name="Akram", job="Weaver", pay_type="Salary", rate="0.12", joining_date=date(2026, 12, 1))
    page.save()
    assert cells(page)["Monthly Salary"] == "0.12" and cells(page)["Current Balance"] == "0.00"
    manager = open_page(qtbot, conn, "masters.employees", "manager")
    assert not {"Monthly Salary", "Current Balance"} & set(cells_headers(manager))
    assert "rate" not in manager.form.values() and not manager.form_box.isVisible()


def test_a_new_weaver_appears_in_the_loom_screen(qtbot, conn):
    window = MainWindow(conn, OWNER)
    qtbot.addWidget(window)
    window.show()
    window.open_page("masters.employees")
    employees = window.page("masters.employees")
    fill(employees, name="Akram", job="Weaver", pay_type="Salary")
    employees.save()
    window.open_page("masters.looms")
    assert window.page("masters.looms").form.field("weavers").labels("Morning") == ["Akram"]


def test_expense_heads_add_and_deactivate(qtbot, conn):
    page = open_page(qtbot, conn, "masters.expense_heads")
    assert page.model.rowCount() == 18
    fill(page, name="Security", cost_group="Fixed", include_in_cost=False)
    page.save()
    rid = next(h["id"] for h in page.service.list_page(limit=50) if h["name"] == "Security")
    page.load(rid)
    assert page.form.field("include_in_cost").value() is False
    page.toggle_active()
    assert page.service.get(rid)["active"] == 0


def test_an_account_shows_its_current_balance(qtbot, conn):
    page = open_page(qtbot, conn, "masters.accounts")
    fill(page, name="Meezan", type="Bank", opening_balance="550,000", opening_date=date(2026, 12, 1))
    page.save()
    assert cells(page)["Current Balance"] == "550,000.00" and cells(page)["Sync"] == "pending"


@pytest.mark.parametrize("key", ["masters.parties", "masters.qualities", "masters.looms"])
def test_a_viewer_gets_no_form(qtbot, conn, key):
    page = open_page(qtbot, conn, key, "viewer")
    assert not page.form_box.isVisible()


@pytest.mark.parametrize("key", ["masters.expense_heads", "masters.accounts", "masters.employees"])
def test_an_accountant_gets_the_form(qtbot, conn, key):
    assert open_page(qtbot, conn, key, "accountant").form_box.isVisible()
