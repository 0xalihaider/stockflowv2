"""PF-14: a Detail View for every built document, master and stock row (PRD Part 4 §4.1; BR-15, INV-09)."""

from collections import Counter
from datetime import date

import pytest
from ops_support import OWNER, World, legacy_waste_sale, master, party
from test_operation_pages import page_of, window

from stockflow.domain.session import Session
from stockflow.services import detail_service, masters
from stockflow.services.detail_service import Ref
from stockflow.services.field_service import FieldService
from stockflow.services.ops import TYPES

MANAGER = Session.builtin("manager", "m1")
BOOKS = {
    "Stock movements": "stock_movement_live",
    "Party ledger": "ledger_line_live",
    "Cash and bank": "cash_line_live",
    "Worker ledger": "worker_line_live",
    "Gatepass": "gatepass_live",
}


def build(conn) -> World:
    """At least one of every built document type."""
    legacy_waste_sale(conn)
    w = World(conn)
    w.bora(paid_now="1000", paid_from=w.account)  # + payment
    claim = [w.line("T-090", "Tana") | {"weighed_lbs": "492"}]
    w.bora(lines=claim, claim_supplier=True)  # + debit note
    w.sizing_output(w.sizing_input())
    load = w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101")})
    w.production()
    w.save("loom_state", {"date": date(2026, 12, 11), "loom_id": w.loom, "state": "Stopped", "time": "08:00",
                          "stop_reason": "Power cut"})  # fmt: skip
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "30", "grade": "A"})
    w.save("beam_finish", {"date": date(2026, 12, 12), "load_id": load})
    order = w.save("job_order", {"date": date(2026, 12, 13), "party_id": w.client, "quality_id": w.quality,
                                 "meters": "1000", "rate": "0.30", "wastage_pct": "3"})  # fmt: skip
    beams = [{"beam_no": "CB-1", "ends": "4788", "length": "1080", "weight": "248"}]
    w.save("client_beams", {"date": date(2026, 12, 13), "party_id": w.client, "quality_id": w.quality,
                            "order_id": order, "beams_in": beams})  # fmt: skip
    w.bora(party_id=w.client, owner="client", order_id=order, date=date(2026, 12, 13),
           lines=[w.line("C-B", "Bana", rate="0")])  # fmt: skip
    w.save("beam_loading", {"date": date(2026, 12, 14), "loom_id": w.loom, "beam_id": w.beam("CB-1")})
    w.production(bana_lot_id=w.lot("C-B"), date=date(2026, 12, 14))
    cloth = w.save("doffing", {"date": date(2026, 12, 14), "loom_id": w.loom, "meters": "100", "grade": "A"})
    w.save("job_work_delivery", {"date": date(2026, 12, 15), "order_id": order, "lines": [{"than_id": cloth}]})
    buyer = party(conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)
    w.save("waste_sale", {"date": date(2026, 12, 20), "party_id": buyer, "weight": "1", "rate": "40"})
    w.save("stock_adjustment", {"date": date(2026, 12, 20), "place": "bana_store", "lot_id": w.lot("B-032"),
                                "counted": "400", "adjust_reason": "Bag weight short"})  # fmt: skip
    payroll(conn, w)
    bought = w.bora(date=date(2026, 12, 16), lines=[w.line("T-RET", "Tana")])
    w.save("yarn_return", {"date": date(2026, 12, 17), "entry_id": bought, "lot_id": w.lot("T-RET"), "bags": "1",
                           "return_reason": "Wrong count"})  # fmt: skip
    master(conn, "expense_head", {"name": "Electricity bill", "cost_group": "Variable"})
    colour = master(conn, "process_type", {"name": "Dyeing test", "output_stage": "Dyed"})
    master(conn, "design", {"design_no": "D-1", "name": "Check", "process_type_id": colour})
    master(conn, "packing_spec", {"name": "Pack of 4", "piece_length_m": "2.5", "pieces_per_pack": "4"})
    later_documents(conn, w)
    stock_and_money(conn, w)
    return w


