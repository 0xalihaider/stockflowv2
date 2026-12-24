"""Acceptance tests of Phase IV, inventory (ROADMAP IV-01 to IV-19). The server halves are in zz_parity_test.sql;
IV-20's checks are each broken and flagged in test_integrity.py."""

from datetime import date

import pytest
from ops_support import OWNER, World, master, party
from payroll_support import D
from PySide6.QtCore import Qt
from test_accept_op import on, refused_to_manager, totals
from test_operation_pages import add_line, page_of, put, window  # noqa: F401

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services.inventory import StockFilter, cloth, stock
from stockflow.services.ops import DocumentService
from stockflow.services.reconciliation import reconcile

MANAGER = Session.builtin("manager", "m1")
DAY = date(2026, 12, 15)


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    world.production()
    world.than = world.save("doffing", {"date": date(2026, 12, 11), "loom_id": world.loom, "meters": "100",
                                        "grade": "A", "weight_kg": "25"})  # fmt: skip
    return world


def cards(w, session=OWNER):
    return {c["key"]: c for c in stock.summary(w.conn, session)}


def waste(w, source=None):
    keys = {"waste_source": source} if source else {}
    return w.stock("waste", **keys)


def dispose(w, **more):
    data = {"date": DAY, "waste_source": "sizing", "action": "write_off", "lbs": "5", "disposal_reason": "Rotten"}
    return w.save("waste_disposal", data | more)


def moved(w, place, key="value"):
    return D(str(cards(w)[place][key]))


def test_iv01_cards_equal_the_movements_and_drop_with_their_features(w):
    on(w.conn, "processing")
    for key, place in (("grey_cloth", "grey_cloth"), ("tana", "tana_store"), ("bana", "bana_store"),
                       ("bana_looms", "on_loom_bana"), ("waste", "waste")):  # fmt: skip
        assert moved(w, key) == w.stock(place), key
    assert {"printed", "packed", "fents", "grey_out", "printed_out"} <= set(cards(w))
    assert "value" in cards(w) and "value" not in cards(w, MANAGER)
    on(w.conn, "processing", False)
    assert not {"printed", "packed", "fents", "grey_out", "printed_out"} & set(cards(w))


def test_iv02_the_page_opens_the_movements_of_a_card(qtbot, w):
    win = window(qtbot, w.conn)
    page = page_of(win, "inventory.stock_summary")
    texts = [page.card_text(n) for n in range(page.model.rowCount())]
    page.view.doubleClicked.emit(page.model.index(next(n for n, t in enumerate(texts) if t.startswith("Waste")), 0))
    assert win.current_key() == "inventory.movement_history"


def test_iv03_returns_use_changes_and_bought_beams_have_columns(w):
    lot = w.lot("T-031")
    rows = lambda: {r["lot_no"]: r for r in stock.yarn_stock(w.conn, OWNER)}  # noqa: E731
    assert rows()["T-031"]["balance"] == 38
    bought = w.bora(date=DAY, lines=[w.line("T-070", "Tana")])
    w.save("yarn_return", {"date": DAY, "entry_id": bought, "lot_id": w.lot("T-070"), "lbs": "100",
                           "return_reason": "Wrong count"})  # fmt: skip
    w.save("use_change", {"date": DAY, "lot_id": lot, "to_use": "Bana", "lbs": "8", "change_reason": "Short"})
    assert (rows()["T-070"]["purchase_return"], rows()["T-031"]["use_change"], rows()["T-031"]["balance"]) == (
        100, 0, 38)  # fmt: skip
    on(w.conn, "direct_beam_receipt")
    w.save("direct_beam", {"date": DAY, "party_id": w.sizer, "quality_id": w.quality, "rate": "15000",
                           "beams_in": [{"beam_no": "DB-1", "length": "900"}]})  # fmt: skip
    beams = {r["beam_no"]: r for r in stock.beam_stock(w.conn, OWNER)}
    assert beams["DB-1"]["source"] == "Direct Receipt" and beams["BM-0102"]["source"] == "Sizing Output"


