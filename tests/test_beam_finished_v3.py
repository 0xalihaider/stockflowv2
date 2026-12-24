"""P6R-16: Beam Finished v3 (PRD Part 6 §2.6, Part 16 F-18, F-50; BR-26, INV-12, INV-R3, INV-R4, INV-R6,
CC-10, CC-11, PD-74). The golden beam BM-0101: 1,000 m doffed, 205 lbs of bana issued."""

from datetime import date

import pytest
from ops_support import OWNER, D, World
from test_operation_pages import page_of, window

from stockflow.domain.errors import ValidationError
from stockflow.services import masters, reconciliation
from stockflow.services.feature_service import apply_server_row
from stockflow.services.ops import NeedsConfirmation, queries
from stockflow.services.settings_service import SettingsService
from stockflow.ui.pages.operations import BeamEndDialog

DAY = date(2026, 12, 11)
FINISH = date(2026, 12, 20)


@pytest.fixture
def w(conn):
    return World(conn)


def woven(w, meters="1000", bana="205", doffed=None, **bora):
    """BM-0101 on L-07: Daily Production logs `meters` and `bana` lbs, then `doffed` meters are doffed."""
    _, load = w.chain_to_loom()
    w.production(meters="30", bana_lbs=bana)
    # the beam's other shifts: the loom's speed limits one entry to a shift
    left, day = D(meters) - 30, 10
    while left > 0:
        day += 1
        for shift in ("Morning", "Night"):
            part = min(left, D(30))
            if part:
                w.production(date=date(2026, 12, day), shift=shift, meters=str(part), bana_lbs="0", stop_min="0",
                             bana_lot_id=None)  # fmt: skip
                left -= part
    doffed = meters if doffed is None else doffed
    if D(doffed):
        doff(w, doffed)
    return load


def doff(w, meters, **over):
    data = {"date": FINISH, "loom_id": w.loom, "meters": meters, "grade": "A"} | over
    return w.save("doffing", data)


def finish(w, load, accept=True, **over):
    return w.save("beam_finish", {"date": FINISH, "load_id": load} | over, accept_warnings=accept)


def data_of(w, doc):
    return w.svc.get(doc)["data"]


def bana_waste(w):
    return w.stock("waste", waste_source="bana")


def beam_ends(w):
    return w.stock("waste", waste_source="beam_ends")


def be_lot(w):
    return w.conn.execute("SELECT * FROM yarn_lot WHERE lot_no LIKE 'BE-yarn%'").fetchone()


def per_m(w):
    row = dict(w.conn.execute("SELECT * FROM quality WHERE id=?", (w.quality,)).fetchone())
    return masters.quality_values(row)["bana_lbs_m"]


def test_cc11_golden_bm0101_posts_bana_waste_on_doffed_meters(w):
    load = woven(w)
    done = finish(w, load, accept=False)  # 4.8 % is under the 5 % alert
    assert bana_waste(w).quantize(D("0.1")) == D("9.8") and w.stock("on_loom_bana") == 0
    assert D(data_of(w, done)["bana_pct"]).quantize(D("0.1")) == D("4.8")
    assert reconciliation.reconcile(w.conn) == []
    w.svc.cancel(done, "not finished")
    assert bana_waste(w) == 0 and w.stock("on_loom_bana").quantize(D("0.1")) == D("9.8")


def test_cc11_waste_follows_doffed_meters_not_production_meters(w):
    load = woven(w, meters="990", doffed="1000")
    finish(w, load)
    assert bana_waste(w) == 205 - (1000 * per_m(w)).quantize(D("0.000001"))


def test_cc11_over_use_above_5_percent_warns(w):
    load = woven(w, bana="210")  # 7 %
    with pytest.raises(NeedsConfirmation, match="bana wastage"):
        finish(w, load, accept=False)
    assert bana_waste(w) == 0 and w.stock("on_loom_bana") != 0
    finish(w, load)
    assert bana_waste(w) == 210 - (1000 * per_m(w)).quantize(D("0.000001"))


def test_finish_is_refused_while_woven_cloth_is_not_doffed(w):
    load = woven(w, doffed="900")
    with pytest.raises(ValidationError, match="last than"):
        finish(w, load)
    assert w.conn.execute("SELECT count(*) FROM document_live WHERE doc_type='beam_finish'").fetchone()[0] == 0
    doff(w, "100")
    finish(w, load)


def test_finish_is_refused_when_nothing_woven_is_doffed(w):
    load = woven(w, meters="30", bana="6", doffed="0")
    with pytest.raises(ValidationError, match="last than"):
        finish(w, load)


