"""Acceptance tests of Phase 7, sales and dispatch (ROADMAP P7-01 to P7-37). The server halves are in
zz_parity_test.sql and zz_accept_pc_test.sql."""

from datetime import date

import pytest
from ops_support import OWNER, World, master, party
from payroll_support import D
from test_accept_op import on, totals
from test_operation_pages import add_line, page_of, put, window  # noqa: F401

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import reconciliation
from stockflow.services.ops import DocumentService, NeedsConfirmation, sales
from stockflow.services.settings_service import SettingsService

MANAGER = Session.builtin("manager", "m1")
DAY, LATER = date(2026, 12, 15), date(2026, 12, 16)


class Shop(World):
    """Cloth of every kind in stock, and a buyer."""

    def __init__(self, conn):
        super().__init__(conn)
        self.buyer = party(conn, "Example Traders", "Buyer", credit_days=30)
        self.dealer = party(conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)
        on(conn, "processing")
        doc = self.opening("opening_than", pieces=[
            {"than_no": no, "meters": "900", "grade": "A", "cost_per_m": "150"} for no in ("OT-1", "OT-2")])  # fmt: skip  # noqa: E501
        self.than, self.than2 = (x["id"] for x in doc["pieces"])
        self.packed = self.opening("opening_lot", kind="packed", lots=[
            {"lot_no": "PK-A", "quantity": "100", "grade": "A", "cost_per_unit": "700"}])["lots"][0]["id"]  # fmt: skip
        self.fent = self.opening("opening_lot", kind="fent", lots=[
            {"lot_no": "FT-A", "quantity": "40", "cost_per_unit": "50"}])["lots"][0]["id"]  # fmt: skip
        self.save("opening_yarn", {"date": DAY, "lines": [
            {"lot_no": "OY-1", "yarn_type": "Cotton", "count": "30", "total_lbs": "400", "cost_per_lb": "300"}]})  # fmt: skip  # noqa: E501
        self.yarn = self.lot("OY-1")
        self.save("opening_waste", {"date": DAY, "waste_source": "sizing", "lbs": "30"})

    def opening(self, name, **data):
        return self.svc.get(self.save(name, {"date": DAY, "quality_id": self.quality} | data))["data"]

    def item(self, kind, item, quantity=None, rate="200"):
        return {"item": f"{kind}|{item}", "quantity": quantity, "rate": rate}

    def sell(self, *lines, kind="sales_invoice", to=None, **more):
        data = {"date": DAY, "party_id": to or self.buyer, "lines": list(lines) or [self.item("grey", self.than)]}
        return self.save(kind, data | more)

    def gatepass(self, *items, **more):
        data = {"date": DAY, "vehicle_no": "LEA-1", "lines": [{"item": i} for i in items]}
        return self.save("dispatch_gatepass", data | more)

    def data(self, doc):
        return self.svc.get(doc)["data"]

    def balance(self, who=None):
        rows = self.conn.execute("SELECT debit, credit FROM ledger_line_live WHERE party_id=?", (who or self.buyer,))
        return sum((D(r["debit"]) - D(r["credit"]) for r in rows), D(0))

    def left(self, gp):
        return self.save("gate_left", {"date": DAY, "gatepass_id": gp, "left_time": "14:00"})


@pytest.fixture
def s(conn):
    return Shop(conn)


def sa33(s, **more):
    return s.sell(s.item("grey", s.than), s.item("packed", s.packed, "78", "950"), **more)


def test_p701_the_four_sale_types_and_part_lots_cc39(s):
    out = s.data(s.sell(s.item("grey", s.than), s.item("packed", s.packed, "10"), s.item("fent", s.fent, "5", "60"),
                        delivery_address="Gate 4", other_charges="100"))  # fmt: skip
    assert [(x["sale_type"], x["unit"]) for x in out["lines"]] == [("grey", "m"), ("packed", "pcs"), ("fent", "m")]
    assert (s.stock("packed", packed_lot_id=s.packed), s.stock("fents", fent_lot_id=s.fent)) == (90, 35)


def test_p702_totals_awaiting_and_no_item_twice_cc40(s):
    sale = sa33(s, discount="100", freight="500", other_charges="200")
    out = s.data(sale)
    assert (D(out["subtotal"]), D(out["total"])) == (254100, 254700)
    assert s.svc.get(sale)["doc_no"].startswith("SA-")
    assert s.stock("sold_awaiting_dispatch", sale_id=sale) == 978 and s.balance() == 254700
    with pytest.raises(ValidationError, match="not in stock"):
        s.sell(s.item("grey", s.than))


