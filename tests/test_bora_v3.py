"""P6R-09: Bora Entry v3, Bill lbs and Weighed lbs (PRD Part 6 §2.1, F-11, F-12, F-36, CC-01)."""

import json
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow.domain.errors import ValidationError
from stockflow.services import books
from stockflow.services.inventory import stock
from stockflow.services.ops import NeedsConfirmation

D = Decimal
V3_KEYS = ("bill_lbs", "weighed_lbs", "short_excess_lbs", "cost_per_lb")


@pytest.fixture
def w(conn):
    return World(conn)


def short_line(w, weighed="492", **over):
    return w.line("T-031", "Tana", **over) | {"weighed_lbs": weighed}


def total_bill(w):
    return w.conn.execute(
        "SELECT total FROM bill_live WHERE id NOT IN (SELECT bill_id FROM bill_void_live)"
    ).fetchone()[0]


def test_cc01_short_delivery_stock_at_weighed_bill_at_billed(w):
    doc = w.bora(lines=[short_line(w)], driver_name="Aslam", driver_phone="0300-1234567")
    data = w.svc.get(doc)["data"]
    line = data["lines"][0]
    assert (line["bill_lbs"], line["weighed_lbs"], line["short_excess_lbs"]) == ("500", "492", "-8")
    assert data["total_lbs"] == "492" and data["short_excess_lbs"] == "-8" and data["bill_total"] == "150000"
    assert (data["driver_name"], data["driver_phone"]) == ("Aslam", "0300-1234567")
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == 492
    assert D(str(total_bill(w))) == 150000
    assert books.party_balance(w.conn, w.supplier) == -150000


def test_cc01_lot_cost_is_bill_divided_by_weighed_lbs(w):
    doc = w.bora(lines=[short_line(w)])
    assert w.svc.get(doc)["data"]["lines"][0]["cost_per_lb"] == "304.878049"
    row = stock.yarn_stock(w.conn, OWNER)[0]
    assert row["rate_per_lb"] == D("304.878049")
    assert abs(row["value"] - 150000) < D("0.01")


def test_weighed_defaults_to_bill(w):
    line = w.svc.get(w.bora())["data"]["lines"][0]
    assert (line["bill_lbs"], line["weighed_lbs"], line["short_excess_lbs"], line["cost_per_lb"]) == (
        "500", "500", "0", "300")  # fmt: skip


@pytest.mark.parametrize("weighed, warns", [("492", True), ("508", True), ("495", False), ("500", False)])
def test_cc01_warning_above_the_tolerance(w, weighed, warns):
    def save():
        data = {"party_id": w.supplier, "lines": [short_line(w, weighed)]}
        w.save("bora_entry", data, accept_warnings=False)

    if warns:
        with pytest.raises(NeedsConfirmation, match="T-031"):
            save()
    else:
        save()


def test_own_yarn_with_rate_0_is_refused(w):
    with pytest.raises(ValidationError) as error:
        w.bora(lines=[short_line(w, rate="0")])
    assert error.value.field == "rate_per_10"
    assert w.conn.execute("SELECT count(*) FROM document").fetchone()[0] == 0


def test_weighed_lbs_must_be_above_0(w):
    with pytest.raises(ValidationError, match="weighed_lbs"):
        w.bora(lines=[short_line(w, "0")])


def make_v2(w, doc):
    """The entry as version 2 saved it: one weight per line, `total_lbs`, billed as typed."""
    data = w.svc.get(doc)["data"]
    for line in data["lines"]:
        for key in V3_KEYS:
            del line[key]
        line |= {"total_lbs": "492", "amount": "147600"}
    data["bill_total"], data["total_lbs"] = "147600", "492"
    del data["short_excess_lbs"]
    w.conn.execute("UPDATE document SET data=? WHERE id=?", (json.dumps(data), doc))


def test_old_entries_are_unchanged_and_keep_their_bill_when_edited(w):
    doc = w.bora(lines=[w.line("T-031", "Tana")])
    make_v2(w, doc)
    assert stock.yarn_stock(w.conn, OWNER)[0]["rate_per_lb"] == 300
    lines = w.svc.get(doc)["data"]["lines"]
    lines[0] |= {"weighed_lbs": None}  # the screen sends every column
    w.save("bora_entry", w.svc.get(doc)["data"] | {"lines": lines, "notes": "x"}, doc_id=doc, reason="note")
    data = w.svc.get(doc)["data"]
    assert data["bill_total"] == "147600" and data["total_lbs"] == "492"
    lines = data["lines"]
    lines[0] |= {"bags": "6", "weighed_lbs": None}  # new bags: the bill follows the bags again
    w.save("bora_entry", data | {"lines": lines}, doc_id=doc, reason="six bags")
    assert w.svc.get(doc)["data"]["bill_total"] == "180000"
