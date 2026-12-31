"""Client, 30 Dec 2026: each Bora Entry line has its own weight unit; stock, price and totals stay in Pounds."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World
from PySide6.QtWidgets import QMessageBox

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.domain.units import to_lbs
from stockflow.services import share_service
from stockflow.services.field_service import FieldService
from stockflow.services.ops import DocumentService
from stockflow.ui.pages.operations import BoraPage


@pytest.fixture(autouse=True)
def no_boxes(monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: None)


@pytest.fixture
def w(conn):
    return World(conn)


def kilo(w, lot_no, use, unit="kg", per_bag="45", **more):
    line = w.line(lot_no, use) | {"weight_unit": unit, "unit_per_bag": per_bag} | more
    del line["lbs_per_bag"]
    return line


def saved(conn, doc):
    return json.loads(conn.execute("SELECT data FROM document WHERE id=?", (doc,)).fetchone()[0])


def stock_lbs(conn, lot_no):
    row = conn.execute(
        "SELECT SUM(CAST(m.quantity AS REAL)) FROM stock_movement m JOIN yarn_lot l ON l.id=m.lot_id WHERE l.lot_no=?",
        (lot_no,),
    ).fetchone()
    return Decimal(str(row[0])).quantize(Decimal("0.000001"))


@pytest.mark.parametrize(
    ("value", "unit", "pounds"),
    [("1", "lb", "1"), ("0.45359237", "kg", "1"), ("453.59237", "g", "1"), ("16", "oz", "1"),
     ("1", "t", "2204.622622"), ("45", "kg", "99.208018")],
)  # fmt: skip
def test_the_conversions(value, unit, pounds):
    assert to_lbs(Decimal(value), unit) == Decimal(pounds)


def test_two_lines_keep_their_own_units_and_everything_is_in_pounds(conn, w):
    doc = w.bora(lines=[w.line("T-1", "Tana") | {"weight_unit": "lb"}, kilo(w, "B-1", "Bana")])
    data = saved(conn, doc)
    tana, bana = data["lines"]
    assert (tana["weight_unit"], tana["lbs_per_bag"], "unit_per_bag" in tana) == ("lb", "100", False)
    assert (bana["weight_unit"], bana["unit_per_bag"], bana["lbs_per_bag"]) == ("kg", "45", "99.208018")
    assert bana["bill_lbs"] == "496.04009" and Decimal(data["total_lbs"]) == Decimal("996.04009")
    assert Decimal(bana["amount"]) == Decimal("148812.027")  # 496.04009 / 10 * 3000
    assert stock_lbs(conn, "B-1") == Decimal("496.040090")
    sent = json.loads(conn.execute("SELECT payload FROM outbox WHERE entity_id=?", (doc,)).fetchone()[0])
    assert [x["weight_unit"] for x in sent["data"]["lines"]] == ["lb", "kg"]  # queued offline as typed


def test_saving_an_entry_again_converts_nothing_twice(conn, w):
    doc = w.bora(lines=[kilo(w, "B-1", "Bana", unit_weighed="224")])
    first = saved(conn, doc)["lines"][0]
    for _ in range(2):
        entry = w.svc.get(doc)
        w.svc.save("bora_entry", entry["data"], doc_id=doc, based_on=entry["revision"], reason="again",
                   accept_warnings=True)  # fmt: skip
    assert saved(conn, doc)["lines"][0] == first
    assert first["weighed_lbs"] == str(to_lbs(Decimal("224"), "kg")) and first["unit_weighed"] == "224"


def test_a_line_saved_before_units_is_in_pounds(conn, w):
    doc = w.bora()
    data = saved(conn, doc)
    for line in data["lines"]:
        del line["weight_unit"]
    conn.execute("UPDATE document SET data=? WHERE id=?", (json.dumps(data), doc))
    entry = w.svc.get(doc)
    w.svc.save("bora_entry", entry["data"], doc_id=doc, based_on=entry["revision"], reason="x", accept_warnings=True)
    assert [(x["weight_unit"], x["lbs_per_bag"]) for x in saved(conn, doc)["lines"]] == [("lb", "100")] * 2


def test_an_unknown_unit_or_a_pounds_figure_under_another_unit_is_refused(conn, w):
    with pytest.raises(ValidationError, match="weight_unit"):
        w.bora(lines=[w.line("T-1", "Tana") | {"weight_unit": "stone"}])
    with pytest.raises(ValidationError, match="required"):
        w.bora(lines=[w.line("T-1", "Tana") | {"weight_unit": "kg"}])


def test_the_form_changes_one_line_only_and_reopens_with_the_typed_values(qtbot, conn, w):
    page = BoraPage(conn, OWNER)
    qtbot.addWidget(page)
    model = page.grid.model
    names = [c.name for c in model.columns]

    def put(row, name, value):
        assert model.setData(model.index(row, names.index(name)), value), name

    for row, (lot, use, unit) in enumerate((("T-1", "Tana", "lb"), ("B-1", "Bana", "kg"))):
        page.grid.add_line()
        assert model.rows[row]["weight_unit"] == "lb"  # the default
        for name, value in (("yarn_type", "Cotton"), ("count", "30"), ("use", use), ("lot_no", lot), ("bags", "5"),
                            ("lbs_per_bag", "45"), ("rate_per_10", "3000")):  # fmt: skip
            put(row, name, value)
        put(row, "weight_unit", unit)
    page.form.field("party_id").set_value(w.supplier)
    page.form.field("date").set_value(date(2026, 12, 1))
    assert model.rows[1]["bill_lbs"] == Decimal("496.04009")  # the preview converts
    doc = w.save("bora_entry", page.data())
    page.load(doc)
    assert [(r["weight_unit"], r["lbs_per_bag"]) for r in model.rows] == [("lb", Decimal("45")), ("kg", Decimal("45"))]
    put(0, "weight_unit", "g")
    assert [r["weight_unit"] for r in model.rows] == ["g", "kg"]
    lines = page.data()["lines"]
    assert lines[0]["unit_per_bag"] == Decimal("45") and "lbs_per_bag" not in lines[0]
    assert model.rows[0]["bill_lbs"] == 5 * to_lbs(Decimal("45"), "g")
    assert model.rows[1]["bill_lbs"] == Decimal("496.04009")


def test_the_message_says_what_was_typed(conn, w):
    doc = w.bora(lines=[kilo(w, "B-1", "Bana")])
    text = share_service.message(conn, OWNER, doc, "https://x", 1)
    assert "496.04 Pounds" in text and "45 kg per bag" in text


def test_hiding_the_bag_weight_hides_what_was_typed_too(conn, w):
    doc = w.bora(lines=[kilo(w, "B-1", "Bana")])
    FieldService(conn, OWNER).set("bora_entry.lbs_per_bag", "hidden", role="manager")
    line = DocumentService(conn, Session.builtin("manager", "u2")).get(doc)["data"]["lines"][0]
    assert "lbs_per_bag" not in line and "unit_per_bag" not in line and line["weight_unit"] == "kg"


def test_a_weight_in_tonnes_is_not_rounded_on_screen(qtbot, conn, w):
    page = BoraPage(conn, OWNER)
    qtbot.addWidget(page)
    model = page.grid.model
    names = [c.name for c in model.columns]
    page.grid.add_line()
    cell = model.index(0, names.index("lbs_per_bag"))
    assert model.setData(cell, "0.0453")
    assert model.data(cell) == "0.0453"
    assert model.setData(cell, "100") and model.data(cell) == "100.00"