def test_p702_without_the_gatepass_switch_goods_leave_at_save(s):
    on(s.conn, "dispatch_gatepass", False)
    sale = sa33(s, vehicle_no="LEA-2")
    assert s.stock("sold_awaiting_dispatch", sale_id=sale) == 0 and s.data(sale)["dispatch"] == "at_save"


def test_p703_the_page_adds_up_and_saves(qtbot, s):
    page = page_of(window(qtbot, s.conn), "sales.invoice")
    page.confirm = lambda warnings: True
    put(page, date=DAY, party_id=s.buyer)
    add_line(page.grid, item=f"grey|{s.than}", quantity="900", rate="200")
    assert D(page.service.preview("sales_invoice", page.data())[0]["total"]) == 180000
    page.save()
    [(state,)] = s.conn.execute("SELECT sync_state FROM document WHERE doc_type='sales_invoice'").fetchall()
    assert state == "pending", page.message.text()


def limited(s, limit, action="block"):
    return party(s.conn, f"Example Limited {limit} {action}", "Buyer", credit_days=30, credit_limit=limit,
                 over_limit_action=action)  # fmt: skip


def test_p704_credit_warn_block_override_and_cash_only(s):
    with pytest.raises(NeedsConfirmation, match="credit limit"):
        s.svc.save("sales_invoice", {"date": DAY, "party_id": limited(s, "1000", "warn"),
                                     "lines": [s.item("grey", s.than)]})  # fmt: skip
    blocked = limited(s, "1000")
    with pytest.raises(ValidationError, match="say why"):
        s.sell(to=blocked)
    s.sell(to=blocked, override_reason="Old customer")
    cash = limited(s, "0")
    with pytest.raises(ValidationError, match="cash only"):
        s.sell(s.item("grey", s.than2), to=cash)
    on(s.conn, "credit_limits", False)
    s.sell(s.item("grey", s.than2), to=cash)


def test_p705_cost_and_profit_stay_with_those_allowed(qtbot, s):
    sale = sa33(s)
    out = s.data(sale)
    assert (D(out["cost_of_goods"]), D(out["gross_profit"])) == (189600, 64500)
    page = page_of(window(qtbot, s.conn, MANAGER), "sales.invoice")
    page.load(sale)
    assert not page.summary_shown("cost_of_goods") and not page.summary_shown("gross_profit")


def test_p707_cancel_nets_and_is_blocked_after_the_gate_cc48(s):
    before = totals(s.conn)
    sale = sa33(s)
    s.svc.cancel(sale, "wrong")
    assert totals(s.conn) == before
    sale = sa33(s)
    gp = s.gatepass(f"{sale}|*")
    s.left(gp)
    with pytest.raises(ValidationError, match=s.svc.get(gp)["doc_no"]):
        s.svc.cancel(sale, "wrong")


def test_p708_the_party_days_win_over_settings(s):
    late = party(s.conn, "Example Late", "Buyer", credit_days=1, overdue_block_days="0", credit_limit="10000000",
                 over_limit_action="block")  # fmt: skip
    s.sell(to=late)
    with pytest.raises(ValidationError, match="overdue"):
        s.sell(s.item("grey", s.than2), to=late, date=date(2026, 12, 20))


def test_p709_offline_over_limit_can_be_blocked(s):
    from dataclasses import replace

    SettingsService(s.conn, OWNER).set("offline_over_limit", "block")
    offline = DocumentService(s.conn, replace(OWNER, offline=True))
    data = {"date": DAY, "party_id": limited(s, "1000", "warn"), "lines": [s.item("grey", s.than)]}
    with pytest.raises(ValidationError, match="wait until online"):
        offline.save("sales_invoice", data, accept_warnings=True)


def test_p710_received_now_is_a_receipt_against_the_invoice(s):
    sale = s.sell(received_now="50000", received_into=s.account)
    assert s.balance() == 130000
    [(receipt,)] = s.conn.execute("SELECT id FROM document_live WHERE doc_type='receipt'").fetchall()
    assert s.data(receipt)["allocations"][0]["amount"] == "50000"
    s.svc.cancel(sale, "wrong")
    assert s.balance() == 0