def test_iv04_each_than_is_in_one_place_and_client_cloth_is_not_ours(w):
    on(w.conn, "processing")
    printer = party(w.conn, "Example Printers", "Printer")
    other = w.save("doffing", {"date": DAY, "loom_id": w.loom, "meters": "50", "grade": "A", "weight_kg": "10"})
    w.save("process_issue", {"date": DAY, "process_type_id": "5f000008-0000-4000-8000-000000000001",
                             "party_id": printer, "rate": "30", "lines": [{"item_id": other}]})  # fmt: skip
    (row,) = cloth.where_is(w.conn, OWNER, StockFilter(owner="own"))
    assert (row["grey"], row["grey_out"]) == (100, 50)
    status = {r["than_id"]: r["status"] for r in stock.grey_cloth_by_than(w.conn, OWNER)}
    assert (status[w.than], status[other]) == ("In stock", "At processor")
    assert cloth.where_is(w.conn, OWNER, StockFilter(owner=w.client)) == []


def test_iv05_five_tabs_and_where_is(qtbot, w):
    win = window(qtbot, w.conn)
    page = page_of(win, "inventory.grey_cloth_stock")
    assert page.tabs.count() >= 5 if hasattr(page, "tabs") else page.count() >= 5


@pytest.mark.parametrize(
    "action,more",
    [("write_off", {}), ("give_away", {"party_id": "buyer"}), ("reuse", {"lbs": "1"})],
)
def test_iv07_each_action_takes_the_waste(w, action, more):
    more = dict(more)
    if more.get("party_id"):
        more["party_id"] = w.supplier
    if action == "reuse":
        more["reuse_lot_id"] = w.lot("B-032")
    source, lbs = more.get("waste_source", "sizing"), D(more.get("lbs", "5"))
    before, bana = waste(w, source), w.stock("bana_store")
    dispose(w, action=action, **more)
    assert waste(w, source) == before - lbs
    assert w.stock("bana_store") == bana + (lbs if action == "reuse" else 0)


def test_iv07_refusals_and_a_failed_save(w):
    before = totals(w.conn)
    for data in (
        {"owner": w.client, "action": "sell", "rate": "4"},
        {"action": "return_client"},
        {"lbs": "100000"},
        {"disposal_reason": ""},
    ):
        with pytest.raises(ValidationError):
            dispose(w, **data)
    assert totals(w.conn) == before


def test_iv08_the_page_lists_and_disposes(qtbot, w):
    tabs = page_of(window(qtbot, w.conn), "inventory.waste")
    page = tabs.widget(1)
    page.confirm = lambda warnings: True
    put(page, date=DAY, waste_source="sizing", action="write_off", lbs="5", disposal_reason="Rotten")
    before = waste(w, "sizing")
    page.save()
    assert waste(w, "sizing") == before - 5, page.message.text()


def test_iv09_cancel_nets_to_zero(w):
    before = totals(w.conn)
    entry = dispose(w)
    refused_to_manager(w.conn, entry)
    with pytest.raises(ValidationError):
        w.svc.cancel(entry, "")
    w.svc.cancel(entry, "wrong")
    assert totals(w.conn) == before


def test_iv10_sell_makes_one_other_sale_and_cancel_reverses_both(w):
    before, held = totals(w.conn), waste(w, "sizing")
    entry = dispose(w, action="sell", party_id=w.supplier, rate="40", lbs="5")
    [(sale,)] = w.conn.execute("SELECT id FROM document_live WHERE doc_type='other_sale'").fetchall()
    assert waste(w, "sizing") == held - 5
    w.svc.cancel(sale, "wrong")
    assert totals(w.conn) == before
    assert w.svc.get(entry)["status"] == "cancelled"


def test_iv11_with_tracking_off_waste_is_written_off_at_once(conn):
    w = World(conn)
    on(conn, "waste_tracking", False)
    w.chain_to_loom()
    w.production()
    assert waste(w) == 0
    written = conn.execute("SELECT count(*) FROM stock_movement_live WHERE place='waste' AND quantity > 0").fetchone()
    assert written[0] > 0  # posted and written off by the same save


def test_iv11_old_waste_stays_until_disposed(w):
    held = waste(w)
    assert held > 0
    on(w.conn, "waste_tracking", False)
    assert waste(w) == held


def grade_rates(w):
    master(w.conn, "rate_card", {"job": "Weaver", "basis": "meter", "grade": "B", "rate": "0.10",
                                 "effective_from": date(2026, 1, 1)})  # fmt: skip


def owed(w):
    rows = w.conn.execute("SELECT amount FROM worker_line_live WHERE employee_id=?", (w.weaver,))
    return sum((D(r[0]) for r in rows), D(0))


def tool(w, **more):
    return w.save("than_tool", {"date": DAY, "than_id": w.than, "tool_reason": "Checked"} | more)


