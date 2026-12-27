"""Links between weaving steps: what one step knows, the next one checks or uses."""

from datetime import date

import pytest
from ops_support import D, World, master

from stockflow.domain.errors import ValidationError
from stockflow.services.feature_service import apply_server_row
from stockflow.services.ops import queries
from stockflow.services.ops.base import NeedsConfirmation
from stockflow.services.ops.sales import item_info

DAY = date(2026, 12, 10)


@pytest.fixture
def world(conn):
    w = World(conn)
    w.bora()
    w.si = w.sizing_input()
    return w


@pytest.fixture
def made(world):
    world.sizing_output(world.si)
    return world


def load(w, **over):
    data = {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101")} | over
    return w.save("beam_loading", data, accept_warnings=False)


def state(w, loom_id, value, day=date(2026, 12, 9)):
    reason = None if value == "Running" else "Mechanical"
    data = {"date": day, "time": "08:00", "loom_id": loom_id, "state": value, "stop_reason": reason}
    return w.save("loom_state", data)


def doff(w, meters, **kw):
    return w.save("doffing", {"date": DAY, "loom_id": w.loom, "meters": meters, "grade": "A"}, **kw)


def warns(match, call):
    with pytest.raises(NeedsConfirmation) as asked:
        call()
    assert any(match in text for text in asked.value.warnings), asked.value.warnings


def other_loom(w, width="72"):
    return master(w.conn, "loom", {"loom_no": "L-09", "loom_type": "Normal Power Loom", "width_in": width,
                                   "rpm": "140"})  # fmt: skip


def test_a_beam_cannot_be_loaded_on_a_loom_in_repair(made):
    state(made, made.loom, "Repair")
    with pytest.raises(ValidationError, match="Repair"):
        load(made)
    assert made.loom not in [key for key, _ in queries.choices(made.conn, "free_looms")]
    state(made, made.loom, "Running")
    load(made)


def test_a_beam_cannot_be_moved_to_a_loom_in_repair(made):
    load(made)
    broken = other_loom(made)
    state(made, broken, "Repair")
    data = {"date": DAY, "loom_id": made.loom, "to_loom_id": broken, "move_reason": "breakdown"}
    with pytest.raises(ValidationError, match="Repair"):
        made.save("beam_transfer", data)


def test_meters_come_from_the_pick_counter_when_not_typed(made):
    load(made)
    doc = made.production(meters="", pick_counter="80315")
    meters = made.conn.execute("SELECT meters FROM production_row WHERE id=?", (doc,)).fetchone()[0]
    assert D(meters).quantize(D("0.1")) == D("30.0")


def test_a_counter_that_disagrees_with_the_meters_warns(made):
    load(made)
    warns("pick counter", lambda: made.production(pick_counter="9999", accept_warnings=False))


def test_a_than_has_the_latest_locked_cost_until_its_month_is_locked(made):
    made.save("month_lock", {"date": date(2026, 12, 1), "month": "2026-11", "locked": True, "cost_per_meter": "200"})
    load(made)
    made.production()
    than = doff(made, "30")
    info = item_info(made.conn, "grey", than)
    assert (info["cost"], info["final"]) == (D("200"), False)


def test_cloth_wider_than_the_loom_warns(made):
    narrow = other_loom(made, width="48")
    warns("reed width", lambda: load(made, loom_id=narrow))


def test_loading_before_the_beam_was_received_warns(made):
    warns("received", lambda: load(made, date=date(2026, 12, 2)))


def test_finishing_a_beam_with_much_tana_unwoven_warns(made):
    load_id = load(made)
    made.production()
    doff(made, "30")
    data = {"date": date(2026, 12, 11), "load_id": load_id, "beam_end": "waste"}
    warns("unwoven", lambda: made.save("beam_finish", data, accept_warnings=False))


def test_doffing_more_than_daily_production_logged_warns(made):
    load(made)
    made.production()
    warns("Daily Production", lambda: doff(made, "300", accept_warnings=False))


def beams(ends="4788", weight="248"):
    return [{"beam_no": "BM-0101", "ends": ends, "length": "1080", "weight": weight}]


def receive(w, rows):
    data = {"date": date(2026, 12, 8), "input_id": w.si, "beams_in": rows, "returned": "0", "close": False,
            "bill": "20000"}  # fmt: skip
    return w.save("sizing_output", data, accept_warnings=False)


def test_beam_ends_that_differ_from_the_quality_warn(world):
    warns("ends", lambda: receive(world, beams(ends="3000")))


def test_a_beam_weighing_far_more_than_its_yarn_warns(world):
    warns("heavier", lambda: receive(world, beams(weight="900")))


def test_weft_of_another_yarn_type_warns(made):
    load(made)
    made.bora(lines=[made.line("P-1", "Bana") | {"yarn_type": "Polyester"}])
    warns("Polyester", lambda: made.production(bana_lot_id=made.lot("P-1"), accept_warnings=False))


def test_meters_on_a_shift_stopped_throughout_warns(made):
    load(made)
    warns("stopped", lambda: made.production(stop_min="720", accept_warnings=False))


def test_meters_on_a_loom_in_repair_warns(made):
    load(made)
    state(made, made.loom, "Repair")
    warns("Repair", lambda: made.production(accept_warnings=False))


def test_the_checks_can_be_switched_off(made):
    apply_server_row(made.conn, {"key": "weaving_checks", "enabled": False, "version": 2})
    load(made, loom_id=other_loom(made, width="48"), date=date(2026, 12, 2))
