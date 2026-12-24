"""Sizing Input v3 (P6R-11, PRD Part 6 §2.3): several lots, challan print, status."""

from datetime import date

import pytest
from ops_support import OWNER, World, party
from PySide6.QtCore import Qt

from stockflow.domain.errors import ValidationError
from stockflow.services.inventory import stock
from stockflow.ui import challan
from stockflow.ui.pages.operations import PAGES


@pytest.fixture
def w(conn):
    return World(conn)


def _two_lots(w, **second):
    w.bora()
    w.bora(date=date(2026, 12, 2), lines=[w.line("T-033", "Tana", bags="3") | second.pop("line", {})], **second)
    return [{"lot_id": w.lot("T-031"), "bags": "5"}, {"lot_id": w.lot("T-033"), "bags": "3"}]


def _input(w, lines, **over):
    return w.sizing_input(lot_id=None, bags=None, weight=None, lines=lines, **over)


def _data(w, doc_id):
    return w.svc.get(doc_id)["data"]


def _status(w, doc_id):
    return next(r for r in w.svc.entries("sizing_input") if r["id"] == doc_id)["status_text"]


def test_cc04_two_lots_of_one_count_each_reduced_and_beams_link_to_all(w):
    si = _input(w, _two_lots(w), vehicle_no="LES-4521")
    t31, t33 = w.lot("T-031"), w.lot("T-033")
    assert (w.stock("tana_store", lot_id=t31), w.stock("tana_store", lot_id=t33)) == (0, 0)
    assert w.stock("at_sizing", lot_id=t31, sizing_input_id=si) == 500
    assert w.stock("at_sizing", lot_id=t33, sizing_input_id=si) == 300
    assert (_data(w, si)["weight"], _data(w, si)["bags"]) == ("800", "8")
    assert sum(u.startswith("lot:") for u in w.svc.get(si)["uses"]) == 2
    w.sizing_output(si)  # beams 448.813..., 38 returned, the rest is waste
    beams = stock.beam_stock(w.conn, OWNER)
    assert [b["lot_no"] for b in beams] == ["T-031, T-033"] * 2
    only_second = stock.beam_stock(w.conn, OWNER, stock.StockFilter(lot_id=t33))
    assert len(only_second) == 2
    # FIFO by line: beams and most of the return come from the first lot, nothing is left at sizing
    assert w.stock("at_sizing", lot_id=t31) == 0 and w.stock("at_sizing", lot_id=t33) == 0
    assert w.stock("tana_store", lot_id=t31) + w.stock("tana_store", lot_id=t33) == 38


def test_cc04_partial_receipts_split_across_lots(w):
    si = _input(w, _two_lots(w), beams="3")
    one = [{"beam_no": "BM-1", "length": "1080"}]
    two = [{"beam_no": "BM-2", "length": "1080"}, {"beam_no": "BM-3", "length": "1080"}]
    w.sizing_output(si, beams_in=one, returned="0", close=False)
    assert w.stock("at_sizing", lot_id=w.lot("T-033")) == 300
    w.sizing_output(si, beams_in=two, returned="0", close=False)
    assert w.stock("at_sizing", lot_id=w.lot("T-031")) == 0
    assert 0 < w.stock("at_sizing", lot_id=w.lot("T-033")) < 300


@pytest.mark.parametrize(
    "second",
    [{"line": {"count": "20"}}, {"line": {"yarn_type": "Polyester"}}, {"owner": "client"}],
    ids=["count", "yarn type", "owner"],
)
def test_cc04_mixed_lots_refused(w, second):
    if second.get("owner"):
        second = {"owner": "client", "party_id": w.client, "line": {"rate_per_10": "0"}}
    lines = _two_lots(w, **second)
    with pytest.raises(ValidationError, match="same count, yarn type and owner"):
        _input(w, lines)
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == 500


