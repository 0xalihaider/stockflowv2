"""Acceptance tests of Phase OP (ROADMAP OP-01 to OP-12, 14, 15). The server halves are in zz_parity_test.sql.
OP-15's checks are each broken and flagged in test_integrity.py."""

from datetime import date

import pytest
from ops_support import OWNER, World, master
from payroll_support import D
from test_operation_pages import add_line, page_of, put, window  # noqa: F401

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import books
from stockflow.services.feature_service import FeatureService
from stockflow.services.ops import DocumentService, queries, service

MANAGER = Session.builtin("manager", "m1")
DAY = date(2026, 12, 9)


@pytest.fixture
def w(conn):
    return World(conn)


def on(conn, key, value=True):
    FeatureService(conn, OWNER).set(key, value)


def totals(conn):
    """What every book adds up to; a cancel must bring these back."""
    out = {}
    for table, columns in (
        ("stock_movement", ("quantity",)),
        ("ledger_line", ("debit", "credit")),
        ("cash_line", ("money_in", "money_out")),
        ("bill_allocation", ("amount",)),
    ):
        for column in columns:
            rows = conn.execute(f"SELECT {column} FROM {table}")  # noqa: S608
            out[table, column] = sum((D(str(r[0] or 0)) for r in rows), D(0))
    return out["stock_movement", "quantity"], (
        out["ledger_line", "debit"] - out["ledger_line", "credit"],
        out["cash_line", "money_in"] - out["cash_line", "money_out"],
        out["bill_allocation", "amount"],
    )


def bill(conn, entry):
    row = conn.execute("SELECT id FROM bill_live WHERE source_id=?", (entry,)).fetchone()
    return books.bill_state(conn, row[0], DAY).balance


def give_back(w, entry, **more):
    data = {"date": DAY, "entry_id": entry, "lot_id": w.lot("T-031"), "lbs": "100", "return_reason": "Wrong count"}
    return w.save("yarn_return", data | more)


def refused_to_manager(conn, doc):
    with pytest.raises(PermissionDenied):
        DocumentService(conn, MANAGER).cancel(doc, "no")


# -- OP-02 to OP-04: Yarn Purchase Return --------------------------------------------------------------------------
def test_op02_the_return_is_a_debit_that_takes_down_the_bill_cc02(w):
    entry = w.bora(lines=[w.line("T-031", "Tana", rate="6000")])
    before, ledger = bill(w.conn, entry), books.party_balance(w.conn, w.supplier)
    out = w.svc.get(give_back(w, entry))["data"]
    assert D(out["amount"]) == 60000
    assert bill(w.conn, entry) == before - 60000
    assert books.party_balance(w.conn, w.supplier) == ledger + 60000


def test_op02_a_paid_bill_leaves_a_supplier_advance_cc02(w):
    entry = w.bora(lines=[w.line("T-031", "Tana", rate="6000")], paid_now="300000", paid_from=w.account)
    give_back(w, entry)
    assert bill(w.conn, entry) == 0 and books.party_balance(w.conn, w.supplier) == 60000


def test_op02_client_yarn_and_more_than_the_lot_are_refused(w):
    entry = w.bora()
    with pytest.raises(ValidationError, match="in store"):
        give_back(w, entry, lbs="501")
    order = w.save("job_order", {"date": DAY, "party_id": w.client, "quality_id": w.quality, "meters": "100",
                                 "rate": "1"})  # fmt: skip
    theirs = w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-1", "Bana", rate="0")])
    with pytest.raises(ValidationError, match="client yarn"):
        give_back(w, theirs, lot_id=w.lot("C-1"))


def test_op02_a_failed_save_leaves_nothing(w, monkeypatch):
    entry, before = w.bora(), totals(w.conn)

    def boom(*a, **k):
        raise RuntimeError("power cut")

    monkeypatch.setattr(service, "audit", boom)
    with pytest.raises(RuntimeError):
        give_back(w, entry)
    assert totals(w.conn) == before


def test_op04_cancel_nets_every_book(w):
    entry = w.bora(paid_now="1000", paid_from=w.account)
    before = totals(w.conn)
    back = give_back(w, entry)
    with pytest.raises(ValidationError, match="reason"):
        w.svc.cancel(back, "")
    refused_to_manager(w.conn, back)
    w.svc.cancel(back, "kept")
    assert totals(w.conn) == before


