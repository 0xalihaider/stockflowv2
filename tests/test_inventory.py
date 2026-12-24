"""P6-01 to P6-12: Inventory reads. Every figure is a sum of stock movements (INV-01), with the PRD Part 6 examples."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.permissions import Permissions
from stockflow.domain.session import Session
from stockflow.services import reconciliation
from stockflow.services.inventory import StockFilter, stock

D = Decimal
MANAGER = Session.builtin("manager", "u2")
TODAY = date(2026, 12, 20)


@pytest.fixture
def w(conn):
    return World(conn)


def q(value, places="0.1"):
    return D(value).quantize(D(places))


def card(cards, key):
    return next(c for c in cards if c["key"] == key)


def test_summary_after_the_purchase_example(w):
    w.bora()
    w.sizing_output(w.sizing_input())
    cards = stock.summary(w.conn, OWNER)
    assert q(card(cards, "tana")["value"]) == 38  # T-031: 500 - 500 + 38
    assert card(cards, "bana")["value"] == D("500")
    assert card(cards, "at_sizing")["value"] == 0
    ready = card(cards, "ready_beams")
    assert (ready["value"], ready["second"]) == (2, 2160)  # two beams of 1,080 m
    assert card(cards, "on_loom")["value"] == 0 and card(cards, "grey_cloth")["value"] == 0
    assert q(card(cards, "waste")["value"]) == D("13.2")


def test_summary_follows_the_loom_chain_and_the_owner_filter(w):
    _, _ = w.chain_to_loom()
    w.production()
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A", "weight_kg": "25"})
    cards = stock.summary(w.conn, OWNER)
    assert card(cards, "ready_beams")["value"] == 1 and card(cards, "ready_beams")["second"] == 1080
    assert card(cards, "grey_cloth")["value"] == 100
    assert card(cards, "on_loom")["value"] == D("1080") - D("32.4") - 0  # tana used by the 30 m example entry
    assert card(stock.summary(w.conn, OWNER, StockFilter(owner=w.client)), "grey_cloth")["value"] == 0
    assert card(stock.summary(w.conn, OWNER, StockFilter(owner="own")), "grey_cloth")["value"] == 100


def test_stock_value_needs_view_costs_profit(w):
    w.bora()
    own = stock.summary(w.conn, OWNER)
    value = card(own, "value")
    assert value["value"] == D("300000")  # 1000 lbs at Rs 300 per lb; beam and cloth cost wait for the Cost Sheet
    assert value["partial"] is False  # no cloth or beams in stock that are still without a cost
    assert all(c["key"] != "value" for c in stock.summary(w.conn, MANAGER))


def test_a_role_without_the_screen_is_refused(w):
    nobody = Session("u9", "Nobody", "custom", Permissions.of([]))
    for call in (stock.summary, stock.yarn_stock, stock.beam_stock, stock.waste_by_source, stock.grey_cloth_by_than):
        with pytest.raises(PermissionDenied):
            call(w.conn, nobody)
    with pytest.raises(PermissionDenied):
        stock.movements(w.conn, nobody)


def test_yarn_stock_t031_and_b032(w):
    w.bora()
    w.sizing_output(w.sizing_input())
    rows = {r["lot_no"]: r for r in stock.yarn_stock(w.conn, OWNER, today=TODAY)}
    t = rows["T-031"]
    assert (t["received"], t["sent"], t["returned"], t["issued"], t["adjusted"], t["balance"]) == (
        500, 500, 38, 0, 0, 38)  # fmt: skip
    assert t["rate_per_lb"] == 300 and t["value"] == 11400 and t["days"] == 19 and not t["negative"]
    assert rows["B-032"]["balance"] == 500


def test_yarn_stock_without_cost_rights_has_no_rate_or_value(w):
    w.bora()
    rows = stock.yarn_stock(w.conn, MANAGER, today=TODAY)
    assert rows and all("rate_per_lb" not in r and "value" not in r for r in rows)


def test_yarn_stock_filters_and_flags_a_negative_row(w):
    w.bora()
    lot = w.lot("B-032")
    w.conn.execute(
        "INSERT INTO stock_movement (id, move_date, place, lot_id, owner, quantity, unit, source_type, source_id, "
        "source_no, created_at) VALUES ('m-x', '2026-12-12', 'bana_store', ?, 'own', '-600', 'lbs', 'production', "
        "'s-x', 'PR-X', '2026-12-12T00:00:00')",
        (lot,),
    )
    rows = stock.yarn_stock(w.conn, OWNER, StockFilter(lot_id=lot), today=TODAY)
    assert [r["lot_no"] for r in rows] == ["B-032"] and rows[0]["negative"] and rows[0]["balance"] == -100
    assert [r["lot_no"] for r in stock.yarn_stock(w.conn, OWNER, StockFilter(count="40"), today=TODAY)] == []
    early = stock.yarn_stock(w.conn, OWNER, StockFilter(date_to=date(2026, 11, 30)), today=TODAY)
    assert all(r["balance"] == 0 for r in early)


def test_beam_stock_statuses_and_meters_left(w):
    so, load = w.chain_to_loom()
    w.production()
    rows = {r["beam_no"]: r for r in stock.beam_stock(w.conn, OWNER)}
    on = rows["BM-0101"]
    assert on["status"] == "On loom L-07" and on["meters_left"] == D("1047.6")
    assert on["expected_cloth"].quantize(D("0.1")) == (D("1047.6") / D("1.08")).quantize(D("0.1"))
    ready = rows["BM-0102"]
    assert ready["status"] == "Ready" and ready["meters_left"] == 1080 and ready["length"] == 1080
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "30", "grade": "A"})  # P6R-16
    w.save("beam_finish", {"date": date(2026, 12, 20), "load_id": load})
    assert {r["beam_no"]: r["status"] for r in stock.beam_stock(w.conn, OWNER)}["BM-0101"] == "Finished"


def test_grey_cloth_both_views_agree(w):
    w.chain_to_loom()
    w.production()
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A", "weight_kg": "25"})
    by_quality = stock.grey_cloth_by_quality(w.conn, OWNER)
    by_than = stock.grey_cloth_by_than(w.conn, OWNER, today=TODAY)
    assert [(r["grade"], r["thans"], r["meters"]) for r in by_quality] == [("A", 1, 100)]
    assert len(by_than) == 1 and by_than[0]["status"] == "In stock" and by_than[0]["meters"] == 100
    assert by_than[0]["days"] == 9 and by_than[0]["loom_no"] == "L-07" and by_than[0]["beam_no"] == "BM-0101"
    assert sum(r["meters"] for r in by_quality) == sum(r["meters"] for r in by_than if r["status"] == "In stock")
    assert not [f for f in reconciliation.reconcile(w.conn) if f.rule == "INV-R5"]


def test_waste_stock_by_source(w):
    w.bora()
    w.sizing_output(w.sizing_input())
    rows = {r["source"]: r for r in stock.waste_by_source(w.conn, OWNER)}
    assert q(rows["sizing"]["in_lbs"]) == D("13.2") and q(rows["sizing"]["balance"]) == D("13.2")
    assert rows["bana"]["balance"] == 0 and rows["beam_ends"]["balance"] == 0


def test_movement_history_lists_every_plus_and_minus_with_its_source(w):
    w.bora()
    doc = w.sizing_input()
    rows, total = stock.movements(w.conn, OWNER, StockFilter(), 0, 50)
    sources = [r["source"] for r in rows]
    assert total == len(rows) and "Bora" in sources and "Sizing In" in sources
    sizing = [r for r in rows if r["source"] == "Sizing In" and r["place"] == "At sizing"]
    assert sizing[0]["quantity"] == 500 and sizing[0]["reference"] == "SI-001" and sizing[0]["source_id"] == doc
    w.svc.cancel(doc, "not sent")
    after, _ = stock.movements(w.conn, OWNER, StockFilter(), 0, 50)
    assert sum(r["quantity"] for r in after if r["place"] == "At sizing") == 0  # the reversal is listed too
    only, _ = stock.movements(w.conn, OWNER, StockFilter(places=("tana_store",), lot_id=w.lot("T-031")), 0, 50)
    assert {r["place"] for r in only} == {"Tana store"}
    first, _ = stock.movements(w.conn, OWNER, StockFilter(), 0, 2)
    assert len(first) == 2