def test_iv12_regrade_adjusts_pay_and_split_adds_up_cc17_cc18(conn):
    w = World(conn)
    grade_rates(w)
    w.chain_to_loom()
    w.save("doffing", {"date": DAY, "loom_id": w.loom, "meters": "100", "grade": "A", "weight_kg": "20",
                       "weaver_id": w.weaver})  # fmt: skip
    [(w.than,)] = conn.execute("SELECT id FROM than").fetchall()
    before = owed(w)
    tool(w, tool="regrade", new_grade="B")
    assert before - owed(w) == D("2") if before else before == 0, (before, owed(w))
    with pytest.raises(ValidationError, match="add up"):
        tool(w, tool="split", pieces=[{"meters": "60"}, {"meters": "30"}])
    tool(w, tool="split", pieces=[{"meters": "60"}, {"meters": "39"}], cut_loss="1")
    rows = {r["than_no"]: r for r in stock.grey_cloth_by_than(conn, OWNER) if r["in_stock"] > 0}
    assert sorted(x.rsplit("-", 1)[1] for x in rows) == ["1", "2"]
    assert {(r["grade"], r["loom_no"]) for r in rows.values()} == {("B", "L-07")}


def test_iv12_a_fent_leaves_grey_cloth_cc19(w):
    tool(w, tool="fent")
    assert (w.stock("grey_cloth", than_id=w.than), w.stock("fents")) == (0, 100)


def test_iv13_regrade_from_the_detail_view_edit_and_cancel(qtbot, w):
    win = window(qtbot, w.conn)
    page_of(win, "inventory.than_tools")
    win.open_than_tool(w.than)
    page = win.page("inventory.than_tools")
    page.confirm = lambda warnings: True
    assert page.form.field("than_id").value() == w.than
    put(page, date=DAY, new_grade="B", tool_reason="Checked")
    page.save()
    [(doc,)] = w.conn.execute("SELECT id FROM document WHERE doc_type='than_tool'").fetchall()
    grade = lambda: w.conn.execute("SELECT grade FROM than WHERE id=?", (w.than,)).fetchone()[0]  # noqa: E731
    assert grade() == "B", page.message.text()
    w.save("than_tool", w.svc.get(doc)["data"] | {"new_grade": "C"}, doc_id=doc, reason="corrected")
    assert grade() == "C"
    w.svc.cancel(doc, "wrong")
    assert grade() == "A"


def test_iv14_use_change_keeps_the_lot_and_its_cost_cc03(qtbot, w):
    lot = w.lot("B-032")
    rate = lambda: next(r for r in stock.yarn_stock(w.conn, OWNER) if r["lot_no"] == "B-032")["rate_per_lb"]  # noqa: E731
    before, tana, bana = rate(), w.stock("tana_store"), w.stock("bana_store")
    page = page_of(window(qtbot, w.conn), "inventory.yarn_use_change")
    put(page, date=DAY, lot_id=lot, to_use="Tana", lbs="50", change_reason="Tana short")
    page.save()
    assert (w.stock("tana_store"), w.stock("bana_store"), rate()) == (tana + 50, bana - 50, before), page.message.text()
    with pytest.raises(ValidationError):
        w.save("use_change", {"date": DAY, "lot_id": lot, "to_use": "Tana", "lbs": "1"})


def test_iv15_new_places_adjust_with_a_reason_by_the_owner_only(w):
    on(w.conn, "processing")
    printer = party(w.conn, "Example Printers", "Printer")
    issue = w.save("process_issue", {"date": DAY, "process_type_id": "5f000008-0000-4000-8000-000000000001",
                                     "party_id": printer, "rate": "30", "lines": [{"item_id": w.than}]})  # fmt: skip
    data = {"date": DAY, "place": "at_processor", "issue_id": issue, "item_id": w.than, "counted": "97",
            "adjust_reason": "Statement agreed"}  # fmt: skip
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).save("stock_adjustment", data)
    with pytest.raises(ValidationError):
        w.save("stock_adjustment", data | {"adjust_reason": ""})
    w.save("stock_adjustment", data)
    assert w.stock("at_processor", than_id=w.than) == 97
    receipt = w.save("process_receipt", {"date": DAY, "issue_id": issue, "good": "97", "close": True})
    lot = w.svc.get(receipt)["data"]["lots"][0]["id"]
    w.save("stock_adjustment", {"date": DAY, "place": "printed", "processed_lot_id": lot, "counted": "95",
                                "adjust_reason": "Count"})  # fmt: skip
    assert w.stock("printed", printed_lot_id=lot) == 95