def test_op03_the_page_offers_own_lots_with_a_balance(qtbot, conn, w):
    entry = w.bora()
    give_back(w, entry, lbs="500")  # the tana lot is now empty
    page = page_of(window(qtbot, conn), "operations.purchase_return")
    put(page, party_id=w.supplier)
    put(page, entry_id=entry)
    lot = page.form.field("lot_id")
    lot.set_value(w.lot("B-032"))
    assert lot.value() == w.lot("B-032")
    assert [key for key, _ in queries.return_lots(conn, entry)] == [w.lot("B-032")]
    put(page, date=DAY, lbs="50", return_reason="x")
    page.save()
    assert "pending" in [page.model.row(i).get("sync_state") for i in range(page.model.rowCount())] or conn.execute(
        "SELECT count(*) FROM document WHERE doc_type='yarn_return' AND sync_state='pending'").fetchone()[0] == 2  # fmt: skip  # noqa: E501


# -- OP-05 to OP-08: Direct Beam Receipt ---------------------------------------------------------------------------
def receive(w, party, numbers=("DB-1",), **more):
    data = {"date": DAY, "party_id": party, "quality_id": w.quality,
            "beams_in": [{"beam_no": n, "length": "900"} for n in numbers]}  # fmt: skip
    return w.save("direct_beam", data | more)


def test_op06_bought_beams_post_stock_and_a_bill_client_beams_no_bill_cc07(w):
    on(w.conn, "direct_beam_receipt")
    bought = receive(w, w.sizer, ("DB-1", "DB-2"), rate="15000")
    assert w.stock("beams_ready", beam_id=w.beam("DB-1")) == 1 and bill(w.conn, bought) == 30000
    theirs = receive(w, w.client, ("DB-3",))
    assert w.svc.get(theirs)["data"]["owner"] == "client"
    assert not w.conn.execute("SELECT 1 FROM bill_live WHERE source_id=?", (theirs,)).fetchone()


def test_op06_a_duplicate_beam_number_is_refused_cc08(w):
    on(w.conn, "direct_beam_receipt")
    receive(w, w.sizer)
    with pytest.raises(ValidationError, match="DB-1"):
        receive(w, w.sizer)


def test_op07_the_menu_goes_with_the_switch(qtbot, conn, w):
    on(conn, "direct_beam_receipt", False)
    assert "operations.direct_beam_receipt" not in window(qtbot, conn)._items
    with pytest.raises(ValidationError):
        receive(w, w.sizer)
    on(conn, "direct_beam_receipt")
    assert "operations.direct_beam_receipt" in window(qtbot, conn)._items


def test_op08_cancel_nets_and_is_blocked_while_loaded(w):
    on(w.conn, "direct_beam_receipt")
    before = totals(w.conn)
    doc = receive(w, w.sizer, rate="15000")
    load = w.save("beam_loading", {"date": DAY, "loom_id": w.loom, "beam_id": w.beam("DB-1")})
    number = w.conn.execute("SELECT doc_no FROM document WHERE id=?", (load,)).fetchone()[0]
    with pytest.raises(ValidationError, match=number):
        w.svc.cancel(doc, "wrong")
    w.svc.cancel(load, "wrong")
    refused_to_manager(w.conn, doc)
    w.svc.cancel(doc, "wrong")
    assert totals(w.conn) == before


# -- OP-09, OP-10: Beam Transfer -------------------------------------------------------------------------------------
def second_loom(conn):
    return master(conn, "loom", {"loom_no": "L-08", "loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140"})


def loads(conn):
    return [r[0] for r in conn.execute("SELECT loom_id FROM beam_load WHERE finished_on IS NULL")]


def test_op09_the_beam_moves_with_its_meters_and_no_stock_leaves_on_loom_cc09(w):
    w.chain_to_loom()
    to = second_loom(w.conn)
    total = w.stock("on_loom", beam_id=w.beam("BM-0101"))
    doc = w.save("beam_transfer", {"date": DAY, "loom_id": w.loom, "to_loom_id": to, "move_reason": "Breakdown"})
    out = w.svc.get(doc)["data"]
    assert (out["loom_id"], out["to_loom_id"], D(out["meters_left"])) == (w.loom, to, total)
    assert loads(w.conn) == [to]
    assert w.stock("on_loom", beam_id=w.beam("BM-0101")) == total
    assert w.stock("on_loom", loom_id=w.loom, beam_id=w.beam("BM-0101")) == 0
    w.svc.cancel(doc, "wrong loom")
    assert loads(w.conn) == [w.loom]


