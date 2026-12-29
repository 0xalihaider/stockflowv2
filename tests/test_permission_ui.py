"""Menus, forms and columns follow the loaded permissions (PERM-01, PERM-09)."""

import pytest

from stockflow.domain import permissions as perms
from stockflow.domain.menu import MENU
from stockflow.domain.session import Session
from stockflow.services.feature_service import menu_on
from stockflow.ui.columns import visible_columns
from stockflow.ui.main_window import MainWindow

GUARD = Session(
    "g1",
    "Guard",
    "guard",
    perms.Permissions.of(
        [(f"sales.{d}", a) for d in ("dispatch_gatepass", "gatepass_register") for a in ("view", "add")]
    ),
)


def visible(window):
    """{module label: [sub-menu labels]} as shown in the tree."""
    tree = window.nav
    out = {}
    for i in range(tree.topLevelItemCount()):
        top = tree.topLevelItem(i)
        out[top.text(0)] = [top.child(j).text(0) for j in range(top.childCount())]
    return out


@pytest.mark.parametrize("session", [*(Session.builtin(r, "u") for r in perms.ROLES), GUARD], ids=lambda s: s.role)
def test_only_permitted_menus_are_visible(qtbot, conn, session):
    window = MainWindow(conn, session)
    qtbot.addWidget(window)
    expected = {}
    for module in MENU:
        subs = [s.label for s in module.subs if session.permissions.can(s.key) and menu_on(conn, s.key)]
        if subs or (not module.subs and session.permissions.can(module.key)):
            expected[module.label] = subs
    assert visible(window) == expected


def test_what_each_role_does_not_see(qtbot, conn):
    seen = {}
    for role in perms.ROLES:
        window = MainWindow(conn, Session.builtin(role, "u"))
        qtbot.addWidget(window)
        seen[role] = visible(window)
    assert "Users" in seen["owner"]["Admin"]
    assert "Admin" not in seen["manager"] and "Admin" not in seen["viewer"]
    assert seen["accountant"]["Admin"] == ["Audit Log", "Integrity Check"]
    assert "Cash and Bank Book" not in seen["manager"]["Finance"]
    assert "Make Payment" not in seen["viewer"]["Finance"]
    assert "Employees" not in seen["viewer"].get("Workers and Payroll", [])
    guard = MainWindow(conn, GUARD)
    qtbot.addWidget(guard)
    assert visible(guard) == {"Sales": ["Dispatch Gatepass", "Gatepass Register"]}
    assert guard.current_key() == "sales.dispatch_gatepass"


def test_a_role_with_nothing_still_opens(qtbot, conn):
    window = MainWindow(conn, Session("n", "Nobody", "nobody", perms.NOTHING))
    qtbot.addWidget(window)
    assert visible(window) == {} and window.current_key() == ""


@pytest.mark.parametrize(("role", "can_add"), [("owner", True), ("manager", True), ("viewer", False)])
def test_the_new_party_form_follows_add_permission(qtbot, conn, role, can_add):
    window = MainWindow(conn, Session.builtin(role, "u"))
    qtbot.addWidget(window)
    window.show()
    window.open_page("masters.parties")
    assert window.page("masters.parties").form_box.isVisible() == can_add


def test_cost_salary_and_pay_rate_columns_need_their_flag():
    columns = [("name", "Name"), ("cost", "Cost", "cost"), ("pay", "Salary", "salary"), ("rate", "Rate", "pay_rate")]

    def keys(role):
        return [c[0] for c in visible_columns(columns, perms.builtin(role))]

    assert keys("owner") == keys("accountant") == ["name", "cost", "pay", "rate"]
    assert keys("manager") == keys("viewer") == ["name"]