def stock_and_money(conn, w) -> None:
    """Opening stock, the stock tools, sales with their gatepass, and the Finance entries."""
    day = date(2026, 12, 26)

    def save(doc_type, **data):
        return w.save(doc_type, {"date": day} | data)

    save("opening_yarn", lines=[{"lot_no": "OY-1", "yarn_type": "Cotton", "count": "30", "use": "Tana",
                                 "total_lbs": "100", "cost_per_lb": "300"}])  # fmt: skip
    save("opening_beams", quality_id=w.quality,
         beams_in=[{"beam_no": "OB-1", "ends": "4788", "length": "1080", "weight": "248"}])  # fmt: skip
    save(
        "opening_than",
        quality_id=w.quality,
        pieces=[{"than_no": f"OT-{n}", "meters": "100", "grade": "A", "cost_per_m": "150"} for n in (1, 2, 3, 4)],
    )
    save("opening_lot", quality_id=w.quality, kind="printed",
         lots=[{"lot_no": "OL-1", "quantity": "100", "grade": "A", "cost_per_unit": "200"}])  # fmt: skip
    save("opening_waste", waste_source="sizing", lbs="10")
    thans = [first(conn, "SELECT id FROM than WHERE than_no=?", f"OT-{n}") for n in (1, 2, 3, 4)]
    lot = first(conn, "SELECT id FROM processed_lot WHERE lot_no='OL-1'")
    save("use_change", lot_id=w.lot("OY-1"), to_use="Bana", lbs="5", change_reason="Short of bana")
    save("than_tool", tool="regrade", than_id=thans[0], new_grade="B", tool_reason="Fault")
    packing = {"lines": [{"item_id": lot, "meters": "10"}], "piece_length_m": "2.5", "pieces_per_pack": "1",
               "pieces": "4", "fents": "0"}  # fmt: skip
    save("inhouse_packing", **packing)
    packed = first(conn, "SELECT id FROM processed_lot WHERE kind='packed'")
    save("unpack", lot_id=packed, units="1", unpack_reason="Wrong size")
    save("waste_disposal", waste_source="sizing", owner="own", lbs="1", action="write_off", disposal_reason="Spoilt")
    buyer = party(conn, "Example Traders", "Buyer", credit_days=30)
    sale = save("sales_invoice", party_id=buyer, lines=[{"item": f"grey|{thans[1]}", "rate": "250"}])
    pass_id = save("dispatch_gatepass", vehicle_no="LES-1", lines=[{"item": f"{sale}|*"}])
    save("gate_left", gatepass_id=pass_id, left_time="10:00")
    save("sales_return", return_reason="Other", lines=[{"item": f"{sale}|grey|{thans[1]}", "quantity": "10"}])
    save("other_sale", party_id=buyer, lines=[{"item": f"tana|{w.lot('OY-1')}", "quantity": "1",
                                              "rate": "300"}])  # fmt: skip
    save("purchase_bill", party_id=w.supplier, head_id=first(conn, "SELECT id FROM expense_head"), amount="100")
    receipt = save("receipt", party_id=buyer, amount="500", account_id=w.account, mode="Cheque", cheque_no="0051")
    save("cheque_status", cheque_id=receipt, status="Cleared")
    save("expense", head_id=first(conn, "SELECT id FROM expense_head"), amount="50", paid_from=w.account)
    cash = master(conn, "account", {"name": "Test Cash Box", "type": "Cash"})
    save("account_transfer", account_id=w.account, to_account_id=cash, amount="20")
    save("cash_closing", account_id=cash, counted="20")
    save("ledger_entry", party_id=buyer, side="debit", amount="10", entry_reason="Correction")
    save("month_lock", month="2026-11", locked=True)


def later_documents(conn, w) -> None:
    """Direct beam, bana issue, beam transfer, client yarn return and the two processing documents."""
    loom = {"loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140"}
    second, third = (master(conn, "loom", loom | {"loom_no": no}) for no in ("L-08", "L-09"))
    w.save("direct_beam", {"date": date(2026, 12, 21), "party_id": w.supplier, "quality_id": w.quality, "rate": "100",
                           "beams_in": [{"beam_no": "DB-1", "ends": "4788", "length": "1080"}]})  # fmt: skip
    w.save("beam_loading", {"date": date(2026, 12, 21), "loom_id": second, "beam_id": w.beam("DB-1")})
    w.save("bana_issue", {"date": date(2026, 12, 22), "loom_id": second, "bana_lot_id": w.lot("B-032"),
                          "bana_lbs": "5"})  # fmt: skip
    w.save("beam_transfer", {"date": date(2026, 12, 23), "loom_id": second, "to_loom_id": third,
                             "move_reason": "Loom fault"})  # fmt: skip
    order = first(conn, "SELECT id FROM document WHERE doc_type='job_order'")
    w.save("client_yarn_return", {"date": date(2026, 12, 23), "order_id": order, "lot_id": w.lot("C-B"), "lbs": "1",
                                  "return_reason": "Not needed"})  # fmt: skip
    dyer = party(conn, "Example Dyer", "Printer", credit_days=15)
    dyeing = first(conn, "SELECT id FROM process_type WHERE name='Dyeing test'")
    than = first(conn, "SELECT t.id FROM than AS t JOIN document AS d ON d.id = t.id WHERE t.loom_id=? "
                       "ORDER BY d.doc_date", w.loom)  # fmt: skip
    issue = w.save("process_issue", {"date": date(2026, 12, 23), "process_type_id": dyeing, "party_id": dyer,
                                     "rate": "10", "lines": [{"item_id": than}]})  # fmt: skip
    w.save("process_receipt", {"date": date(2026, 12, 24), "issue_id": issue, "good": "29", "close": True})


