"""P6R-18: Job Work Orders v3 (PRD Part 6 §2.10, Part 4 §4.3; BR-05, BR-30, INV-04, INV-R7, PD-70)."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, D, World
from test_ops_delivery import client_cloth, deliver

from stockflow.domain.errors import ValidationError
from stockflow.services.feature_service import FeatureService, SwitchOffBlocked, apply_server_row
from stockflow.services.ops import queries
from stockflow.services.settings_service import SettingsService
from stockflow.ui.main_window import MainWindow


@pytest.fixture
def w(conn):
    return World(conn)


def order_of(w, **over):
    data = {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality, "meters": "1000",
            "rate": "0.30", "wastage_pct": "3"} | over  # fmt: skip
    return w.save("job_order", data)


def switch_off(conn):
    apply_server_row(conn, {"key": "job_work", "enabled": False, "version": 2})


def close(w, order):
    w.save("job_order", w.svc.get(order)["data"] | {"closed": True}, doc_id=order, reason="done")


def test_pd70_a_per_meter_order_bills_meters_times_rate(w):
    order, doff = client_cloth(w, "1000")
    w.save("job_order", w.svc.get(order)["data"] | {"rate_basis": "meter", "rate": "12.5"}, doc_id=order, reason="x")
    data = w.svc.get(deliver(w, order, doff))["data"]
    assert (data["rate_basis"], data["amount"], data["picks"]) == ("meter", "12500", None)


def test_per_pick_per_yard_on_the_order_beats_the_setting(w):
    order, doff = client_cloth(w, "100")
    w.save("job_order", w.svc.get(order)["data"] | {"rate_basis": "pick_yard"}, doc_id=order, reason="x")
    assert Decimal(w.svc.get(deliver(w, order, doff))["data"]["picks"]) == D("7436.48")  # 100 x 1.0936 x 68


def test_a_new_order_takes_the_pick_unit_setting_and_no_processing(w):
    SettingsService(w.conn, OWNER).set("pick_rate_unit", "yard")
    data = w.svc.get(order_of(w))["data"]
    assert (data["rate_basis"], data["processing_allowed"]) == ("pick_yard", False)
    allowed = order_of(w, rate_basis="meter", processing_allowed=True)
    assert w.svc.get(allowed)["data"]["processing_allowed"] is True
    with pytest.raises(ValidationError, match="rate_basis"):
        order_of(w, rate_basis="beam")


def test_cc22_close_is_refused_while_client_yarn_is_held(w):
    order = order_of(w)
    w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-1", "Bana", rate="0")])
    with pytest.raises(ValidationError, match="500.00 Pounds"):
        close(w, order)
    assert w.svc.get(order)["data"]["closed"] is False
    w.save("stock_adjustment", {"date": date(2026, 12, 12), "place": "bana_store", "lot_id": w.lot("C-1"),
                                "counted": "0", "adjust_reason": "written off, client agreed"})  # fmt: skip
    close(w, order)
    assert w.svc.entries("job_order")[0]["status_text"] == "Closed"


def test_close_is_refused_while_woven_client_cloth_is_not_delivered(w):
    order, doff = client_cloth(w, "1000")
    load = w.conn.execute("SELECT id FROM beam_load").fetchone()[0]
    w.save("beam_finish", {"date": date(2026, 12, 12), "load_id": load})
    w.save("stock_adjustment", {"date": date(2026, 12, 12), "place": "bana_store", "lot_id": w.lot("C-B"),
                                "counted": "0", "adjust_reason": "written off, client agreed"})  # fmt: skip
    assert queries.job_reconciliation(w.conn, order)["held"] == 0
    with pytest.raises(ValidationError, match="1,000 m"):
        close(w, order)
    deliver(w, order, doff)
    close(w, order)


def test_cc22_client_and_own_stock_never_mix(w):
    order, _ = client_cloth(w, "40")
    w.bora()
    with pytest.raises(ValidationError, match="different owner"):
        w.production(date=date(2026, 12, 13), bana_lot_id=w.lot("B-032"))
    with pytest.raises(ValidationError, match="not this client's order"):
        w.bora(order_id=order, lines=[w.line("O-2", "Tana")])
    load = w.conn.execute("SELECT id FROM beam_load").fetchone()[0]
    w.save("beam_finish", {"date": date(2026, 12, 14), "load_id": load})
    w.save("sizing_output", {"date": date(2026, 12, 14), "input_id": w.sizing_input(), "returned": "38",
                             "beams_in": [{"beam_no": "OWN-1", "ends": "4788", "length": "1080", "weight": "248"}],
                             "close": True, "bill": "1000"})  # fmt: skip
    w.save("beam_loading", {"date": date(2026, 12, 14), "loom_id": w.loom, "beam_id": w.beam("OWN-1")})
    own = w.save("doffing", {"date": date(2026, 12, 14), "loom_id": w.loom, "meters": "10", "grade": "A"})
    with pytest.raises(ValidationError, match="not this client's cloth"):
        deliver(w, order, own)


def test_switch_off_is_refused_while_client_stock_exists(w):
    w.bora(party_id=w.client, owner="client", lines=[w.line("C-1", "Bana", rate="0")])
    with pytest.raises(SwitchOffBlocked):
        FeatureService(w.conn, OWNER).set("job_work", False)


def test_switched_off_refuses_job_work_entries_and_client_stock(w):
    order = order_of(w)
    w.bora()
    switch_off(w.conn)
    refused = [
        lambda: order_of(w),
        lambda: w.bora(party_id=w.client, owner="client", lines=[w.line("C-1", "Bana", rate="0")]),
        lambda: w.save(
            "client_beams",
            {
                "date": date(2026, 12, 2),
                "party_id": w.client,
                "quality_id": w.quality,
                "beams_in": [{"beam_no": "CB-9", "length": "900"}],
            },
        ),  # fmt: skip
        lambda: deliver(w, order),
    ]
    for entry in refused:
        with pytest.raises(ValidationError, match="Job work is switched off"):
            entry()
    assert not w.conn.execute("SELECT 1 FROM stock_movement WHERE owner='client'").fetchone()
    assert w.bora(lines=[w.line("T-9", "Tana")])  # own yarn is untouched
    w.svc.cancel(order, "not needed")  # a saved entry can always be undone


def test_switched_off_hides_the_screens_and_the_owner_field(qtbot, w):
    switch_off(w.conn)
    window = MainWindow(w.conn, OWNER)
    qtbot.addWidget(window)
    built = window._items
    assert "operations.job_work_orders" not in built and "sales.job_work_delivery" not in built
    page = window.page("operations.bora_entry")
    form = page.form
    assert not form._layout.isRowVisible(form.field("owner"))
    assert not form._layout.isRowVisible(form.field("order_id"))
    assert form.field("owner").value() == "own"


def test_the_order_screen_has_basis_and_processing_fields(qtbot, w):
    SettingsService(w.conn, OWNER).set("pick_rate_unit", "yard")
    window = MainWindow(w.conn, OWNER)
    qtbot.addWidget(window)
    page = window.page("operations.job_work_orders")
    assert page.form.field("rate_basis").value() == "pick_yard"
    assert page.form.field("processing_allowed").value() is False
