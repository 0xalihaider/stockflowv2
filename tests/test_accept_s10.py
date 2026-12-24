"""Acceptance tests of Phase 10, the Dashboard (ROADMAP P10-01 to P10-13)."""

import time
from datetime import date

import pytest
from ops_support import OWNER
from test_accept_op import on
from test_accept_s7 import client_than  # noqa: F401
from test_accept_s8 import ACCOUNTANT, DAY, MANAGER, Books, expense, move
from test_operation_pages import window

from stockflow.domain.session import Session
from stockflow.services import books as ledger
from stockflow.services import dashboard
from stockflow.services.ops import DocumentService
from stockflow.services.settings_service import SettingsService
from stockflow.ui.pages.dashboard import DashboardPage

VIEWER = Session.builtin("viewer", "v1")
TODAY = date(2026, 12, 24)


@pytest.fixture
def b(conn):
    return Books(conn)


def cards(b, session=OWNER, today=TODAY):
    return {c.key: c for c in dashboard.cards(b.conn, session, today)}


def total(card):
    return sum(r["amount"] for r in card.rows)


def business(b):
    """A bill, a sale of each cloth kind, a part receipt by cheque, an expense and a doffed than."""
    b.bill("5000")
    sale = b.sell(b.item("grey", b.than), b.item("packed", b.packed, "10", "950"))  # 189,500
    b.receipt("50000", mode="Cheque", cheque_no="CH-1", cheque_date=DAY)
    b.receipt("9500")
    expense(b, "100")
    b.chain_to_loom()
    b.production(date=date(2026, 12, 10))
    b.save("doffing", {"date": date(2026, 12, 11), "loom_id": b.loom, "meters": "100", "grade": "A",
                       "weight_kg": "20", "weaver_id": b.weaver})  # fmt: skip
    return sale


def test_p1001_p1002_the_money_cards_equal_the_books(b):
    business(b)
    c = cards(b)
    assert total(c["they_owe"]) == b.balance() == 130000
    assert total(c["we_owe"]) == -(b.balance(b.packing) + b.balance(b.supplier) + b.balance(b.sizer))
    assert total(c["cash_in_hand"]) == ledger.account_balance(b.conn, b.cash) == 900
    assert total(c["bank_balance"]) == ledger.account_balance(b.conn, b.account) == 559500
    assert total(c["pending_cheques"]) == 50000 and c["over_limit"].value == "0"
    assert [r["bill_no"][:3] for r in c["due_this_week"].rows] and all(
        r["amount"] > 0 for r in c["due_this_week"].rows)  # fmt: skip
    on(b.conn, "credit_limits", False)
    assert "over_limit" not in cards(b)


def test_p1003_sales_by_type_less_returns_and_meters(b):
    sale = business(b)
    b.gatepass(f"{sale}|*")
    b.save("sales_return", {"date": DAY, "return_reason": "Wrong item",
                            "lines": [{"item": f"{sale}|grey|{b.than}", "quantity": "100"}]})  # fmt: skip
    c = cards(b)
    assert {r["type"]: r["amount"] for r in c["sales_month"].rows} == {"Grey": 160000, "Printed": 0, "Packed": 9500}
    assert total(c["meters_month"]) == 100
    next_month = cards(b, today=date(2027, 1, 1))
    assert total(next_month["meters_month"]) == 0 and total(next_month["sales_month"]) == 0


def test_p1004_the_floor_counts(b):
    business(b)
    c = cards(b)
    assert c["pending_boras"].value == "3" and c["pending_sizings"].value == "0"  # OY-1, T-031's return, B-032
    assert sum(int(x.split(": ")[1]) for x in c["looms"].value.split("\n")) == 1
    assert c["unsold"].value == "0"
    old = cards(b, today=date(2027, 2, 1))["unsold"]
    assert {r["stage"] for r in old.rows} == {"Grey", "Packed", "Fent"}, old.value