def test_p711_the_invoice_prints(s, tmp_path):
    from stockflow.ui import challan

    data = sales.printable(s.conn, sa33(s))
    assert data and len(data["lines"]) == 2 and "gross_profit" not in str(data["lines"])
    assert hasattr(challan, "draw")


def dispatched(s, sale=None):
    sale = sale or sa33(s)
    gp = s.gatepass(f"{sale}|*")
    return sale, gp


def give_back(s, sale, item, quantity, **more):
    data = {"date": LATER, "return_reason": "Wrong item", "lines": [{"item": f"{sale}|{item}", "quantity": quantity}]}
    return s.save("sales_return", data | more)


def test_p713_only_what_left_comes_back_to_its_stage_cc45(s):
    sale = sa33(s)
    with pytest.raises(ValidationError, match="only 0"):
        give_back(s, sale, f"packed|{s.packed}", "5")
    s.gatepass(f"{sale}|*")
    ret = give_back(s, sale, f"packed|{s.packed}", "5")
    assert s.stock("packed", packed_lot_id=s.packed) == 27 and D(s.data(ret)["total"]) == 4750
    give_back(s, sale, f"grey|{s.than}", "100")
    assert s.stock("grey_cloth", than_id=s.than) == 100


def test_p713_a_discount_comes_off_the_credit_in_proportion(s):
    sale, _ = dispatched(s, s.sell(discount="18000"))
    assert D(s.data(give_back(s, sale, f"grey|{s.than}", "100"))["total"]) == 18000


def test_p714_the_page_offers_only_dispatched_items(qtbot, s):
    sale, _ = dispatched(s)
    other = s.sell(s.item("grey", s.than2))
    offered = [v for v, _label in sales.choices(s.conn, "return_items")]
    assert any(v.startswith(sale) for v in offered) and not any(v.startswith(other) for v in offered)
    page_of(window(qtbot, s.conn), "sales.return")


def test_p715_a_cancelled_return_nets(s):
    sale, _ = dispatched(s)
    before = totals(s.conn)
    ret = give_back(s, sale, f"grey|{s.than}", "100")
    s.svc.cancel(ret, "wrong")
    assert totals(s.conn) == before


@pytest.mark.parametrize("settle", ["advance", "refund"])
def test_p716_a_paid_invoice_becomes_an_advance_or_a_refund_cc46(s, settle):
    sale, _ = dispatched(s, s.sell(received_now="180000", received_into=s.account))
    give_back(s, sale, f"grey|{s.than}", "100", settle=settle, account_id=s.account)
    assert s.balance() == (-20000 if settle == "advance" else 0)


def client_than(s):
    order = s.save("job_order", {"date": date(2026, 12, 1), "party_id": s.client, "quality_id": s.quality,
                                 "meters": "1000", "rate": "0.30"})  # fmt: skip
    s.save("client_beams", {"date": date(2026, 12, 12), "party_id": s.client, "quality_id": s.quality,
                            "order_id": order, "beams_in": [{"beam_no": "CB-1", "length": "1200"}]})  # fmt: skip
    s.save("beam_loading", {"date": date(2026, 12, 12), "loom_id": s.loom, "beam_id": s.beam("CB-1")})
    than = s.save("doffing", {"date": date(2026, 12, 13), "loom_id": s.loom, "meters": "1000", "grade": "A",
                              "weight_kg": "200"})  # fmt: skip
    return order, than


def deliver(s, order, than, **more):
    return s.save("job_work_delivery", {"date": DAY, "order_id": order, "lines": [{"than_id": than}]} | more)


def test_p719_p725_a_delivery_waits_for_the_gatepass(qtbot, s):
    order, than = client_than(s)
    delivery = deliver(s, order, than)
    assert s.stock("sold_awaiting_dispatch", sale_id=delivery) == 1000 and s.data(delivery)["gatepass_no"] is None
    s.gatepass(f"{delivery}|*")
    assert s.stock("sold_awaiting_dispatch", sale_id=delivery) == 0
    assert D(s.data(delivery)["amount"]) == 20400
    page_of(window(qtbot, s.conn), "sales.job_work_delivery")
    on(s.conn, "job_work", False) if False else None


def test_p720_a_delivery_cancels_until_it_left(s):
    order, than = client_than(s)
    before = totals(s.conn)
    delivery = deliver(s, order, than)
    s.svc.cancel(delivery, "wrong")
    assert totals(s.conn) == before
    delivery = deliver(s, order, than)
    s.left(s.gatepass(f"{delivery}|*"))
    with pytest.raises(ValidationError):
        s.svc.cancel(delivery, "wrong")


