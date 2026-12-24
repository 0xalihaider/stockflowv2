"""Waste Sale behind the legacy switch (P6R-19; BR-42, BR-43, ADR-0004 §3).

Off (v3, the default): no new or edited WS-. Saved ones open, print and cancel. On: the v2 behaviour.
"""

from datetime import date

import pytest
from ops_support import OWNER, World, legacy_waste_sale, party
from test_reconciliation import movement

from stockflow.domain.errors import ValidationError
from stockflow.services import books
from stockflow.services.ops import queries
from stockflow.services.reconciliation import reconcile
from stockflow.ui.main_window import MainWindow


@pytest.fixture
def w(conn):
    world = World(conn)
    movement(conn, "w-1", "23", place="waste", unit="lbs", waste_source="bana", lot_id=None,
             source_type="production")  # fmt: skip
    return world


def buyer(w):
    return party(w.conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)


def sale(w, **over):
    data = {"date": date(2026, 12, 20), "weight": "10", "rate": "40"} | over
    data["party_id"] = data.get("party_id") or buyer(w)
    return w.save("waste_sale", data)


def count(w, table):
    return w.conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_br42_switch_off_by_default_refuses_a_new_waste_sale(w):
    who = buyer(w)
    before = [count(w, t) for t in ("document", "outbox", "stock_movement", "gatepass")]
    with pytest.raises(ValidationError, match="Waste Sale is switched off"):
        sale(w, party_id=who)
    assert [count(w, t) for t in ("document", "outbox", "stock_movement", "gatepass")] == before


def test_br42_an_old_waste_sale_stays_readable_and_cancels_to_zero(w):
    legacy_waste_sale(w.conn)
    doc = sale(w, received_now="100", received_into=w.account)
    cash = books.account_balance(w.conn, w.account)
    legacy_waste_sale(w.conn, False, 3)
    assert w.svc.get(doc)["data"]["amount"] == "400"
    assert [r["id"] for r in w.svc.entries("waste_sale")] == [doc]
    slip = queries.waste_slip(w.conn, w.svc.session, doc)
    assert (slip["doc_no"], slip["weight"], slip["rate"], slip["amount"]) == ("WS-001", "10", "40", "400")
    with pytest.raises(ValidationError, match="switched off"):
        w.save("waste_sale", w.svc.get(doc)["data"] | {"weight": "5"}, doc_id=doc, reason="fix")
    w.svc.cancel(doc, "entered in error")
    assert w.stock("waste") == 23
    assert books.party_balance(w.conn, buyer(w)) == 0
    assert books.account_balance(w.conn, w.account) == cash - 100
    assert queries.waste_slip(w.conn, w.svc.session, doc) is None
    assert reconcile(w.conn) == []


def test_br42_switch_on_restores_waste_sale(w):
    legacy_waste_sale(w.conn, False, 2)
    with pytest.raises(ValidationError, match="switched off"):
        sale(w)
    legacy_waste_sale(w.conn, True, 3)
    assert w.svc.get(sale(w))["doc_no"] == "WS-001"


def waste_tabs(qtbot, conn):
    window = MainWindow(conn, OWNER)
    qtbot.addWidget(window)
    window.open_page("inventory.waste")
    tabs = window.page("inventory.waste")
    return window, {tabs.tabText(n): tabs.widget(n) for n in range(tabs.count())}


def test_the_tab_is_absent_when_off_and_nothing_was_saved(qtbot, w):
    _, pages = waste_tabs(qtbot, w.conn)
    assert list(pages) == ["Waste Stock", "Disposal"]


def test_saved_waste_sales_open_print_and_cancel_on_screen_when_off(qtbot, w, tmp_path):
    legacy_waste_sale(w.conn)
    doc = sale(w)
    legacy_waste_sale(w.conn, False, 3)
    _, pages = waste_tabs(qtbot, w.conn)
    page = pages["Waste Sale"]
    assert page.save_btn.isHidden() and page.new_btn.isHidden() and page.print_btn.isHidden()
    page.load(doc)
    assert page.save_btn.isHidden() and not page.cancel_btn.isHidden() and not page.print_btn.isHidden()
    pdf = tmp_path / "ws.pdf"
    page.print_slip(pdf)
    assert pdf.read_bytes().startswith(b"%PDF")
    page.form.field("reason").set_value("entered in error")
    page.cancel_entry()
    assert w.stock("waste") == 23


def test_switch_on_shows_the_full_screen(qtbot, w):
    legacy_waste_sale(w.conn)
    _, pages = waste_tabs(qtbot, w.conn)
    assert not pages["Waste Sale"].save_btn.isHidden() and not pages["Waste Sale"].new_btn.isHidden()