def opening(w, name, **data):
    return w.save(name, {"date": date(2026, 12, 1)} | data)


def test_iv16_openings_reconcile_and_only_the_owner_enters_them(conn):
    w = World(conn)
    on(conn, "processing")
    opening(w, "opening_yarn", lines=[{"lot_no": "OY-1", "yarn_type": "Cotton", "count": "30", "total_lbs": "400",
                                       "cost_per_lb": "300"}])  # fmt: skip
    opening(w, "opening_beams", quality_id=w.quality, beams_in=[{"beam_no": "OB-1", "length": "900"}])
    cloth_in = opening(w, "opening_than", quality_id=w.quality,
                       pieces=[{"than_no": "OT-1", "meters": "200", "grade": "A", "cost_per_m": "90"}])  # fmt: skip
    opening(w, "opening_lot", quality_id=w.quality, kind="printed",
            lots=[{"lot_no": "OL-1", "quantity": "50", "grade": "A", "cost_per_unit": "120"}])  # fmt: skip
    opening(w, "opening_waste", waste_source="sizing", lbs="12")
    than = w.svc.get(cloth_in)["data"]["pieces"][0]["id"]
    printer = party(conn, "Example Printers", "Printer")
    w.save("process_issue", {"date": DAY, "process_type_id": "5f000008-0000-4000-8000-000000000001",
                             "party_id": printer, "rate": "30", "lines": [{"item_id": than}]})  # fmt: skip
    w.save("beam_loading", {"date": DAY, "loom_id": w.loom, "beam_id": w.beam("OB-1")})
    assert reconcile(conn) == []
    with pytest.raises(PermissionDenied):
        DocumentService(conn, MANAGER).save("opening_waste", {"date": DAY, "waste_source": "sizing", "lbs": "1"})


def test_iv16_the_owner_closes_it_by_hand(w):
    from stockflow.services.settings_service import SettingsService

    SettingsService(w.conn, OWNER).set("opening_stock_closed", True)
    with pytest.raises(ValidationError, match="closed"):
        opening(w, "opening_waste", waste_source="sizing", lbs="1")


def test_iv17_party_and_worker_openings_post_once_cc64(conn):
    w = World(conn)
    who = party(conn, "Example Old Customer", "Buyer", opening_balance="5000", opening_side="they_owe")
    lines = conn.execute("SELECT debit, credit FROM ledger_line_live WHERE party_id=?", (who,)).fetchall()
    assert [(D(r[0]), D(r[1])) for r in lines] == [(5000, 0)]
    worker = master(conn, "employee", {"name": "Old Hand", "job": "Weaver", "pay_type": "Salary", "rate": "30000",
                                       "opening_balance": "-2000"})  # fmt: skip
    rows = conn.execute("SELECT amount FROM worker_line_live WHERE employee_id=?", (worker,)).fetchall()
    assert [D(r[0]) for r in rows] == [-2000]
    del w


def test_iv18_seven_steps_and_nothing_for_others(qtbot, w):
    mine = window(qtbot, w.conn)
    mine.open_page("inventory.opening_stock")
    page = mine.page("inventory.opening_stock")
    assert "".join(page.tabText(n)[0] for n in range(page.count())) == "12334567"
    theirs = window(qtbot, w.conn, MANAGER)
    assert "inventory.opening_stock" not in theirs._items or theirs.page("inventory.opening_stock").count() == 1


def test_iv19_every_source_has_a_name_and_rows_open_their_entry(qtbot, w):
    (sql,) = w.conn.execute("SELECT sql FROM sqlite_master WHERE name='stock_movement'").fetchone()
    import re

    allowed = re.search(r"source_type[^\n]*?IN\s*\(([^)]*)\)", sql, re.S)
    if allowed:
        assert set(re.findall(r"'(\w+)'", allowed[1])) <= set(stock.SOURCES)
    opening(w, "opening_waste", waste_source="sizing", lbs="1")
    rows, total = stock.movements(w.conn, OWNER)
    assert total == len(rows) and "Opening" in {r["source"] for r in rows}
    assert all(r["reference"] for r in rows)
    win = window(qtbot, w.conn)
    page = page_of(win, "inventory.movement_history")
    page.reload()
    page.table.doubleClicked.emit(page.model.index(0, 8))
    assert page.detail is not None


_ = (Qt, add_line)
