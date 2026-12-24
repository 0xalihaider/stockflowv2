"""Admin > Roles and Permissions (PRD Part 14 §10.2) and the first-run choice of the "(setting)" cells."""

import pytest
from PySide6.QtCore import Qt

from stockflow.domain import permissions as perms
from stockflow.domain.session import Session
from stockflow.services import permission_service
from stockflow.services.auth_service import AuthService
from stockflow.ui.controller import Controller
from stockflow.ui.main_window import MainWindow
from stockflow.ui.setup_dialog import QUESTIONS, SetupDialog

_windows = []


class FakeRoleServer:
    def __init__(self):
        self.roles = {r: self._role(r, r.title(), True, perms.builtin(r)) for r in perms.ROLES}
        self.saved = []
        self.setup_done = False

    @staticmethod
    def _role(key, name, built_in, p):
        return {
            "role": key,
            "name": name,
            "built_in": built_in,
            "permissions": [
                {
                    "sub_menu": k,
                    **{f"can_{a}": p.can(k, a) for a in perms.ACTIONS},
                    "is_setting": built_in and perms.is_setting_cell(key, k),
                }
                for k in perms.ALL_KEYS
            ],
            "flags": {f: p.has_flag(f) for f in perms.FLAGS},
        }

    def call_rpc(self, rpc, params, *, as_user=None):
        if rpc == "sf_admin_list_roles":
            return {"status": "ok", "roles": list(self.roles.values())}
        if rpc == "sf_admin_copy_role":
            key = params["p_name"].lower().replace(" ", "_")
            source = self.roles[params["p_from"]]
            self.roles[key] = {**source, "role": key, "name": params["p_name"], "built_in": False}
            return {"status": "applied", "role": key}
        if rpc == "sf_admin_set_permissions":
            if not params["p_reason"]:
                return {"status": "rejected", "reason": "a reason is required"}
            self.saved.append(params)
            return {"status": "applied"}
        if rpc == "sf_admin_setup_state":
            return {"status": "ok", "done": self.setup_done}
        if rpc == "sf_admin_finish_setup":
            self.setup_done = True
            return {"status": "applied"}
        raise AssertionError(rpc)


def roles_page(qtbot, conn, server):
    window = MainWindow(conn, Session.builtin("owner", "u1"), gateway=server)
    qtbot.addWidget(window)
    _windows.append(window)
    window.show()
    window.open_page("admin.roles")
    page = window.page("admin.roles")
    qtbot.waitUntil(lambda: page.roles.count() >= 4, timeout=30_000)
    return page


def box(page, key, action):
    return page.grid.item(page.keys.index(key), 1 + perms.ACTIONS.index(action))


def test_copy_a_role_and_save_only_the_changed_ticks(qtbot, conn):
    server = FakeRoleServer()
    page = roles_page(qtbot, conn, server)
    page.roles.setCurrentIndex(page.roles.findData("viewer"))
    page.new_name.setText("Gate Guard")
    page.copy_btn.click()
    qtbot.waitUntil(lambda: page.roles.currentData() == "gate_guard", timeout=30_000)
    box(page, "sales.dispatch_gatepass", "add").setCheckState(Qt.CheckState.Checked)
    page.flags["view_salaries"].setChecked(True)
    page.reason.setText("guard adds gatepasses")
    page.save_btn.click()
    qtbot.waitUntil(lambda: bool(server.saved), timeout=30_000)
    sent = server.saved[0]
    assert sent["p_role"] == "gate_guard" and sent["p_flags"] == {"view_salaries": True}
    assert sent["p_rows"] == [
        {
            "sub_menu": "sales.dispatch_gatepass",
            "can_view": True,
            "can_add": True,
            "can_edit": False,
            "can_cancel": False,
        }
    ]


def test_owner_role_is_locked_and_setting_cells_are_marked(qtbot, conn):
    page = roles_page(qtbot, conn, FakeRoleServer())
    page.roles.setCurrentIndex(page.roles.findData("owner"))
    assert not page.save_btn.isEnabled()
    page.roles.setCurrentIndex(page.roles.findData("manager"))
    assert page.save_btn.isEnabled()
    row = page.keys.index("finance.make_payment")
    assert "(setting)" in page.grid.item(row, 0).text()
    assert box(page, "finance.make_payment", "add").checkState() == Qt.CheckState.Unchecked


