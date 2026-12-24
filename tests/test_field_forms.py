"""Entry forms apply the Owner's field rules on screen (PRD Part 4 §4.2; PERM-13, PERM-14, CC-68).

Hidden = not on the form (label and grid column too), View only = shown and locked, and a save keeps the stored
value of both.
"""

import json
from datetime import date

import pytest
from ops_support import OWNER, World
from PySide6.QtCore import Qt
from test_operation_pages import cell, page_of, put, window

from stockflow.services import masters
from stockflow.services.field_service import FieldService
from stockflow.ui.pages.master_page import MasterPage
from stockflow.ui.pages.operations import SPECS, BeamEndDialog, SizingOutputPage


@pytest.fixture
def w(conn):
    return World(conn)


def rule(conn, level, *keys):
    for key in keys:
        FieldService(conn, OWNER).set(key, level, role="owner")


def stored(w, doc_id):
    return json.loads(w.conn.execute("SELECT data FROM document WHERE id=?", (doc_id,)).fetchone()[0])


def columns(grid):
    """name -> (shown, editable) of the first line."""
    model = grid.model
    return {
        c.name: (not grid.view.isColumnHidden(n), bool(model.flags(model.index(0, n)) & Qt.ItemFlag.ItemIsEditable))
        for n, c in enumerate(model.columns)
    }


def test_document_form_hides_and_locks_and_keeps_the_stored_values_cc68(qtbot, w):
    order = w.save(
        "job_order",
        {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality, "meters": "1000", "rate": "0.25",
         "rate_basis": "pick_meter", "wastage_pct": "3", "notes": "keep me", "processing_allowed": True},
    )  # fmt: skip
    before = stored(w, order)
    rule(w.conn, "hidden", "job_order.notes", "job_order.processing_allowed")
    rule(w.conn, "view", "job_order.meters", "job_order.wastage_pct")
    page = page_of(window(qtbot, w.conn), "operations.job_work_orders")
    form = page.form
    assert not form.isRowVisible("notes") and not form.isRowVisible("processing_allowed")
    assert form.field("meters").isEnabled()  # required with no default: typed on a new entry (PD-89)
    assert not form.field("wastage_pct").isEnabled()

    page.load(order)
    assert not form.field("meters").isEnabled() and form.isRowVisible("meters")
    put(page, notes="changed", processing_allowed=False, meters="5", wastage_pct="9", reason="new rate", rate="0.30")
    page.save()
    assert page.message.text().startswith("Saved"), page.message.text()
    after = stored(w, order)
    for name in ("notes", "processing_allowed", "meters", "wastage_pct"):
        assert after[name] == before[name], name
    assert after["rate"] == "0.3"


def test_a_hidden_total_leaves_the_form(qtbot, w):
    rule(w.conn, "hidden", "bora_entry.total_lbs")
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    assert not page.summary_shown("total_lbs") and page.summary_shown("total_bags")


def test_line_grid_hides_and_locks_columns_and_keeps_the_stored_values_cc68(qtbot, w):
    w.bora()
    entry = w.sizing_output(w.sizing_input())
    before = stored(w, entry)["beams_in"]
    rule(w.conn, "hidden", "sizing_output.weight")
    rule(w.conn, "view", "sizing_output.length")
    page = SizingOutputPage(w.conn, OWNER, SPECS["sizing_output"])
    qtbot.addWidget(page)
    page.confirm = lambda warnings: True
    page.load(entry)
    seen = columns(page.grid)
    assert seen["weight"][0] is False
    assert seen["beam_no"] == (True, True)
    assert seen["length"] == (True, False)
    assert "Weight" not in page.grid.totals.text()
    put(page, reason="rename a beam")
    cell(page.grid.model, 0, "beam_no", "BM-0201")
    page.save()
    assert page.message.text().startswith("Saved"), page.message.text()
    after = stored(w, entry)["beams_in"]
    assert after[0]["beam_no"] == "BM-0201"
    assert [(b["weight"], b["length"]) for b in after] == [(b["weight"], b["length"]) for b in before]


