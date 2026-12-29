"""OP-13 (PRD Part 6 §2.9, BR-29, CC-21): the Loom Status form and the downtime it records."""

import json
from datetime import date, datetime

import pytest
from ops_support import World, master
from test_operation_pages import page_of, put, window

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services.detail_service import Ref, detail
from stockflow.services.ops import DocumentService, queries

DAY = date(2026, 12, 9)
NOW = datetime(2026, 12, 12, 12, 0)


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    return world


def mark(w, state, at, day=DAY, reason="Power cut", **over):
    data = {"date": day, "time": at, "loom_id": w.loom, "state": state, "stop_reason": reason} | over
    return w.save("loom_state", data)


def board(w):
    return queries.loom_board(w.conn, DAY)[0]


def test_cc21_stopped_is_recorded_with_reason_and_start(w):
    doc = w.svc.get(mark(w, "Stopped", "9:05"))
    assert doc["doc_no"] == "LS-0001"
    assert (doc["data"]["time"], doc["data"]["stop_reason"]) == ("09:05", "Power cut")
    stopped = queries.stoppages(w.conn, NOW)[w.loom]
    assert stopped["state"] == "Stopped" and stopped["reason"] == "Power cut"
    assert stopped["since"] == datetime(2026, 12, 9, 9, 5)
    assert stopped["minutes"] == 3 * 24 * 60 + 175  # stopped for days, still counting
    assert board(w)["status"] == "Stopped"


@pytest.mark.parametrize(
    ("over", "field"),
    [
        ({"reason": ""}, "stop_reason"),
        ({"reason": "Lunch"}, "stop_reason"),
        ({"at": ""}, "time"),
        ({"at": "25:00"}, "time"),
    ],
)
def test_cc21_a_stop_needs_a_time_and_a_listed_reason(w, over, field):
    args = {"at": "08:00"} | over
    with pytest.raises(ValidationError) as caught:
        mark(w, "Repair", **args)
    assert caught.value.field == field


def test_cc21_running_closes_the_downtime(w):
    mark(w, "Stopped", "08:00")
    running = mark(w, "Running", "10:30")
    assert w.svc.get(running)["data"]["stop_reason"] is None
    assert queries.stoppages(w.conn, NOW) == {}
    [spell] = queries.downtime(w.conn, NOW)
    assert (spell["start"], spell["end"]) == (datetime(2026, 12, 9, 8), datetime(2026, 12, 9, 10, 30))
    assert spell["minutes"] == 150 and board(w)["status"] == "Running"
    w.svc.cancel(running, "entered on the wrong loom")
    assert queries.stoppages(w.conn, NOW)[w.loom]["since"] == datetime(2026, 12, 9, 8)


def test_cc21_the_time_of_the_event_orders_entries_not_the_time_of_typing(w):
    mark(w, "Running", "10:00")
    mark(w, "Stopped", "08:00")  # typed afterwards
    assert board(w)["status"] == "Running"
    assert queries.downtime(w.conn, NOW)[0]["minutes"] == 120


def test_cc21_a_new_reason_keeps_the_start_and_splits_the_minutes_in_the_stop_report(w):
    mark(w, "Stopped", "23:00", reason="No weaver")
    mark(w, "Repair", "01:00", day=date(2026, 12, 10), reason="Mechanical")
    mark(w, "Running", "02:00", day=date(2026, 12, 11))
    assert queries.stop_minutes(w.conn, DAY, date(2026, 12, 11), NOW) == {
        (w.loom, "No weaver"): 120,
        (w.loom, "Mechanical"): 25 * 60,
    }
    assert queries.stop_minutes(w.conn, date(2026, 12, 10), date(2026, 12, 10), NOW) == {
        (w.loom, "No weaver"): 60,
        (w.loom, "Mechanical"): 23 * 60,
    }


def test_cc21_an_open_stop_is_one_stoppage_since_its_first_record(w):
    mark(w, "Stopped", "08:00", reason="No weaver")
    mark(w, "Repair", "09:00", reason="Mechanical")
    stopped = queries.stoppages(w.conn, datetime(2026, 12, 9, 10))[w.loom]
    assert (stopped["state"], stopped["reason"], stopped["minutes"]) == ("Repair", "Mechanical", 120)
    assert stopped["since"] == datetime(2026, 12, 9, 8)


