"""Field Visibility page (PF-07; PRD Part 14 §10.3, Part 4 §4.2; PERM-13, PERM-14, PERM-16, CC-68)."""

from dataclasses import replace

import pytest
from PySide6.QtWidgets import QLabel, QLineEdit, QMessageBox

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.fields import FIELDS, refusal
from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.field_service import FieldService, effective
from stockflow.services.settings_service import read
from stockflow.services.user_admin_service import RoleAdminService, UserAdminService
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.field_visibility import FieldVisibilityPage
from stockflow.ui.pages.master_page import MasterPage

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

OWNER = Session.builtin("owner", "u1")
MANAGER = Session.builtin("manager", "u2")
MANAGER2 = Session.builtin("manager", "u9")


@pytest.fixture(autouse=True)
def boxes(monkeypatch):
    """No modal dialog may open."""
    seen: list[str] = []
    monkeypatch.setattr(QMessageBox, "warning", lambda parent, title, text: seen.append(text))
    return seen


@pytest.fixture
def users(conn):
    for user_id, name, role in (("u1", "Boss", "owner"), ("u2", "Ali", "manager"), ("u9", "Bilal", "manager")):
        conn.execute(
            "INSERT INTO session_profile (user_id, full_name, role, must_change_password, synced_at) "
            "VALUES (?,?,?,0,'2026-12-22T00:00:00Z')",
            (user_id, name, role),
        )


@pytest.fixture
def page(qtbot, conn, users):
    p = FieldVisibilityPage(conn, OWNER)
    qtbot.addWidget(p)
    return p


def pick(combo, data):
    index = combo.findData(data)
    assert index >= 0, data
    combo.setCurrentIndex(index)


def rules(conn):
    return {r["id"]: r["level"] for r in conn.execute("SELECT id, level FROM field_rule WHERE level IS NOT NULL")}


def queued(conn):
    return conn.execute("SELECT count(*) FROM outbox WHERE rpc='sf_set_field_rule'").fetchone()[0]


def test_owner_hides_a_field_for_manager_and_it_is_hidden_on_their_screen_cc68(qtbot, conn, page):
    pick(page.screen_box, "loom")
    pick(page.role, "manager")
    page.radio("rpm", "hidden").click()
    assert rules(conn) == {}  # nothing until Save
    page.save_btn.click()
    assert rules(conn) == {"loom.rpm|role:manager": "hidden"}
    assert queued(conn) == 1
    assert conn.execute("SELECT count(*) FROM audit_log WHERE action='Field visibility change'").fetchone()[0] == 1
    assert not effective(conn, MANAGER, "loom.rpm").visible
    assert effective(conn, Session.builtin("accountant", "u3"), "loom.rpm").editable
    assert effective(conn, OWNER, "loom.rpm").editable
    for session, shown in ((MANAGER, False), (OWNER, True)):
        master = MasterPage(conn, session, masters.MASTERS["loom"])
        qtbot.addWidget(master)
        assert ("rpm" in [name for name, _ in master._columns()]) is shown


def test_owner_hides_a_field_for_one_user_only_cc68(conn, page):
    pick(page.screen_box, "loom")
    pick(page.user, "u9")
    assert page.role.currentData() == "manager" and not page.role.isEnabled()
    page.radio("hall", "hidden").click()
    page.save_btn.click()
    assert rules(conn) == {"loom.hall|user:u9": "hidden"}
    assert not effective(conn, MANAGER2, "loom.hall").visible
    assert effective(conn, MANAGER, "loom.hall").editable


def test_a_required_field_without_a_default_is_refused_by_page_and_service_cc68(conn, page):
    pick(page.screen_box, "bora_entry")
    pick(page.role, "manager")
    assert not page.radio("party_id", "hidden").isEnabled()
    assert "no safe default" in page.note("party_id")
    page.radio("party_id", "hidden").click()
    page.save_btn.click()
    assert rules(conn) == {} and queued(conn) == 0
    with pytest.raises(ValidationError, match="no safe default"):
        FieldService(conn, OWNER).set("bora_entry.party_id", "hidden", role="manager")
    assert page.radio("credit_days", "hidden").isEnabled()  # it has a default
    assert page.note("credit_days") == "The party's credit days"


@pytest.mark.parametrize("role", ["owner", "manager"])
def test_the_service_refuses_every_hidden_radio_the_page_disables_cc68(conn, page, role):
    pick(page.role, role)
    cost = set(read(conn, "cost_fields"))
    for screen in {key.split(".")[0] for key in FIELDS}:
        pick(page.screen_box, screen)
        for key in [k for k in FIELDS if k.split(".")[0] == screen]:
            name = key.split(".", 1)[1]
            reason = refusal(key, "hidden", for_owner=role == "owner", cost_fields=cost)
            assert page.radio(name, "hidden").isEnabled() is not bool(reason), key
            if reason:
                with pytest.raises(ValidationError):
                    FieldService(conn, OWNER).set(key, "hidden", role=role)