def first(conn, sql, *args):
    return conn.execute(sql, args).fetchone()[0]


def payroll(conn, w) -> None:
    """PY-07 to PY-13: one of every payroll document."""
    salim = master(conn, "employee", {"name": "Salim", "job": "Weaver", "pay_type": "Salary", "rate": "25000",
                                      "joining_date": date(2026, 12, 1)})  # fmt: skip
    day = date(2026, 12, 15)
    w.save("attendance", {"date": day, "lines": [{"employee_id": salim, "attendance_status": "Present"}]})
    advance = w.save("advance", {"date": day, "employee_id": salim, "advance_type": "Advance", "amount": "100",
                                 "paid_from": w.account})  # fmt: skip
    w.save("advance_write_off", {"date": day, "advance_id": advance, "write_off_reason": "Small balance"})
    w.save("earning_adjustment", {"date": day, "employee_id": w.weaver, "amount": "50", "adjust_reason": "Extra"})
    w.save("salary_sheet", {"date": date(2026, 12, 31)})
    w.save("contract_sheet", {"date": date(2026, 12, 31), "period_from": date(2026, 12, 1),
                              "period_to": date(2026, 12, 31)})  # fmt: skip
    w.save("pay_worker", {"date": date(2026, 12, 31), "employee_id": salim, "paid_from": w.account})
    w.save("final_settlement", {"date": date(2026, 12, 31), "employee_id": w.weaver, "paid_from": w.account})


@pytest.fixture
def w(conn):
    return build(conn)


def table(found, title):
    return next(t for t in found.effects if t.title == title)


def test_every_documents_effects_equal_the_posted_rows(w):
    docs = w.conn.execute("SELECT id, doc_type FROM document").fetchall()
    assert {d["doc_type"] for d in docs} == set(TYPES)
    seen = Counter()
    for doc in docs:
        found = detail_service.detail(w.conn, OWNER, Ref("document", doc["id"]))
        assert found.title and found.summary and found.history, doc["doc_type"]
        ids = [doc["id"]]
        ids += [r[0] for r in w.conn.execute("SELECT id FROM document WHERE parent_id=?", (doc["id"],))]
        marks = ",".join("?" * len(ids))
        for title, view in BOOKS.items():
            posted = w.conn.execute(f"SELECT count(*) FROM {view} WHERE source_id IN ({marks})", ids).fetchone()[0]
            assert len(table(found, title).rows) == posted, (doc["doc_type"], title)
            seen[title] += posted
    assert seen["Stock movements"] and seen["Party ledger"] and seen["Cash and bank"] and seen["Gatepass"]


def test_every_posted_row_belongs_to_an_entry_or_master_that_can_be_opened(w):
    for view in BOOKS.values():
        for row in w.conn.execute(f"SELECT DISTINCT source_id FROM {view}"):
            assert detail_service.ref_of(w.conn, row[0]), view


BUILT_LISTS = [
    "operations.bora_entry", "operations.sizing_input", "operations.beam_loading", "operations.doffing",
    "operations.job_work_orders", "finance.make_payment", "inventory.stock_adjustment", "finance.payables",
    "masters.parties", "masters.qualities", "masters.employees", "masters.looms", "masters.expense_heads",
    "masters.accounts", "masters.lists",
]  # fmt: skip


@pytest.mark.parametrize("key", BUILT_LISTS)
def test_a_row_of_each_built_list_opens_its_detail_view(qtbot, w, key):
    page = page_of(window(qtbot, w.conn), key)
    page = page.widget(0) if key == "finance.payables" else page  # What We Owe, beside Purchase Bills
    signal = page.table.doubleClicked if key == "finance.payables" else page.table.clicked
    signal.emit(page.model.index(0, 0))
    assert page.detail is not None and page.detail.isVisible() and page.detail.data.summary


