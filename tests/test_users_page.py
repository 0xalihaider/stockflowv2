"""Admin > Users (PRD Part 12 §9.1): online only, Owner only."""

from stockflow.domain.session import Session
from stockflow.sync.engine import TransientError
from stockflow.ui.main_window import MainWindow

USERS = [
    {"user_id": "u1", "user_name": "ali", "full_name": "Ali", "email": "ali@x.pk", "phone": None,
     "role": "owner", "active": True, "last_login_at": "2026-12-17T09:02:00+05:00"},
    {"user_id": "u2", "user_name": "imran", "full_name": "Imran", "email": "imran@x.pk", "phone": None,
     "role": "manager", "active": True, "last_login_at": None},
]  # fmt: skip
ROLES = [{"role": r, "name": r.title()} for r in ("owner", "manager", "accountant", "viewer")]


class FakeAdmin:
    def __init__(self):
        self.users = [dict(u) for u in USERS]
        self.offline = False
        self.calls = []
        self.functions = []

    def call_function(self, name, body):
        if self.offline:
            raise TransientError("cannot reach server")
        self.functions.append((name, body))
        if body["action"] == "create":
            if body["email"] == "taken@x.pk":
                return {"status": "rejected", "reason": "email already registered"}
            self.users.append(
                {**USERS[1], "user_id": "u3", "full_name": body["full_name"], "role": body["role"],
                 "user_name": body["user_name"], "email": body["email"]}
            )  # fmt: skip
        return {"status": "applied"}

    def call_rpc(self, rpc, params, *, as_user=None):
        if self.offline:
            raise TransientError("cannot reach server")
        self.calls.append((rpc, params))
        if rpc == "sf_admin_list_users":
            return {"status": "ok", "users": [dict(u) for u in self.users], "roles": ROLES}
        if rpc == "sf_admin_link_user":
            return {"status": "applied"}
        if params["p_reason"] == "":
            return {"status": "rejected", "reason": "a reason is required"}
        user = next(u for u in self.users if u["user_id"] == params["p_user_id"])
        if rpc == "sf_admin_set_user_role":
            user["role"] = params["p_role"]
        else:
            user["active"] = params["p_active"]
        return {"status": "applied"}


_windows = []  # a page lives only as long as its window


def users_page(qtbot, conn, gateway):
    window = MainWindow(conn, Session.builtin("owner", "u1"), gateway=gateway)
    qtbot.addWidget(window)
    _windows.append(window)
    window.show()
    window.open_page("admin.users")
    return window.page("admin.users")


def cell(page, row, key):
    column = [c[0] for c in page.COLUMNS].index(key)
    return page.model.index(row, column).data()


def test_owner_lists_changes_role_and_deactivates(qtbot, conn):
    gateway = FakeAdmin()
    page = users_page(qtbot, conn, gateway)
    qtbot.waitUntil(lambda: page.model.rowCount() == 2)
    assert (cell(page, 1, "full_name"), cell(page, 1, "role"), cell(page, 1, "active")) == ("Imran", "Manager", "Yes")

    page.table.selectRow(1)
    page.role.setCurrentIndex(page.role.findData("accountant"))
    page.reason.setText("does the books now")
    page.role_btn.click()
    qtbot.waitUntil(lambda: page.model.rowCount() == 2 and cell(page, 1, "role") == "Accountant")

    page.table.selectRow(1)
    assert page.active_btn.text() == "Deactivate"
    page.reason.setText("left the factory")
    page.active_btn.click()
    qtbot.waitUntil(lambda: page.model.rowCount() == 2 and cell(page, 1, "active") == "No")
    assert gateway.calls[-2] == (
        "sf_admin_set_user_active",
        {"p_user_id": "u2", "p_active": False, "p_reason": "left the factory"},
    )