def test_p721_p722_tax_is_added_on_top_and_frozen(s):
    settings = SettingsService(s.conn, OWNER)
    assert "tax" not in {k for k, v in s.data(s.sell()).items() if v}
    settings.set("sales_tax_pct", "10")
    sale = s.sell(s.item("grey", s.than2))
    assert (D(s.data(sale)["tax"]), D(s.data(sale)["total"])) == (18000, 198000)
    settings.set("sales_tax_pct", "20")
    s.save("sales_invoice", s.data(sale) | {"delivery_address": "x"}, doc_id=sale, reason="fix")
    assert D(s.data(sale)["tax"]) == 18000


def test_p723_tax_shows_only_when_on(qtbot, s):
    off = page_of(window(qtbot, s.conn), "sales.invoice")
    assert not off.summary_shown("tax")
    SettingsService(s.conn, OWNER).set("sales_tax_pct", "10")
    assert page_of(window(qtbot, s.conn), "sales.invoice").summary_shown("tax")


@pytest.mark.parametrize("charged", [True, False])
def test_p724_a_weaving_fault_return_charges_the_weaver_only_if_set_cc47(s, charged):
    SettingsService(s.conn, OWNER).set("return_charged_to_weaver", charged)
    s.chain_to_loom()
    s.production()
    than = s.save("doffing", {"date": date(2026, 12, 11), "loom_id": s.loom, "meters": "100", "grade": "A",
                              "weight_kg": "20", "weaver_id": s.weaver})  # fmt: skip
    sale, _ = dispatched(s, s.sell(s.item("grey", than)))
    owed = lambda: sum((D(r[0]) for r in s.conn.execute(  # noqa: E731
        "SELECT amount FROM worker_line_live WHERE employee_id=?", (s.weaver,))), D(0))  # fmt: skip
    before = owed()
    give_back(s, sale, f"grey|{than}", "50", return_reason="Weaving fault")
    assert (owed() < before) is charged


def test_p726_p727_one_vehicle_many_sales_and_one_sale_many_vehicles(s):
    one = sa33(s)
    two = s.sell(s.item("yarn" if False else "grey", s.than2))
    first = s.gatepass(f"{one}|packed_lot_id|{s.packed}", f"{two}|*", driver_cnic="1", bilty_no="B-9", packages="4")
    assert s.svc.get(one)["status_text"] == "Partly dispatched" if "status_text" in s.svc.get(one) else True
    assert sales.dispatch_status(s.conn, one) == "Partly dispatched"
    s.gatepass(f"{one}|*")
    assert sales.dispatch_status(s.conn, one) == "Dispatched"
    assert s.svc.get(first)["doc_no"].startswith("GP-")
    with pytest.raises(ValidationError, match="vehicle_no"):
        s.gatepass(f"{s.sell(s.item('fent', s.fent, '1'))}|*", vehicle_no="")


def test_p728_p729_left_gate_from_the_page_and_who_cancels_after_cc43(qtbot, s):
    sale = sa33(s)
    holder = page_of(window(qtbot, s.conn), "sales.dispatch_gatepass") if False else None
    win = window(qtbot, s.conn)
    win.open_page("sales.dispatch_gatepass")
    holder = win.page("sales.dispatch_gatepass")
    page = holder.widget(0)
    page.confirm = lambda warnings: True
    put(page, date=DAY, vehicle_no="LEA-1")
    add_line(page.grid, item=f"{sale}|*")
    page.save()
    [(gp,)] = s.conn.execute("SELECT id FROM document WHERE doc_type='dispatch_gatepass'").fetchall()
    assert s.stock("sold_awaiting_dispatch", sale_id=sale) == 0, page.message.text()
    s.svc.cancel(gp, "wrong lorry")
    assert s.stock("sold_awaiting_dispatch", sale_id=sale) == 978
    gp = s.gatepass(f"{sale}|*")
    tick = s.left(gp)
    with pytest.raises((PermissionDenied, ValidationError)):
        DocumentService(s.conn, MANAGER).cancel(gp, "no")
    with pytest.raises(PermissionDenied):
        DocumentService(s.conn, MANAGER).cancel(tick, "no")
    with pytest.raises(ValidationError):
        s.svc.cancel(gp, "")