def test_bora_screen_opens_an_entry_whose_line_total_is_hidden(qtbot, w):
    entry = w.bora()
    rule(w.conn, "hidden", "bora_entry.total_lbs", "bora_entry.weighed_lbs")
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    page.load(entry)
    assert columns(page.grid)["weighed_lbs"][0] is False


def test_shift_grid_applies_rules_and_saves_without_those_values(qtbot, w):
    w.chain_to_loom()
    rule(w.conn, "hidden", "production.stop_reason")
    rule(w.conn, "view", "production.stop_min")
    page = page_of(window(qtbot, w.conn), "operations.daily_production")
    page.date.set_value(date(2026, 12, 10))
    page.shift.set_value("Morning")
    page.load_looms()
    seen = columns(page.grid)
    assert seen["stop_reason"][0] is False
    assert seen["stop_min"] == (True, False)
    assert seen["meters"] == (True, True)
    cell(page.grid.model, 0, "meters", "30")
    page.grid.model.rows[0] |= {"stop_reason": "Power cut", "stop_min": 60}  # what no one can type
    page.save_all()
    assert page.message.text() == "1 saved", page.message.text()
    data = stored(w, w.conn.execute("SELECT id FROM document WHERE doc_type='production'").fetchone()[0])
    assert not data.get("stop_reason") and data.get("stop_min") in (None, "", "0")


def test_production_entry_form_keeps_hidden_values_on_edit_cc68(qtbot, w):
    w.chain_to_loom()
    entry = w.production()
    before = stored(w, entry)
    rule(w.conn, "hidden", "production.stop_reason", "production.weaver_id")
    rule(w.conn, "view", "production.stop_min")
    page = page_of(window(qtbot, w.conn), "operations.daily_production").entries
    page.confirm = lambda warnings: True
    page.load(entry)
    assert not page.form.isRowVisible("stop_reason") and not page.form.isRowVisible("weaver_id")
    assert not page.form.field("stop_min").isEnabled()
    put(page, meters="31", reason="recount")
    page.save()
    assert page.message.text().startswith("Saved"), page.message.text()
    after = stored(w, entry)
    for name in ("stop_reason", "weaver_id", "stop_min"):
        assert after[name] == before[name], name


def test_master_form_locks_a_view_only_field_and_keeps_it(qtbot, w):
    rule(w.conn, "view", "loom.hall", "loom.rpm")
    page = MasterPage(w.conn, OWNER, masters.MASTERS["loom"])
    qtbot.addWidget(page)
    page.load(w.loom)
    assert not page.form.field("hall").isEnabled() and not page.form.field("rpm").isEnabled()
    page.form.field("hall").set_value("Shed 9")
    page.form.field("width_in").set_value("75")
    page.save()
    row = w.conn.execute("SELECT hall, width_in, rpm FROM loom WHERE id=?", (w.loom,)).fetchone()
    assert row["hall"] in (None, "") and str(row["rpm"]) == "140" and str(row["width_in"]) == "75"


def test_rules_that_arrive_or_go_away_while_a_screen_is_open(qtbot, w):
    rule(w.conn, "hidden", "loom.hall")
    page = MasterPage(w.conn, OWNER, masters.MASTERS["loom"])
    qtbot.addWidget(page)
    FieldService(w.conn, OWNER).set("loom.hall", None, role="owner")  # removed by a sync
    page.reload()
    page.load(w.loom)  # no crash: the field was never built
    rule(w.conn, "hidden", "loom.efficiency_target")
    page.reload()
    assert not page.form.isRowVisible("efficiency_target")


def test_beam_finished_dialog_leaves_out_a_hidden_field(qtbot, w):
    dialog = BeamEndDialog(levels={"beam_end": "hidden", "last_than_crosses": "view"})
    qtbot.addWidget(dialog)
    assert dialog.beam_end.isHidden() and not dialog.crosses.isEnabled()