def test_cc14_last_than_running_onto_the_next_beam_keeps_its_yarn_as_cloth(w):
    load = woven(w, doffed="900")
    done = finish(w, load, last_than_crosses=True)
    assert beam_ends(w) == 0 and D(data_of(w, done)["meters_left"]) == 0
    assert bana_waste(w).quantize(D("0.1")) == D("9.8")
    w.save("beam_loading", {"date": FINISH, "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
    doff(w, "150", prev_beam_id=w.beam("BM-0101"), prev_meters="100")
    assert beam_ends(w) == 0 and reconciliation.reconcile(w.conn) == []


@pytest.mark.parametrize("choice", ["waste", "reuse"])
def test_cc10_beam_end_yarn_goes_where_the_user_says(w, choice):
    load = woven(w, meters="500", bana="100")
    done = finish(w, load, beam_end=choice)
    data = data_of(w, done)
    yarn = D(w.conn.execute("SELECT yarn_lbs FROM beam WHERE id=?", (w.beam("BM-0101"),)).fetchone()[0])
    lbs = D(data["waste_lbs"])
    assert D(data["meters_left"]) == 540 and lbs == (yarn / 2).quantize(D("0.000001"))  # F-50
    if choice == "waste":
        assert beam_ends(w) == lbs and be_lot(w) is None
    else:
        lot = be_lot(w)
        assert (lot["lot_no"], lot["use"], lot["count"], lot["owner"]) == ("BE-yarn BM-0101", "Tana", "30", "own")
        assert D(lot["cost_per_lb"]) == 300 and beam_ends(w) == 0  # the source lot's cost per lb (PD-74)
        assert w.stock("tana_store", lot_id=lot["id"]) == lbs
        w.sizing_input(lot_id=lot["id"], bags="0", weight="10")  # it can be used
        with pytest.raises(ValidationError, match="used"):
            w.svc.cancel(done, "x")
    assert reconciliation.reconcile(w.conn) == []


def test_cc10_reused_yarn_can_cost_nothing_by_setting(w):
    SettingsService(w.conn, OWNER).set("reused_yarn_cost", "zero")
    load = woven(w, meters="500", bana="100")
    finish(w, load, beam_end="reuse")
    assert D(be_lot(w)["cost_per_lb"]) == 0


def test_cancel_takes_the_be_yarn_lot_back(w):
    load = woven(w, meters="500", bana="100")
    done = finish(w, load, beam_end="reuse")
    w.svc.cancel(done, "x")
    assert be_lot(w) is None and w.stock("on_loom", beam_id=w.beam("BM-0101")) == 540
    assert reconciliation.reconcile(w.conn) == []


@pytest.mark.parametrize("meters", ["500", "990", "1000"])
def test_beam_length_is_tana_in_doffed_cloth_plus_beam_end(w, meters):
    load = woven(
        w,
        meters=meters,
        bana=str((D(meters) * per_m(w)).quantize(D("0.1"))),
        doffed="1000" if meters == "990" else None,
    )
    data = data_of(w, finish(w, load))
    cloth = D(w.conn.execute("SELECT dsum(meters) FROM than").fetchone()[0])
    assert cloth * D("1.08") + D(data["meters_left"]) == 1080
    assert w.stock("on_loom", beam_id=w.beam("BM-0101")) == 0


@pytest.mark.parametrize("choice", ["waste", "reuse"])
def test_than_from_a_finished_beam_end_takes_its_yarn_back(w, choice):
    apply_server_row(w.conn, {"key": "daily_production", "enabled": False, "version": 2})
    _, load = w.chain_to_loom()
    doff(w, "900")
    lbs = D(data_of(w, finish(w, load, beam_end=choice))["waste_lbs"])
    w.save("beam_loading", {"date": FINISH, "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
    doff(w, "100", prev_beam_id=w.beam("BM-0101"), prev_meters="50")
    held = beam_ends(w) if choice == "waste" else w.stock("tana_store", lot_id=be_lot(w)["id"])
    yarn = D(w.conn.execute("SELECT yarn_lbs FROM beam WHERE id=?", (w.beam("BM-0101"),)).fetchone()[0])
    assert held == lbs - (yarn * 54 / 1080).quantize(D("0.000001")) and reconciliation.reconcile(w.conn) == []


def test_client_be_yarn_is_not_counted_as_received_twice(w):
    order = w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                 "meters": "1000", "rate": "1"})  # fmt: skip
    w.bora()
    w.bora(party_id=w.client, owner="client", order_id=order,
           lines=[w.line("C-T", "Tana", rate="0"), w.line("C-B", "Bana", rate="0")])  # fmt: skip
    w.sizing_output(w.sizing_input(lot_id=w.lot("C-T"), order_id=order), bill="0", returned="0")
    load = w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101")})
    before = queries.job_reconciliation(w.conn, order)["received"]
    finish(w, load, beam_end="reuse")
    assert be_lot(w)["owner"] == "client"
    assert queries.job_reconciliation(w.conn, order)["received"] == before


def test_screen_asks_where_the_beam_end_goes_and_prompts_the_last_than(qtbot, w):
    load = woven(w, meters="500", bana="100", doffed="0")
    page = page_of(window(qtbot, w.conn), "operations.beam_loading")
    page.load(load)
    page.ask_beam_end = lambda: ("reuse", False)
    page.finish_beam()
    assert "doff the last than first" in page.message.text()
    doff(w, "500")
    page.ask_beam_end = lambda: None
    page.finish_beam()
    assert be_lot(w) is None
    page.ask_beam_end = lambda: ("reuse", False)
    page.finish_beam()
    assert be_lot(w) is not None, page.message.text()


def test_dialog_offers_both_choices(qtbot):
    dialog = BeamEndDialog()
    qtbot.addWidget(dialog)
    assert dialog.values() == ("waste", False)
    dialog.beam_end.setCurrentIndex(1)
    dialog.crosses.setChecked(True)
    assert dialog.values() == ("reuse", True)