def test_hiding_a_rate_warns_about_the_totals_it_reveals(conn, page):
    pick(page.screen_box, "job_work_delivery")
    pick(page.role, "accountant")
    assert page.warning.text() == ""
    page.radio("rate", "hidden").click()
    assert "Amount" in page.warning.text()
    assert page.radio("amount", "hidden").isChecked()
    page.radio("amount", "view").click()  # the Owner allows the total
    assert "Amount" not in page.warning.text()


def test_reset_and_copy_from_role_change_rules_only_on_save(conn, page):
    service = FieldService(conn, OWNER)
    service.set("loom.rpm", "hidden", role="manager")
    service.set("loom.hall", "view", role="manager")
    pick(page.screen_box, "loom")
    pick(page.role, "viewer")
    pick(page.copy_source, "manager")
    page.copy_btn.click()
    assert page.radio("rpm", "hidden").isChecked() and page.radio("hall", "view").isChecked()
    assert "loom.rpm|role:viewer" not in rules(conn)
    page.save_btn.click()
    assert rules(conn)["loom.rpm|role:viewer"] == "hidden"
    assert rules(conn)["loom.hall|role:viewer"] == "view"
    page.reset_btn.click()
    assert page.radio("rpm", "editable").isChecked()
    page.save_btn.click()
    assert set(rules(conn)) == {"loom.rpm|role:manager", "loom.hall|role:manager"}


def test_copy_to_the_owner_leaves_out_what_cannot_be_hidden_cc68(conn, page):
    FieldService(conn, OWNER).set("employee.rate", "hidden", role="manager")
    pick(page.screen_box, "employee")
    pick(page.role, "owner")
    pick(page.copy_source, "manager")
    page.copy_btn.click()
    assert "cannot be hidden" in page.message.text()
    page.save_btn.click()
    assert "employee.rate|role:owner" not in rules(conn)


def test_preview_shows_the_form_as_the_target_sees_it(qtbot, conn, page):
    pick(page.screen_box, "loom")
    pick(page.role, "manager")
    page.radio("rpm", "hidden").click()
    page.radio("hall", "view").click()
    dialog = page.preview()
    qtbot.addWidget(dialog)
    labels = [w.text() for w in dialog.findChildren(QLabel)]
    boxes = {w.objectName(): w for w in dialog.findChildren(QLineEdit)}
    assert "rpm" not in boxes and len(labels) == len(boxes)
    assert not boxes["hall"].isEnabled() and boxes["loom_no"].isEnabled()


def test_only_the_owner_sees_the_page_and_others_cannot_save_perm16(qtbot, conn, users):
    for session, shown in ((OWNER, True), (MANAGER, False)):
        perms = replace(session.permissions, grants=session.permissions.grants | {("admin.field_visibility", "view")})
        window = MainWindow(conn, replace(session, permissions=perms))
        qtbot.addWidget(window)
        assert ("admin.field_visibility" in window._items) is shown
        if shown:
            assert isinstance(window.page("admin.field_visibility"), FieldVisibilityPage)
    page = FieldVisibilityPage(conn, MANAGER)
    qtbot.addWidget(page)
    assert not page.save_btn.isEnabled()
    with pytest.raises(PermissionDenied):
        FieldService(conn, MANAGER).set("loom.rpm", "hidden", role="viewer")


def test_custom_roles_and_users_known_only_to_the_server_are_offered(qtbot, conn, users):
    class Gateway:
        def call_rpc(self, rpc, params):
            if rpc == "sf_admin_list_roles":
                return {"status": "ok", "roles": [{"role": "gate", "name": "Gate man", "flags": {}}]}
            return {"status": "ok", "users": [{"user_id": "u7", "full_name": "Zed", "role": "gate"}], "roles": []}

    gateway = Gateway()
    page = FieldVisibilityPage(conn, OWNER, roles=RoleAdminService(gateway), users=UserAdminService(gateway))
    qtbot.addWidget(page)
    page.show()
    qtbot.waitUntil(lambda: page.user.findData("u7") >= 0, timeout=30_000)
    assert page.role.findData("gate") >= 0
    pick(page.user, "u7")
    assert page.role.currentData() == "gate"


def test_a_custom_role_of_a_local_user_is_offered_without_the_server(qtbot, conn, users):
    conn.execute(
        "INSERT INTO session_profile (user_id, full_name, role, must_change_password, synced_at) "
        "VALUES ('u7','Zed','gate_guard',0,'2026-12-22T00:00:00Z')"
    )
    conn.execute("INSERT INTO flag_cache (user_id, flag) VALUES ('u7','view_costs_profit')")
    page = FieldVisibilityPage(conn, OWNER)
    qtbot.addWidget(page)
    assert page.role.findData("gate_guard") >= 0
    pick(page.user, "u7")
    assert page.role.currentData() == "gate_guard" and page.role.currentText() == "Gate Guard"
    pick(page.screen_box, "bora_entry")
    assert page.radio("rate_per_10", "editable").isChecked()  # their cached flag, not "no role"
    page.radio("vehicle_no", "hidden").click()
    page.save_btn.click()
    assert rules(conn) == {"bora_entry.vehicle_no|user:u7": "hidden"}
