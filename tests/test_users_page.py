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

    def call_rpc(self, rpc, params):
        if self.offline:
            raise TransientError("cannot reach server")
        self.calls.append((rpc, params))
        if rpc == "sf_admin_list_users":
            return {"status": "ok", "users": [dict(u) for u in self.users], "roles": ROLES}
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