def test_a_refusal_is_shown_and_offline_says_so(qtbot, conn):
    gateway = FakeAdmin()
    page = users_page(qtbot, conn, gateway)
    qtbot.waitUntil(lambda: page.model.rowCount() == 2)
    page.table.selectRow(1)
    page.active_btn.click()
    qtbot.waitUntil(lambda: "reason" in page.message.text())

    gateway.offline = True
    page.refresh()
    qtbot.waitUntil(lambda: "internet" in page.message.text())


def test_without_a_server_the_page_is_disabled(qtbot, conn):
    page = users_page(qtbot, conn, None)
    assert "internet" in page.message.text() and not page.role_btn.isEnabled()


def test_hidden_for_other_roles(qtbot, conn):
    for role in ("manager", "accountant", "viewer"):
        window = MainWindow(conn, Session.builtin(role, "u9"), gateway=FakeAdmin())
        qtbot.addWidget(window)
        assert "admin.users" not in window._pages


def fill_new_user(page, email="new@x.pk", password="temp-pass"):
    page.new_email.setText(email)
    page.new_full_name.setText("New Person")
    page.new_user_name.setText("newperson")
    page.new_phone.setText("0300-1234567")
    page.new_role.setCurrentIndex(page.new_role.findData("manager"))
    page.new_password.setText(password)


def test_owner_adds_a_user(qtbot, conn):
    gateway = FakeAdmin()
    page = users_page(qtbot, conn, gateway)
    qtbot.waitUntil(lambda: page.model.rowCount() == 2)
    fill_new_user(page)
    page.add_btn.click()
    qtbot.waitUntil(lambda: page.model.rowCount() == 3)
    assert gateway.functions == [
        ("admin-users", {"action": "create", "email": "new@x.pk", "password": "temp-pass", "full_name": "New Person",
                         "user_name": "newperson", "phone": "0300-1234567", "role": "manager"})
    ]  # fmt: skip
    assert page.new_password.text() == "" and page.new_email.text() == ""


def test_a_refused_new_user_keeps_the_typed_fields(qtbot, conn):
    page = users_page(qtbot, conn, FakeAdmin())
    qtbot.waitUntil(lambda: page.model.rowCount() == 2)
    fill_new_user(page, email="taken@x.pk")
    page.add_btn.click()
    qtbot.waitUntil(lambda: "already registered" in page.message.text())
    assert page.new_email.text() == "taken@x.pk"


def test_owner_links_a_sign_in_made_in_the_dashboard(qtbot, conn):
    gateway = FakeAdmin()
    page = users_page(qtbot, conn, gateway)
    qtbot.waitUntil(lambda: page.model.rowCount() == 2)
    fill_new_user(page, password="")
    page.existing.setChecked(True)
    assert not page.new_password.isEnabled()
    page.add_btn.click()
    qtbot.waitUntil(lambda: any(rpc == "sf_admin_link_user" for rpc, _ in gateway.calls))
    assert gateway.functions == []


def test_owner_resets_a_password(qtbot, conn):
    gateway = FakeAdmin()
    page = users_page(qtbot, conn, gateway)
    qtbot.waitUntil(lambda: page.model.rowCount() == 2)
    page.table.selectRow(1)
    page.reset_password.setText("temp-pass-2")
    page.reason.setText("forgot it")
    page.reset_btn.click()
    qtbot.waitUntil(lambda: bool(gateway.functions))
    assert gateway.functions == [
        ("admin-users", {"action": "reset_password", "user_id": "u2", "password": "temp-pass-2", "reason": "forgot it"})
    ]
    qtbot.waitUntil(lambda: page.reset_password.text() == "")


def test_add_and_reset_are_disabled_offline(qtbot, conn):
    gateway = FakeAdmin()
    gateway.offline = True
    page = users_page(qtbot, conn, gateway)
    qtbot.waitUntil(lambda: "internet" in page.message.text())
    assert not page.add_btn.isEnabled() and not page.reset_btn.isEnabled()
    nothing = users_page(qtbot, conn, None)
    assert not nothing.add_btn.isEnabled() and not nothing.reset_btn.isEnabled()
