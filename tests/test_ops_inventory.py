"""P6-14, P6-16, P6-17, P6-19, P6-21: Waste Sale and Stock Adjustment, with the PRD Part 6 examples."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import World, legacy_waste_sale
from test_reconciliation import movement

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import books
from stockflow.services.ops import DocumentService
from stockflow.services.reconciliation import reconcile

D = Decimal
MANAGER = Session.builtin("manager", "u2")


@pytest.fixture
def w(conn):
    legacy_waste_sale(conn)
    world = World(conn)
    world.bora()
    world.sizing_output(world.sizing_input())
    # the PRD example has 23 lbs of waste: the sizing waste is 13.18656, so this much more makes it 23
    movement(conn, "w-extra", "9.81344", place="waste", unit="lbs", waste_source="bana", lot_id=None,
             source_type="production")  # fmt: skip
    return world


def buyer(w):
    from ops_support import party

    return party(w.conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)


def sale(w, **over):
    data = {"date": date(2026, 12, 20), "party_id": buyer(w), "weight": "23", "rate": "40"} | over
    return w.save("waste_sale", data)


def test_waste_sale_example_23_lbs_at_40(w):
    doc = sale(w)
    data = w.svc.get(doc)["data"]
    assert data["amount"] == "920" and [x["source"] for x in data["sources"]] == ["sizing", "bana"]
    assert w.stock("waste") == 0
    assert books.party_balance(w.conn, data["party_id"]) == 920  # they owe us (BR-03)
    bill = w.conn.execute("SELECT direction, total, due_date FROM bill WHERE source_id=?", (doc,)).fetchone()
    assert (bill["direction"], bill["total"], bill["due_date"]) == ("receivable", 920, "2027-01-19")
    gate = w.conn.execute("SELECT direction, returnable FROM gatepass WHERE source_id=?", (doc,)).fetchone()
    assert (gate["direction"], gate["returnable"]) == ("outward", 0)
    assert reconcile(w.conn) == []


def test_waste_sale_blocks_more_than_the_waste_in_stock(w):
    with pytest.raises(ValidationError, match="more than the waste"):
        sale(w, weight="23.1")
    sale(w, weight="10")
    with pytest.raises(ValidationError, match="more than the waste"):
        sale(w, weight="13.1")


def test_waste_sale_received_now_is_cash_in_and_a_receipt(w):
    bank = w.account
    before = books.account_balance(w.conn, bank)
    doc = sale(w, received_now="400", received_into=bank)
    party = w.svc.get(doc)["data"]["party_id"]
    assert books.account_balance(w.conn, bank) == before + 400
    assert books.party_balance(w.conn, party) == 520
    w.svc.cancel(doc, "again")
    with pytest.raises(ValidationError, match="more than the sale"):
        sale(w, weight="10", received_now="401", received_into=bank)
    with pytest.raises(ValidationError, match="received_into"):
        sale(w, weight="10", received_now="10")
    assert reconcile(w.conn) == []


def test_waste_sale_edit_and_cancel_net_to_zero(w):
    doc = sale(w)
    w.save("waste_sale", w.svc.get(doc)["data"] | {"weight": "20"}, doc_id=doc, reason="weighed again")
    assert w.stock("waste") == 3
    w.svc.cancel(doc, "wrong buyer")
    assert w.stock("waste") == 23
    assert books.party_balance(w.conn, buyer(w)) == 0
    assert (
        w.conn.execute(
            "SELECT count(*) FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)",
            (doc,),
        ).fetchone()[0]
        == 0
    )
    assert reconcile(w.conn) == []


def adjust(w, **over):
    data = {"date": date(2026, 12, 20), "place": "bana_store", "lot_id": w.lot("B-032"), "counted": "497",
            "adjust_reason": "Bag weight short"} | over  # fmt: skip
    return w.save("stock_adjustment", data)


def test_adjustment_counted_292_against_295_writes_minus_3(w):
    doc = adjust(w)
    data = w.svc.get(doc)["data"]
    assert (data["system"], data["counted"], data["difference"]) == ("500", "497", "-3")
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 497
    row = w.conn.execute("SELECT source_type, quantity FROM stock_movement WHERE source_id=?", (doc,)).fetchone()
    assert (row["source_type"], row["quantity"]) == ("adjustment", -3)
    w.svc.cancel(doc, "counted twice")
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 500


def test_adjustment_rules(w):
    with pytest.raises(ValidationError, match="adjust_reason"):
        adjust(w, adjust_reason="")
    with pytest.raises(ValidationError, match="nothing to adjust"):
        adjust(w, counted="500")
    with pytest.raises(ValidationError, match="store"):
        adjust(w, lot_id=w.lot("T-031"))  # a tana lot cannot go in the bana store
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).save(
            "stock_adjustment",
            {
                "date": date(2026, 12, 20),
                "place": "waste",
                "waste_source": "bana",
                "counted": "1",
                "adjust_reason": "x",
            },
        )
    doc = adjust(w, place="waste", lot_id=None, waste_source="bana", counted="10")
    assert w.svc.get(doc)["data"]["difference"] == "0.18656"


def test_adjustment_of_cloth_keeps_quality_and_grade(w):
    w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101")})
    w.production()
    than = w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A",
                              "weight_kg": "25"})  # fmt: skip
    adjust(w, place="grey_cloth", lot_id=None, than_id=than, counted="98")
    assert w.stock("grey_cloth", than_id=than) == 98
    row = w.conn.execute("SELECT quality_id, grade FROM stock_movement WHERE source_type='adjustment'").fetchone()
    assert row["grade"] == "A" and row["quality_id"] == w.quality
    assert reconcile(w.conn) == []