def test_the_lists_inside_tabs_open_detail_views_too(qtbot, w):
    win = window(qtbot, w.conn)
    pages = [
        page_of(win, "operations.sizing_output").received,
        page_of(win, "operations.sizing_output").client,
        page_of(win, "operations.daily_production").entries,
        page_of(win, "operations.loom_status").findChildren(type(page_of(win, "operations.doffing")).__mro__[1])[0],
        page_of(win, "inventory.waste").widget(1),
    ]
    for page in pages:
        page.reload()
        page.table.clicked.emit(page.model.index(0, 0))
        assert page.detail is not None and page.detail.data.summary, page.spec.doc_type


def test_pay_from_a_list_inside_tabs_reaches_make_payment(qtbot, w):
    win = window(qtbot, w.conn)
    page = page_of(win, "operations.sizing_output").received
    page.table.clicked.emit(page.model.index(0, 0))
    assert page.detail.pay_btn.isVisible()
    page.detail.pay_btn.click()
    assert win.current_key() == "finance.make_payment"


def stock_page_of(win, key, tab=None):
    win.open_page(key)
    page = win.page(key)
    for index in tab if isinstance(tab, tuple) else () if tab is None else (tab,):
        page = page.widget(index)
    page.reload()
    return page


@pytest.mark.parametrize(
    ("key", "tab", "first", "number"),
    [
        ("inventory.yarn_stock", None, "Lot No", "yarn_lot"),
        ("inventory.beam_stock", None, "Beam No", "beam"),
        ("inventory.grey_cloth_stock", (0, 1), "Than No", "than"),
    ],
)
def test_a_stock_row_opens_its_own_detail_view_with_its_movements(qtbot, w, key, tab, first, number):
    page = stock_page_of(window(qtbot, w.conn), key, tab)
    page.table.clicked.emit(page.model.index(0, 0))
    view = page.detail
    assert view is not None and view.isVisible() and view.data.ref.kind == number
    assert view.data.summary[0] == (first, page.model.index(0, 0).data())
    column = {"yarn_lot": "lot_id", "beam": "beam_id", "than": "than_id"}[number]
    posted = w.conn.execute(
        f"SELECT count(*) FROM stock_movement_live WHERE {column}=?", (view.data.ref.id,)
    ).fetchone()[0]
    movements = table(view.data, "Stock movements")
    assert posted and len(movements.rows) == posted and all(movements.links)
    assert not view.edit_btn.isVisible() and not view.cancel_btn.isVisible()
    assert any(x.direction == "Made by" for x in view.data.links)
    view.open_ref(movements.links[0])  # each effect line opens the entry that posted it
    assert view.child.data.ref == movements.links[0]


def test_stock_prev_and_next_walk_the_list(qtbot, w):
    page = stock_page_of(window(qtbot, w.conn), "inventory.yarn_stock")
    page.table.activated.emit(page.model.index(0, 0))  # Enter
    view = page.detail
    view.next_btn.click()
    assert view.data.summary[0][1] == page.model.index(1, 0).data()


def test_a_documents_stock_line_opens_the_lot(w):
    bora = w.conn.execute("SELECT id FROM document WHERE doc_type='bora_entry' ORDER BY doc_no").fetchone()[0]
    found = detail_service.detail(w.conn, OWNER, Ref("document", bora))
    assert {r.kind for r in table(found, "Stock movements").links if r} == {"yarn_lot"}


def test_stock_detail_follows_field_visibility(w):
    lot = w.lot("T-031")
    found = detail_service.detail(w.conn, MANAGER, Ref("yarn_lot", lot))
    assert "Value" not in str(found.summary) and "3000" not in str(found.summary)
    FieldService(w.conn, OWNER).set("yarn_stock.balance", "hidden", role="manager")
    found = detail_service.detail(w.conn, MANAGER, Ref("yarn_lot", lot))
    assert "Balance" not in dict(found.summary)
    assert "Quantity" not in table(found, "Stock movements").headers  # it would add up to the balance


def test_links_to_screens_the_role_may_not_open_are_left_out(w):
    viewer = Session.builtin("manager", "m1")
    lot = w.lot("T-031")
    found = detail_service.detail(w.conn, viewer, Ref("yarn_lot", lot))
    for ref in [x for x in table(found, "Stock movements").links if x]:
        row = w.conn.execute("SELECT doc_type FROM document WHERE id=?", (ref.id,)).fetchone()
        assert viewer.permissions.can(TYPES[row[0]].menu)


def test_masters_all_have_a_detail_view(w):
    for entity in masters.MASTERS:
        row = w.conn.execute(f"SELECT id FROM {entity} LIMIT 1").fetchone()
        assert detail_service.detail(w.conn, OWNER, Ref(entity, row[0])).summary, entity