def test_the_list_shows_start_end_and_minutes(w):
    first = mark(w, "Stopped", "08:00")
    mark(w, "Running", "10:30")
    rows = {r["id"]: r["status_text"] for r in w.svc.entries("loom_state")}
    assert rows[first] == "L-07 Stopped: Power cut, 09-12 08:00 to 09-12 10:30 (150 min)"


def test_a_record_set_by_hand_before_the_form_stays_readable(w):
    stamp = datetime(2026, 12, 9, 7, 30).astimezone().isoformat()
    data = {"date": "2026-12-09", "loom_id": w.loom, "state": "Repair", "notes": ""}
    w.conn.execute(
        "INSERT INTO document (id, doc_type, doc_no, doc_date, data, created_at, updated_at) "
        "VALUES ('old', 'loom_state', 'L-07 x', '2026-12-09', ?, ?, ?)",
        (json.dumps(data), stamp, stamp),
    )
    assert w.svc.get("old")["data"]["state"] == "Repair"
    assert w.svc.entries("loom_state")[0]["status_text"] == "L-07 Repair, 09-12 07:30, still open"
    assert ("Loom", "L-07") in detail(w.conn, w.svc.session, Ref("document", "old")).summary
    stopped = queries.stoppages(w.conn, datetime(2026, 12, 9, 8, 30))[w.loom]
    assert (stopped["reason"], stopped["minutes"]) == (None, 60)
    assert board(w)["status"] == "Repair"
    mark(w, "Running", "09:30")
    assert queries.downtime(w.conn, NOW)[0]["minutes"] == 120


def test_manager_records_a_stop_and_a_viewer_cannot(w):
    data = {"date": DAY, "time": "08:00", "loom_id": w.loom, "state": "Stopped", "stop_reason": "Other"}
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, Session.builtin("viewer", "u9")).save("loom_state", data)
    DocumentService(w.conn, Session.builtin("manager", "u2")).save("loom_state", data)
    assert w.conn.execute("SELECT count(*) FROM audit_log WHERE user_id='u2'").fetchone()[0] == 1


def test_a_double_beam_loom_has_one_status(w):
    w.conn.execute("UPDATE loom SET double_beam=1 WHERE id=?", (w.loom,))
    w.save("beam_loading", {"date": DAY, "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
    mark(w, "Stopped", "08:00")
    tile = board(w)
    assert len(tile["beams"]) == 2 and tile["status"] == "Stopped"
    assert list(queries.stoppages(w.conn, NOW)) == [w.loom]


def test_cc21_form_records_a_stop_and_running_closes_it(qtbot, w):
    tabs = page_of(window(qtbot, w.conn), "operations.loom_status")
    tabs.board.select(0)
    tabs.board.set_state("Stopped")  # the board opens the form for that loom
    form = tabs.form
    assert tabs.currentWidget() is form
    assert (form.form.field("loom_id").value(), form.form.field("state").value()) == (w.loom, "Stopped")
    assert form.form.field("date").value() == date.today() and form.form.field("time").value()
    put(form, date=DAY, time="08:00", stop_reason="Weft break")
    form.save()
    assert form.message.text() == "Saved LS-0001"
    put(form, loom_id=w.loom)
    assert "Stopped since 09-12-2026 08:00 (Weft break)" in form.extra_info.text()
    put(form, date=DAY, time="09:00", state="Running")
    form.save()
    assert form.message.text() == "Saved LS-0002"
    assert queries.downtime(w.conn, NOW)[0]["minutes"] == 60
    tabs.board.reload()
    assert "Running" in tabs.board.tile_text(0)
    form.load(form.model.row(1)["id"])
    assert form.form.field("time").value() == "08:00"


def test_bug16_a_loom_is_offered_by_its_state_on_the_entry_date(qtbot, w):
    spare = master(w.conn, "loom", {  # L-07 already holds a beam
        "loom_no": "L-08", "loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140"})  # fmt: skip
    mark(w, "Repair", "09:00", day=date(2026, 12, 10), reason="Mechanical", loom_id=spare)

    def offered(day):
        return spare in [i for i, _ in queries.choices(w.conn, "free_looms", on=day)]

    assert offered(date(2026, 12, 9)) and not offered(date(2026, 12, 10))
    w_ = window(qtbot, w.conn)
    page = page_of(w_, "operations.beam_loading")
    for day, expected in ((date(2026, 12, 9), True), (date(2026, 12, 11), False)):
        page.form.field("date").set_value(day)  # changing the date refills the list
        combo = page.form.field("loom_id").editor
        assert (combo.findData(spare) >= 0) is expected