def test_two_owners_of_client_yarn_refused(w):
    w.bora()
    other = party(w.conn, "Second Client", "Job Work Client")
    for lot, who in (("C-1", w.client), ("C-2", other)):
        w.bora(party_id=who, owner="client", lines=[w.line(lot, "Tana", rate="0")])
    with pytest.raises(ValidationError, match="same count, yarn type and owner"):
        _input(w, [{"lot_id": w.lot("C-1"), "bags": "1"}, {"lot_id": w.lot("C-2"), "bags": "1"}])


def test_each_lot_needs_its_own_balance_and_is_named_once(w):
    lines = _two_lots(w)
    with pytest.raises(ValidationError, match="more than the lot balance"):
        _input(w, [lines[0], {"lot_id": w.lot("T-033"), "weight": "301"}])
    with pytest.raises(ValidationError, match="twice"):
        _input(w, [lines[0], lines[0]])
    with pytest.raises(ValidationError, match="add a yarn lot"):
        _input(w, [])


def test_old_one_lot_entry_is_unchanged(w):
    w.bora()
    si = w.sizing_input()
    # an entry saved before this step has no "lines" and its output no "lot_ids"
    w.conn.execute("UPDATE document SET data=json_remove(data, '$.lines') WHERE id=?", (si,))
    before = _data(w, si)
    so = w.sizing_output(si)
    w.conn.execute("UPDATE document SET data=json_remove(data, '$.lot_ids') WHERE id=?", (so,))
    assert _data(w, si) == before
    assert [b["lot_no"] for b in stock.beam_stock(w.conn, OWNER)] == ["T-031", "T-031"]
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == 38


def test_status_open_partly_received_closed(w):
    w.bora()
    si = w.sizing_input()
    assert _status(w, si) == "Open"
    w.sizing_output(si, beams_in=[{"beam_no": "BM-1", "length": "1080"}], returned="0", close=False)
    assert _status(w, si) == "Partly received"
    w.sizing_output(si, beams_in=[{"beam_no": "BM-2", "length": "1080"}], returned="0")
    assert _status(w, si) == "Closed"


def _page(qtbot, w):
    page = PAGES["operations.sizing_input"](w.conn, OWNER)
    qtbot.addWidget(page)
    page.confirm = lambda warnings: True
    return page


def test_screen_takes_several_lots_and_prints_the_challan_with_vehicle(qtbot, w, tmp_path):
    lines = _two_lots(w)
    page = _page(qtbot, w)
    for name, value in (("date", date(2026, 12, 3)), ("party_id", w.sizer), ("quality_id", w.quality),
                        ("beam_length", "1080"), ("beams", "2"), ("rate", "20000"), ("vehicle_no", "LES-4521"),
                        ("driver_name", "Aslam <A>")):  # fmt: skip
        page.form.field(name).set_value(value)
    for line in lines:
        page.grid.add_line()
        row = page.grid.model.rowCount() - 1
        for name, value in line.items():
            column = [c.name for c in page.grid.model.columns].index(name)
            assert page.grid.model.setData(page.grid.model.index(row, column), value, Qt.ItemDataRole.EditRole)
    assert page.summary_text("weight") == "800.00" and page.summary_text("count") == "30"
    assert page.print_btn.isHidden()
    page.save()
    assert page.message.text() == "Saved SI-001", page.message.text()
    page.load(page.model.row(0)["id"])
    assert not page.print_btn.isHidden()
    assert [r["weight"] for r in page.grid.model.rows] == [None, None]  # follows the bags on an edit
    html = challan.html_of(page.challan_data())
    for wanted in ("Sizing Challan", "SI-001", "Example Sizing", "T-031", "T-033", "500.00", "300.00", "800.00",
                   "LES-4521", "Aslam &lt;A&gt;", "76×68"):  # fmt: skip
        assert wanted in html, wanted
    assert "20,000" not in html and "20000" not in html  # no rate on paper that leaves the factory
    out = tmp_path / "challan.pdf"
    page.print_challan(to_pdf=out)
    assert out.stat().st_size > 500
    page.form.field("reason").set_value("wrong")
    page.cancel_entry()
    page.doc_id = page.model.row(0)["id"]
    assert page.challan_data() is None  # a cancelled entry is not printed
