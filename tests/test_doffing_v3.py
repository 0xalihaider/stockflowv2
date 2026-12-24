"""P6R-15: Doffing v3 (PRD Part 6 §2.8, Part 4 §4.3; BR-28, INV-R4, INV-R8, CC-14, CC-16, PD-04)."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, D, World
from test_operation_pages import page_of, put, window

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services import masters, reconciliation
from stockflow.services.detail_service import Ref, detail
from stockflow.services.feature_service import apply_server_row
from stockflow.services.masters import MasterService
from stockflow.services.ops import NeedsConfirmation, queries
from stockflow.services.settings_service import SettingsService

DAY = date(2026, 12, 11)


@pytest.fixture
def w(conn):
    world = World(conn)
    # a loom with no weaver adds a "nobody earns" warning (PY-05); these tests are about the other warnings
    MasterService(conn, OWNER, masters.LOOM).update(world.loom, {"weavers": {"Morning": [world.weaver]}})
    return world


def switch(w, key, enabled):
    apply_server_row(w.conn, {"key": key, "enabled": enabled, "version": 2})


def doff(w, meters, **over):
    data = {"date": DAY, "loom_id": w.loom, "meters": meters, "grade": "A"} | over
    return w.save("doffing", data, accept_warnings=over.pop("accept_warnings", True))


def data_of(w, doc):
    return w.svc.get(doc)["data"]


def bana_per_m(w):
    row = dict(w.conn.execute("SELECT * FROM quality WHERE id=?", (w.quality,)).fetchone())
    return masters.quality_values(row)["bana_lbs_m"]


def change_beam(w):
    """BM-0101 is finished and BM-0102 knotted on the same loom."""
    load = w.conn.execute("SELECT id FROM beam_load WHERE finished_on IS NULL").fetchone()[0]
    w.save("beam_finish", {"date": date(2026, 12, 10), "load_id": load, "last_than_crosses": True})  # P6R-16
    w.save("beam_loading", {"date": date(2026, 12, 10), "loom_id": w.loom, "beam_id": w.beam("BM-0102")})


def crossing(w, meters="100", prev="40", **over):
    return doff(w, meters, prev_beam_id=w.beam("BM-0101"), prev_meters=prev, **over)


def on_loom(w, beam_no):
    return w.stock("on_loom", beam_id=w.beam(beam_no))


def beam_ends(w):
    return w.stock("waste", waste_source="beam_ends")


def test_cc14_a_than_crossing_a_beam_change_posts_tana_from_both_beams(w):
    w.chain_to_loom()
    switch(w, "daily_production", False)  # Doffing is then the only record of the beam's meters
    change_beam(w)
    ends = beam_ends(w)
    doc = crossing(w)
    data = data_of(w, doc)
    assert (data["beam_id"], data["prev_beam_id"]) == (w.beam("BM-0102"), w.beam("BM-0101"))
    assert [(p["beam_id"], p["meters"], p["tana_used"]) for p in data["beams"]] == [
        (w.beam("BM-0101"), "40", "43.2"),
        (w.beam("BM-0102"), "60", "64.8"),
    ]
    assert on_loom(w, "BM-0102") == D("1080") - D("64.8")
    # the finished beam's share was counted as beam ends at Beam Finished; it comes back out
    lbs = D("43.2") * D(w.conn.execute("SELECT yarn_lbs FROM beam WHERE beam_no='BM-0101'").fetchone()[0]) / 1080
    assert abs(beam_ends(w) - (ends - lbs)) < D("0.000001") and on_loom(w, "BM-0101") == 0
    assert w.stock("grey_cloth", than_id=doc) == 100
    assert reconciliation.reconcile(w.conn) == []
    w.svc.cancel(doc, "x")
    assert beam_ends(w) == ends and on_loom(w, "BM-0102") == 1080


def test_cc14_with_daily_production_the_rows_post_the_tana_and_the_than_splits_it(w):
    w.chain_to_loom()
    w.production(meters="20", date=date(2026, 12, 9))
    change_beam(w)
    w.production(meters="30", date=date(2026, 12, 10), shift="Night")
    ends = beam_ends(w)
    doc = crossing(w, "50", "20")
    assert [p["tana_used"] for p in data_of(w, doc)["beams"]] == ["21.6", "32.4"]
    assert on_loom(w, "BM-0102") == D("1080") - D("32.4") and beam_ends(w) == ends  # nothing taken twice
    than = w.conn.execute("SELECT beam_id, prev_beam_id FROM than").fetchone()
    assert tuple(than) == (w.beam("BM-0102"), w.beam("BM-0101"))


@pytest.mark.parametrize(
    ("over", "field"),
    [
        ({"prev_meters": "100"}, "prev_meters"),
        ({"prev_meters": "0"}, "prev_meters"),
        ({"prev_beam_id": "BM-0102"}, "prev_beam_id"),
        ({"prev_beam_id": "nothing"}, "prev_beam_id"),
    ],
)
def test_cc14_a_wrong_previous_beam_or_split_is_refused(w, over, field):
    w.chain_to_loom()
    change_beam(w)
    over = over.copy()
    if over.get("prev_beam_id") == "BM-0102":
        over["prev_beam_id"] = w.beam("BM-0102")  # still on the loom
    with pytest.raises(ValidationError) as refused:
        doff(w, "100", **{"prev_beam_id": w.beam("BM-0101"), "prev_meters": "40"} | over)
    assert refused.value.field == field


def test_cc14_only_the_first_than_of_the_new_beam_crosses_and_the_finish_is_locked(w):
    w.chain_to_loom()
    change_beam(w)
    first = crossing(w)
    w.svc.save("doffing", data_of(w, first) | {"meters": "90"}, doc_id=first, reason="x", accept_warnings=True)
    assert data_of(w, first)["beams"][1]["meters"] == "50"
    with pytest.raises(ValidationError, match="already"):
        crossing(w)
    finished = w.conn.execute("SELECT id FROM document_live WHERE doc_type='beam_finish'").fetchone()[0]
    with pytest.raises(ValidationError, match="used by"):
        w.svc.cancel(finished, "x")


def test_bana_of_1000_doffed_meters_moves_from_on_loom_into_the_cloth(w):
    w.chain_to_loom()
    w.production(bana_lbs="250")
    doc = doff(w, "1000")
    left = D("250") - (1000 * bana_per_m(w)).quantize(D("0.000001"))
    assert abs(w.stock("on_loom_bana") - left) <= D("0.000001")
    assert w.stock("waste", waste_source="bana") == 0  # the rest is waste only at Beam Finished
    assert reconciliation.reconcile(w.conn) == []
    w.svc.cancel(doc, "x")
    assert w.stock("on_loom_bana") == 250


def test_doffing_never_takes_more_bana_than_is_on_the_loom(w):
    w.chain_to_loom()
    w.production(bana_lbs="6")
    doff(w, "1000")
    assert w.stock("on_loom_bana") == 0


def test_a_than_cannot_change_once_its_beam_is_finished(w):
    _, load = w.chain_to_loom()
    w.production(bana_lbs="10")
    doc = doff(w, "30")
    w.save("beam_finish", {"date": date(2026, 12, 20), "load_id": load})
    assert w.stock("on_loom_bana") == 0
    with pytest.raises(ValidationError, match="used by"):
        w.svc.cancel(doc, "x")


def test_cc16_104_meters_against_100_left_warns_and_the_owner_confirms(w):
    w.chain_to_loom()  # 1080 m of tana is 1000 m of cloth
    doff(w, "900")
    doc = {"date": DAY, "loom_id": w.loom, "grade": "A"}
    assert w.svc.preview("doffing", doc | {"meters": "103"})[1] == []
    with pytest.raises(NeedsConfirmation, match="cloth left"):
        w.save("doffing", doc | {"meters": "104"}, accept_warnings=False)
    assert data_of(w, doff(w, "104"))["meters"] == "104"


def test_cc16_only_the_owner_can_confirm(w):
    w.chain_to_loom()
    doff(w, "900")
    manager = World.__new__(World)
    manager.__dict__ = dict(w.__dict__)
    manager.svc = type(w.svc)(w.conn, Session.builtin("manager", "u2"))
    with pytest.raises(ValidationError, match="Owner"):
        manager.save("doffing", {"date": DAY, "loom_id": w.loom, "meters": "104", "grade": "A"})


def test_cc16_the_percentage_is_a_setting(w):
    w.chain_to_loom()
    SettingsService(w.conn, OWNER).set("doffing_over_length_pct", "10")
    doff(w, "1090", accept_warnings=False)


def test_weight_and_gsm_are_dropped_while_their_switch_is_off(w):
    w.chain_to_loom()
    old = doff(w, "100", weight_kg="19")
    switch(w, "than_weight_check", False)
    new = data_of(w, doff(w, "100", weight_kg="25", accept_warnings=False))  # no GSM warning
    assert (new["weight_kg"], new["measured_gsm"]) == ("0", None)
    w.svc.save("doffing", data_of(w, old) | {"meters": "101", "weight_kg": ""}, doc_id=old, reason="x",
               accept_warnings=True)  # fmt: skip
    assert data_of(w, old)["weight_kg"] == "19"  # a switched-off feature never deletes data
    labels = [label for label, _ in detail(w.conn, OWNER, Ref("document", old)).summary]
    assert not [x for x in labels if "Weight" in x or "Gsm" in x or "GSM" in x]


def test_than_cost_stays_provisional_and_blank_until_a_cost_sheet(w):  # PD-04
    w.chain_to_loom()
    assert data_of(w, doff(w, "10"))["cost"] is None


def test_a_crossing_than_of_two_client_beams_is_held_once(w):
    order = w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                 "meters": "1000", "rate": "0.30", "wastage_pct": "3"})  # fmt: skip
    beams = [{"beam_no": f"CB-{n}", "ends": "4788", "length": "1080", "weight": "248"} for n in (1, 2)]
    w.save("client_beams", {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality,
                            "order_id": order, "beams_in": beams})  # fmt: skip
    switch(w, "daily_production", False)
    first = w.save("beam_loading", {"date": date(2026, 12, 3), "loom_id": w.loom, "beam_id": w.beam("CB-1")})
    w.save("beam_finish", {"date": date(2026, 12, 4), "load_id": first})
    w.save("beam_loading", {"date": date(2026, 12, 4), "loom_id": w.loom, "beam_id": w.beam("CB-2")})
    doff(w, "100", prev_beam_id=w.beam("CB-1"), prev_meters="40")
    assert queries.job_held(w.conn, order)[1] == 100
    assert queries.job_reconciliation(w.conn, order)["woven_meters"] == Decimal("100")


def test_the_screen_offers_the_previous_beam_and_hides_weight_when_off(qtbot, w):
    w.chain_to_loom()
    change_beam(w)
    switch(w, "than_weight_check", False)
    page = page_of(window(qtbot, w.conn), "operations.doffing")
    put(page, loom_id=w.loom, prev_beam_id=w.beam("BM-0101"), prev_meters="40", meters="100")
    assert page.data()["prev_beam_id"] == w.beam("BM-0101")
    assert page.form.field("weight_kg").isHidden() and not page.summary_shown("measured_gsm")
