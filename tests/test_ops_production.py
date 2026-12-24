"""P5-08..P5-36: sizing, beams, looms, production, doffing."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pytest
from ops_support import OWNER, World, legacy_gatepasses

from stockflow.domain.errors import ValidationError
from stockflow.services import books, masters
from stockflow.services.feature_service import apply_server_row
from stockflow.services.masters import MasterService
from stockflow.services.ops import NeedsConfirmation, queries
from stockflow.services.settings_service import SettingsService

D = Decimal


@pytest.fixture
def w(conn):
    return World(conn)


def q(value, places="0.1"):
    return D(value).quantize(D(places), ROUND_HALF_UP)


def test_sizing_input(w):
    legacy_gatepasses(w.conn)
    w.bora()
    with pytest.raises(ValidationError, match="balance"):
        w.sizing_input(weight="501")
    doc = w.sizing_input()
    data = w.svc.get(doc)["data"]
    assert (q(data["yarn_needed"]), q(data["spare"]), D(data["expected_bill"])) == (D("448.8"), D("51.2"), 40000)
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == 0 and w.stock("at_sizing") == 500
    assert w.conn.execute("SELECT direction, returnable FROM gatepass WHERE source_id=?", (doc,)).fetchone()[:] == (
        "outward", 1)  # fmt: skip
    w.svc.cancel(doc, "not sent")
    assert w.stock("tana_store") == 500 and w.stock("at_sizing") == 0


def test_sizing_output_full_receipt(w):
    legacy_gatepasses(w.conn)
    w.bora()
    si = w.sizing_input()
    so = w.sizing_output(si)
    data = w.svc.get(so)["data"]
    assert [q(b["yarn_lbs"]) for b in data["beams_in"]] == [D("224.4"), D("224.4")]
    assert q(data["wastage"]) == D("13.2") and D(data["bill"]) == 40000
    assert w.stock("at_sizing") == 0 and w.stock("beams_ready", unit="beam") == 2
    assert q(w.stock("tana_store")) == 38 and q(w.stock("waste")) == D("13.2")
    assert books.party_balance(w.conn, w.sizer) == -40000
    order = w.conn.execute("SELECT status FROM sizing_order").fetchone()[0]
    assert order == "Closed" and queries.gatepass_status(w.conn, si) == "Returned"
    with pytest.raises(ValidationError, match="closed"):
        w.sizing_output(si)
    w.svc.cancel(so, "wrong weights")
    assert w.stock("at_sizing") == 500 and w.stock("beams_ready", unit="beam") == 0
    assert books.party_balance(w.conn, w.sizer) == 0 and queries.gatepass_status(w.conn, si) == "Pending"


def test_sizing_partial_then_close(w):
    w.bora()
    si = w.sizing_input()
    one = [{"beam_no": "BM-1", "ends": "4788", "length": "1080", "weight": "248"}]
    w.sizing_output(si, beams_in=one, returned="0", close=False, bill="20000")
    assert w.conn.execute("SELECT status FROM sizing_order").fetchone()[0] == "Partly received"
    assert q(w.stock("waste")) == 0 and q(w.stock("at_sizing")) == D("275.6")
    two = [{"beam_no": "BM-2", "ends": "4788", "length": "1080", "weight": "248"}]
    w.sizing_output(si, beams_in=two, returned="38", bill="20000")
    assert w.stock("at_sizing") == 0 and q(w.stock("waste")) == D("13.2")


def test_sizing_output_blocks(w):
    w.bora()
    si = w.sizing_input()
    with pytest.raises(ValidationError, match="more than"):
        w.sizing_output(si, returned="100")
    with pytest.raises(ValidationError, match="BM-0101"):
        w.sizing_output(si, beams_in=[{"beam_no": "BM-0101", "ends": "1", "length": "10", "weight": "1"}] * 2)
    with pytest.raises(ValidationError):  # the input cannot change once beams are received
        w.sizing_output(si)
        w.svc.cancel(si, "x")


def test_beam_loading_and_finish(w):
    MasterService(w.conn, OWNER, masters.MASTERS["loom"]).update(w.loom, {"efficiency_target": "80"})
    so, load = w.chain_to_loom()  # loaded on the 9th: 1,000 m at 60.2 m a day is 17 days
    beam = w.beam("BM-0101")
    assert w.svc.get(load)["data"]["expected_finish"] == "2026-12-26"
    assert w.stock("on_loom", beam_id=beam) == 1080 and w.stock("beams_ready", unit="beam") == 1
    with pytest.raises(ValidationError, match="loom"):
        w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
    with pytest.raises(ValidationError, match="beam"):
        w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": beam})
    with pytest.raises(ValidationError, match="used"):
        w.svc.cancel(so, "x")
    finish = w.save("beam_finish", {"date": date(2026, 12, 20), "load_id": load})
    assert w.stock("on_loom", beam_id=beam) == 0
    assert q(w.stock("waste", waste_source="beam_ends")) == D("224.4")
    assert queries.loom_board(w.conn, date(2026, 12, 20))[0]["status"] == "Beam change"
    w.svc.cancel(finish, "not finished")
    assert w.stock("on_loom", beam_id=beam) == 1080


def test_daily_production(w):
    w.chain_to_loom()
    doc = w.production()
    data = w.svc.get(doc)["data"]
    assert (q(data["efficiency"]), q(data["running_efficiency"])) == (D("79.7"), D("86.9"))
    assert q(data["tana_used"]) == D("32.4") and w.stock("on_loom") == D("1047.6")
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 494
    with pytest.raises(ValidationError, match="already"):
        w.production()
    with pytest.raises(ValidationError, match="meters"):
        w.production(shift="Night", meters="40")
    with pytest.raises(ValidationError, match="balance"):
        w.production(shift="Night", bana_lbs="495")
    with pytest.raises(ValidationError, match="shift"):
        w.production(shift="Evening")
    w.svc.cancel(doc, "x")
    assert w.stock("on_loom") == 1080 and w.stock("bana_store") == 500


def test_bana_of_another_count_is_blocked(w):
    w.chain_to_loom()
    w.bora(lines=[w.line("B-40", "Bana", count="40")])
    with pytest.raises(ValidationError, match="count"):
        w.production(bana_lot_id=w.lot("B-40"))


@pytest.mark.parametrize("timing, after_entry, after_finish", [("entry", "0.1", "0.1"),
                                                             ("beam_finished", "0", "0.1")])  # fmt: skip
def test_bana_wastage_is_posted_once(w, timing, after_entry, after_finish):
    SettingsService(w.conn, OWNER).set("bana_wastage_posting", timing)
    apply_server_row(w.conn, {"key": "legacy_bana_posting", "enabled": True, "version": 2})  # PD-06
    _, load = w.chain_to_loom()
    w.production()
    assert q(w.stock("waste", waste_source="bana")) == D(after_entry)
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "30", "grade": "A"})  # P6R-16
    w.save("beam_finish", {"date": date(2026, 12, 20), "load_id": load})
    assert q(w.stock("waste", waste_source="bana")) == D(after_finish)


def test_night_shift_date(w):
    from datetime import datetime

    assert queries.work_date(w.conn, datetime(2026, 12, 11, 2, 0)) == date(2026, 12, 10)
    assert queries.work_date(w.conn, datetime(2026, 12, 11, 8, 0)) == date(2026, 12, 11)


def test_doffing_and_status_board(w):
    _, load = w.chain_to_loom()
    w.production()
    with pytest.raises(NeedsConfirmation, match="GSM"):
        w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A",
                           "weight_kg": "25"}, accept_warnings=False)  # fmt: skip
    doc = w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A",
                             "weight_kg": "19"})  # fmt: skip
    than = w.conn.execute("SELECT * FROM than").fetchone()
    assert than["than_no"] == "TH-0001" and than["tana_lot_id"] == w.lot("T-031")
    assert than["bana_lot_ids"] == f'["{w.lot("B-032")}"]'
    assert w.stock("grey_cloth", than_id=doc) == 100
    assert w.svc.get(doc)["data"]["cost"] is None
    (tile,) = queries.loom_board(w.conn, date(2026, 12, 10))
    assert (tile["status"], tile["beam_no"], q(tile["meters_left"]), tile["today_meters"]) == (
        "Running", "BM-0101", D("1047.6"), 30)  # fmt: skip
    assert tile["below_target"] is False
    SettingsService(w.conn, OWNER).set("efficiency_targets", {"Normal Power Loom": "85"})
    assert queries.loom_board(w.conn, date(2026, 12, 10))[0]["below_target"] is True
    w.save(
        "loom_state",
        {
            "date": date(2026, 12, 11),
            "loom_id": w.loom,
            "state": "Repair",
            "time": "08:00",
            "stop_reason": "Mechanical",
        },
    )
    assert queries.loom_board(w.conn, date(2026, 12, 11))[0]["status"] == "Repair"
    w.save("loom_state", {"date": date(2026, 12, 11), "loom_id": w.loom, "state": "Running", "time": "09:00"})
    assert queries.loom_board(w.conn, date(2026, 12, 11))[0]["status"] == "Running"


def test_job_work_order_keeps_client_yarn_apart_and_reconciles(w):
    order = w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                 "meters": "1000", "rate": "0.30", "wastage_pct": "3"})  # fmt: skip
    beams = [{"beam_no": "CB-1", "ends": "4788", "length": "1080", "weight": "248"}]
    w.save("client_beams", {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality,
                            "order_id": order, "beams_in": beams})  # fmt: skip
    w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-B", "Bana", rate="0")])
    w.save("beam_loading", {"date": date(2026, 12, 3), "loom_id": w.loom, "beam_id": w.beam("CB-1")})
    w.bora()
    with pytest.raises(ValidationError, match="owner"):
        w.production(bana_lot_id=w.lot("B-032"))
    w.production(bana_lot_id=w.lot("C-B"))
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "30", "grade": "A"})
    report = queries.job_reconciliation(w.conn, order)
    assert report["woven_meters"] == 30
    total = report["in_cloth"] + report["returned"] + report["held"] + report["wastage"]
    assert q(total, "0.001") == q(report["received"], "0.001")
    assert w.svc.entries("job_order")[0]["status_text"] == "Open"


def test_jobwork_reconciliation_example():
    from stockflow.domain.formulas import jobwork_wastage

    wasted, pct = jobwork_wastage(660, "419.6", 0, 220)
    assert (q(wasted), q(pct)) == (D("20.4"), D("4.6"))


def test_doffing_takes_the_fent_grade_and_no_unknown_grade(w):  # Part 6 §2.8
    w.chain_to_loom()
    data = {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "10", "grade": "Fent"}
    doc = w.save("doffing", dict(data))
    assert w.conn.execute("SELECT grade FROM than WHERE id=?", (doc,)).fetchone()[0] == "Fent"
    with pytest.raises(ValidationError):
        w.save("doffing", data | {"grade": "C"})