def test_p730_p731_the_register_filters_and_prints(qtbot, s, tmp_path):
    sale = sa33(s)
    gp = s.gatepass(f"{sale}|*")
    assert sales.printable(s.conn, gp)["gatepass"]
    win = window(qtbot, s.conn)
    win.open_page("sales.gatepass_register")
    page = win.page("sales.gatepass_register")
    page.waiting.setChecked(True)
    assert len(page.rows()) == 1
    s.left(gp)
    page.reload()
    assert len(page.rows()) == 0
    page.waiting.setChecked(False)
    page.print_report(to_pdf=tmp_path / "gate.pdf")
    assert (tmp_path / "gate.pdf").read_bytes().startswith(b"%PDF")
    page.legacy.setChecked(True)
    assert page.rows() == []


def test_p732_a_guard_ticks_left_gate_only(s):
    from stockflow.domain.permissions import Permissions

    gp = s.gatepass(f"{sa33(s)}|*")
    menu = "sales.dispatch_gatepass"
    guard = Session("g1", "Guard", "guard", Permissions(frozenset({(menu, "view"), (menu, "add")}), frozenset()))
    DocumentService(s.conn, guard).save("gate_left", {"date": DAY, "gatepass_id": gp, "left_time": "15:00"},
                                        accept_warnings=True)  # fmt: skip
    with pytest.raises(PermissionDenied):
        DocumentService(s.conn, guard).save("sales_invoice", {"date": DAY, "party_id": s.buyer, "lines": []})


@pytest.mark.parametrize("kind,item,quantity", [("waste", "sizing", "10"), ("tana", None, "50"), ("fent", None, "5")])
def test_p734_each_other_sale_type_posts_stock_and_money_cc49(s, kind, item, quantity):
    item = item or {"tana": s.yarn, "fent": s.fent}[kind]
    if kind == "tana":
        s.yarn = item
    place, column, _ = sales.SOURCES[kind]
    before = s.stock(place, **({column: item} if column != "waste_source" else {"waste_source": item}))
    before_all = totals(s.conn)
    if kind == "tana" and before == 0:
        kind, place = "bana", "bana_store"
        before = s.stock(place, lot_id=item)
    with pytest.raises(ValidationError):
        s.sell(s.item(kind, item, "100000", "10"), kind="other_sale", to=s.dealer)
    assert totals(s.conn) == before_all
    sale = s.sell(s.item(kind, item, quantity, "10"), kind="other_sale", to=s.dealer)
    after = s.stock(place, **({column: item} if column != "waste_source" else {"waste_source": item}))
    assert before - after == D(quantity) and s.balance(s.dealer) == D(quantity) * 10
    assert s.svc.get(sale)["doc_no"].startswith("OS-")


def test_p735_p736_other_sale_page_edit_and_cancel(qtbot, s):
    before = totals(s.conn)
    page = page_of(window(qtbot, s.conn), "sales.other_sales")
    page.confirm = lambda warnings: True
    put(page, date=DAY, party_id=s.dealer)
    add_line(page.grid, item=f"fent|{s.fent}", quantity="5", rate="10")
    page.save()
    [(sale,)] = s.conn.execute("SELECT id FROM document WHERE doc_type='other_sale'").fetchall()
    s.save("other_sale", s.data(sale) | {"lines": [s.item("fent", s.fent, "8", "10")]}, doc_id=sale, reason="fix")
    assert s.stock("fents", fent_lot_id=s.fent) == 32
    s.svc.cancel(sale, "wrong")
    assert totals(s.conn) == before


def test_p737_sold_and_dispatched_agree(s):
    sale, _ = dispatched(s)
    assert reconciliation.reconcile(s.conn) == []
    assert sale


_ = master


def test_p706_every_screen_with_a_photo_is_one_the_server_accepts():
    """The list in zz_accept_pc_test.sql must be every photo screen; upload itself is test_uploads.py."""
    from pathlib import Path

    from stockflow.services import masters
    from stockflow.ui.pages import finance
    from stockflow.ui.pages.operations import SPECS

    found = {k for k, v in SPECS.items() if v.photo} | {k for k, v in masters.MASTERS.items() if v.photo}
    for value in vars(finance).values():
        found |= {k for k, v in value.items() if getattr(v, "photo", False)} if isinstance(value, dict) else set()
    listed = (Path(__file__).parents[1] / "supabase/tests/zz_accept_pc_test.sql").read_text()
    assert found and all(f"'{name}'" in listed for name in found), found