def test_p1007_cards_by_role_and_every_card_opens(qtbot, b):
    business(b)
    assert "cost_per_meter" in cards(b) and "cost_per_meter" not in cards(b, MANAGER)
    for session in (OWNER, MANAGER, ACCOUNTANT, VIEWER):
        page = DashboardPage(b.conn, session)
        qtbot.addWidget(page)
        start = time.perf_counter()
        page.reload()
        assert time.perf_counter() - start < 2
        for key in page.cards:
            page.open_card(key)
            assert page.list_view is not None


def test_p1008_p1009_cost_and_expenses(b):
    business(b)
    c = cards(b)
    assert c["cost_per_meter"].value.startswith("Rs ") and c["cost_per_meter"].rows
    assert total(c["expenses_month"]) == 5000 + 100 + 12  # bill, expense, weaving earnings
    assert "expenses_month" not in cards(b, MANAGER)


def test_p1010_where_is_and_the_processing_switch(b):
    business(b)
    where = {(r["stage"], r["unit"]): r["amount"] for r in cards(b)["where_is"].rows}
    assert where["Grey in factory", "m"] == 1000 and where["Packed", "pcs"] == 90
    assert (where["Sold awaiting dispatch", "m"], where["Sold awaiting dispatch", "pcs"]) == (900, 10)
    assert cards(b)["too_long"].value == "0"


def test_p1011_workers(b):
    business(b)
    b.save("advance", {"date": DAY, "employee_id": b.weaver, "amount": "20", "paid_from": b.cash})
    c = cards(b)
    assert (total(c["advances_out"]), total(c["owed_workers"])) == (8, 0)
    assert not {"owed_workers", "advances_out"} & set(cards(b, MANAGER))


def test_p1012_awaiting_dispatch_and_pending_exits(b):
    sale = business(b)
    assert cards(b)["awaiting_dispatch"].value.startswith("1") and "pending_exits" not in cards(b)
    SettingsService(b.conn, OWNER).set("dashboard_pending_exits", True)
    gp = b.gatepass(f"{sale}|*")
    c = cards(b)
    assert c["awaiting_dispatch"].value == "0" and c["pending_exits"].value == "1"
    b.left(gp)
    assert cards(b)["pending_exits"].value == "0"
    on(b.conn, "dispatch_gatepass", False)
    assert not {"awaiting_dispatch", "pending_exits"} & set(cards(b))


def test_p1013_alerts_and_approvals_are_the_owners(b):
    expense(b, "60000", DocumentService(b.conn, MANAGER))
    c = cards(b)
    assert c["approvals"].value == "1" and c["integrity_alerts"].value == "Not run yet"
    assert not {"approvals", "integrity_alerts"} & set(cards(b, MANAGER))


def test_p1007_the_app_opens_on_it(qtbot, b):
    win = window(qtbot, b.conn)
    win.show()
    win.open_page("dashboard")
    assert win.page("dashboard").cards


_ = move


def test_p1010_the_cloth_cards_go_when_processing_is_off(conn):
    b = Books(conn)
    conn.execute("DELETE FROM stock_movement WHERE 0")
    from stockflow.services.feature_service import apply_server_row

    apply_server_row(conn, {"key": "processing", "enabled": False, "version": 99})
    assert not {"where_is", "too_long"} & set(cards(b))


def test_p1007_every_row_opens_its_detail_view(conn):
    from stockflow.services.detail_service import detail

    b = Books(conn)
    sale = business(b)
    b.gatepass(f"{sale}|*")
    b.save("advance", {"date": DAY, "employee_id": b.weaver, "amount": "20", "paid_from": b.cash})
    broken = []
    for card in cards(b).values():
        for ref in {r["ref"] for r in card.rows if r.get("ref")}:
            try:
                detail(b.conn, OWNER, ref)
            except Exception as exc:  # noqa: BLE001
                broken.append((card.key, ref.kind, str(exc)))
    assert not broken, broken