def test_v3_rows_setting_cells_and_nine_flags_are_shown(qtbot, conn):
    page = roles_page(qtbot, conn, FakeRoleServer())
    page.roles.setCurrentIndex(page.roles.findData("manager"))
    labels = {key: page.grid.item(row, 0).text() for row, key in enumerate(page.keys)}
    assert page.grid.rowCount() == len(perms.ALL_KEYS)
    assert labels["processing.process_issue"] == "Processing > Send for Processing"
    assert labels["sales.dispatch_gatepass"] == "Sales > Dispatch Gatepass"
    assert labels["payroll.pay_worker"] == "Workers and Payroll > Pay Worker (setting)"
    assert labels["dashboard.money_cards"].endswith("(setting)")
    assert labels["reports.finance"].endswith("(setting)")
    assert tuple(page.flags) == perms.FLAGS and len(page.flags) == 9
    assert all(check.isVisibleTo(page) for check in page.flags.values())
    page.roles.setCurrentIndex(page.roles.findData("owner"))
    assert all(check.isChecked() for check in page.flags.values())


def test_copy_a_role_and_tick_v3_rows_and_a_new_flag(qtbot, conn):
    server = FakeRoleServer()
    page = roles_page(qtbot, conn, server)
    page.roles.setCurrentIndex(page.roles.findData("viewer"))
    page.new_name.setText("Floor Lead")
    page.copy_btn.click()
    qtbot.waitUntil(lambda: page.roles.currentData() == "floor_lead", timeout=30_000)
    for key in ("processing.process_issue", "payroll.pay_worker", "sales.dispatch_gatepass"):
        box(page, key, "add").setCheckState(Qt.CheckState.Checked)
    page.flags["approve_advance"].setChecked(True)
    page.reason.setText("floor lead duties")
    page.save_btn.click()
    qtbot.waitUntil(lambda: bool(server.saved), timeout=30_000)
    sent = server.saved[0]
    assert sent["p_role"] == "floor_lead" and sent["p_reason"] == "floor lead duties"
    assert sent["p_flags"] == {"approve_advance": True}
    assert {r["sub_menu"]: r["can_add"] for r in sent["p_rows"]} == {
        "processing.process_issue": True,
        "payroll.pay_worker": True,
        "sales.dispatch_gatepass": True,
    }


@pytest.mark.parametrize("role", ["manager", "accountant", "viewer"])
def test_only_the_owner_has_the_roles_page(qtbot, conn, role):
    window = MainWindow(conn, Session.builtin(role, "u1"), gateway=FakeRoleServer())
    qtbot.addWidget(window)
    assert not Session.builtin(role, "u1").permissions.can("admin.roles")
    with pytest.raises(KeyError):  # not in the menu, so it cannot be opened
        window.open_page("admin.roles")


def test_first_run_choices_start_off_and_save_what_the_owner_ticks(qtbot, conn):
    server = FakeRoleServer()
    dialog = SetupDialog(server)
    qtbot.addWidget(dialog)
    assert len(dialog.boxes) == len(QUESTIONS) and not any(b.isChecked() for b in dialog.boxes)
    dialog.boxes[0].setChecked(True)  # Manager may record payments and receipts (OQ-04)
    dialog.save_btn.click()
    qtbot.waitUntil(lambda: server.setup_done, timeout=30_000)
    assert [s["p_role"] for s in server.saved] == ["manager"]
    assert {r["sub_menu"]: (r["can_view"], r["can_add"]) for r in server.saved[0]["p_rows"]} == {
        "finance.make_payment": (True, True),
        "finance.receive_payment": (True, True),
    }


def test_every_setting_cell_of_the_prd_table_has_a_question():
    asked = {(role, key) for _, role, keys, _ in QUESTIONS for key in keys}
    marked = {(r, k) for r in perms.ROLES for k in perms.ALL_KEYS if perms.is_setting_cell(r, k)}
    assert asked == marked


def test_the_owner_is_asked_once_after_signing_in(qtbot, db_path, conn):
    from test_auth_service import FakeAuth

    server = FakeRoleServer()

    class OwnerServer(FakeAuth):
        def call_rpc(self, rpc, params, *, as_user=None):
            if rpc.startswith("sf_admin_"):
                return server.call_rpc(rpc, params, as_user=as_user)
            return super().call_rpc(rpc, params, as_user=as_user)

    auth = AuthService(db_path, OwnerServer())
    controller = Controller(conn, auth, sync=None)
    qtbot.addWidget(controller.dialog)
    session = auth.sign_in("owner@x.pk", "pw")
    controller.open_main(session)
    qtbot.addWidget(controller.window)
    qtbot.waitUntil(lambda: controller.setup_dialog is not None and controller.setup_dialog.isVisible(), timeout=30_000)
    assert permission_service.load_session(conn, "u1") is not None