def test_op10_transfer_from_the_loom_tile(qtbot, conn, w):
    from stockflow.ui.pages.operations import loom_entry

    w.chain_to_loom()
    to = second_loom(conn)
    board = page_of(window(qtbot, conn), "operations.loom_status")
    dialog = loom_entry(board, conn, OWNER, "beam_transfer", loom_id=w.loom)
    page = dialog.findChild(type(dialog.layout().itemAt(0).widget()))
    page.confirm = lambda warnings: True
    put(page, date=DAY, loom_id=w.loom, to_loom_id=to, move_reason="Breakdown")
    page.save()
    assert loads(conn) == [to], page.message.text()
    [doc] = [r[0] for r in conn.execute("SELECT id FROM document WHERE doc_type='beam_transfer'")]
    w.svc.cancel(doc, "wrong")
    assert loads(conn) == [w.loom]


# -- OP-11, OP-12: Bana Issue --------------------------------------------------------------------------------------
def issue(w, lot="B-032", **more):
    data = {"date": DAY, "loom_id": w.loom, "bana_lot_id": w.lot(lot), "bana_lbs": "20"}
    return w.save("bana_issue", data | more)


def test_op11_bana_issue_moves_the_yarn_and_checks_the_count(w):
    w.chain_to_loom()
    on(w.conn, "daily_production", False)
    w.bora(lines=[w.line("B-040", "Bana", count="40")])
    with pytest.raises(ValidationError):
        issue(w, "B-040")
    store = w.stock("bana_store", lot_id=w.lot("B-032"))
    issue(w)
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == store - 20
    assert w.stock("on_loom_bana", loom_id=w.loom) == 20
    on(w.conn, "daily_production")
    assert w.stock("on_loom_bana", loom_id=w.loom) == 20  # the old rows stay


def test_op11_the_menu_and_button_follow_the_switch(qtbot, conn, w):
    on(conn, "daily_production", False)
    win = window(qtbot, conn)
    assert "operations.daily_production" not in win._items
    board = page_of(win, "operations.loom_status").widget(0)
    assert not board.entry_buttons["bana_issue"].isHidden()


def test_op12_issue_and_cancel_from_the_page(qtbot, conn, w):
    from stockflow.ui.pages.operations import loom_entry

    w.chain_to_loom()
    on(conn, "daily_production", False)
    board = page_of(window(qtbot, conn), "operations.loom_status")
    dialog = loom_entry(board, conn, OWNER, "bana_issue", loom_id=w.loom)
    page = dialog.layout().itemAt(0).widget()
    page.confirm = lambda warnings: True
    put(page, date=DAY, loom_id=w.loom, bana_lot_id=w.lot("B-032"), bana_lbs="15")
    page.save()
    [(doc, state)] = conn.execute("SELECT id, sync_state FROM document WHERE doc_type='bana_issue'").fetchall()
    assert state == "pending"
    w.svc.cancel(doc, "not sent")
    assert w.stock("on_loom_bana", loom_id=w.loom) == 0


# -- OP-14: Client Yarn Return -------------------------------------------------------------------------------------
def test_op14_the_order_closes_only_when_no_yarn_is_held(w):
    order_data = {"date": DAY, "party_id": w.client, "quality_id": w.quality, "meters": "100", "rate": "1"}
    order = w.save("job_order", order_data)
    w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-1", "Bana", rate="0")])
    close = lambda: w.svc.save("job_order", order_data | {"closed": True}, doc_id=order, reason="done",  # noqa: E731
                               accept_warnings=True)  # fmt: skip
    with pytest.raises(ValidationError):
        close()
    gone = {"date": DAY, "order_id": order, "lot_id": w.lot("C-1"), "return_reason": "left over"}
    w.save("client_yarn_return", gone | {"lbs": "200"})
    assert w.stock("bana_store", lot_id=w.lot("C-1"), owner="client") == 300
    w.save("client_yarn_return", gone | {"lbs": "300"})
    close()
