"""P6R-13 (PRD Part 6 §2.6, BR-25): weavers by shift on the load, Fitter (Knotter), and double-beam looms."""

from datetime import date

import pytest
from ops_support import OWNER, World, master
from test_operation_pages import page_of, put, window

from stockflow.domain.errors import ValidationError
from stockflow.services import masters
from stockflow.services.detail_service import Ref, detail
from stockflow.services.ops import queries

DAY = date(2026, 12, 9)


@pytest.fixture
def w(conn):
    world = World(conn)
    world.bora()
    world.sizing_output(world.sizing_input())
    world.nadeem = master(conn, "employee", {"name": "Nadeem", "job": "Weaver", "pay_type": "Salary"})
    return world


def set_loom(w, **values):
    service = masters.MasterService(w.conn, OWNER, masters.LOOM)
    service.update(w.loom, values)


def load(w, beam_no, **over):
    return w.save("beam_loading", {"date": DAY, "loom_id": w.loom, "beam_id": w.beam(beam_no)} | over)


def double(w):
    set_loom(w, double_beam=True)
    return load(w, "BM-0101"), load(w, "BM-0102")


def production(w, **over):
    over.setdefault("weaver_id", None)
    return w.svc.get(w.production(**over))["data"]


def doff(w, **over):
    data = {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "10", "grade": "A"} | over
    return w.svc.get(w.save("doffing", data))["data"]


def test_weavers_by_shift_default_to_the_looms_and_show_on_the_loom(w):
    set_loom(w, weavers={"Morning": [w.weaver]})
    first = load(w, "BM-0101")
    assert w.svc.get(first)["data"]["weavers"] == {"Morning": [w.weaver]}
    set_loom(w, weavers={"Morning": [w.nadeem]})  # the load keeps its own
    assert queries.loom_board(w.conn, DAY)[0]["weaver"] == "Morning: Akram"
    assert production(w)["weaver_id"] == w.weaver


def test_weavers_chosen_on_the_load_win_over_the_looms(w):
    set_loom(w, weavers={"Morning": [w.weaver]})
    chosen = {"Morning": [w.nadeem], "Night": [w.weaver]}
    rid = load(w, "BM-0101", weavers=chosen, fitter_id=w.weaver)
    data = w.svc.get(rid)["data"]
    assert (data["weavers"], data["fitter_id"]) == (chosen, w.weaver)
    assert queries.loom_board(w.conn, DAY)[0]["weaver"] == "Morning: Nadeem · Night: Akram"
    assert production(w)["weaver_id"] == w.nadeem
    shown = dict(detail(w.conn, OWNER, Ref("document", rid)).summary)
    assert "Nadeem" in shown["Weavers"]


def test_a_load_with_no_such_shift_or_weaver_is_refused(w):
    with pytest.raises(ValidationError, match="shift"):
        load(w, "BM-0101", weavers={"Evening": [w.weaver]})
    with pytest.raises(ValidationError, match="weaver"):
        load(w, "BM-0101", weavers={"Morning": ["nobody"]})


def test_second_beam_on_a_single_beam_loom_is_refused(w):
    load(w, "BM-0101")
    assert queries.choices(w.conn, "free_looms") == []
    with pytest.raises(ValidationError, match="already has a beam"):
        load(w, "BM-0102")


def test_double_beam_loom_takes_two_and_no_more(w):
    set_loom(w, double_beam=True)
    load(w, "BM-0101")
    assert [k for k, _ in queries.choices(w.conn, "free_looms")] == [w.loom]
    load(w, "BM-0102")
    assert queries.choices(w.conn, "free_looms") == []
    w.bora(lines=[w.line("T-99", "Tana")])
    spare = {"beam_no": "BM-0201", "ends": "4788", "length": "1080", "weight": "248"}
    w.sizing_output(w.sizing_input(lot_id=w.lot("T-99")), beams_in=[spare])
    with pytest.raises(ValidationError, match="already has two beams"):
        load(w, "BM-0201")
    tile = queries.loom_board(w.conn, DAY)[0]
    assert tile["status"] == "Running" and tile["beam_no"] == "BM-0101, BM-0102"
    assert [b["meters_left"] for b in tile["beams"]] == [1080, 1080]


def test_double_beam_production_and_doffing_say_which_beam(w):
    one, two = double(w)
    first, second = w.beam("BM-0101"), w.beam("BM-0102")
    for save in (lambda: production(w), lambda: doff(w), lambda: production(w, beam_id="other")):
        with pytest.raises(ValidationError, match="two beams"):
            save()
    assert production(w, beam_id=second)["load_id"] == two
    assert production(w, beam_id=first)["load_id"] == one  # one entry per beam, date and shift
    with pytest.raises(ValidationError, match="already"):
        production(w, beam_id=first)
    assert w.stock("on_loom", beam_id=first) == w.stock("on_loom", beam_id=second) < 1080
    assert doff(w, beam_id=second)["beam_id"] == second
    assert [k for k, _ in queries.bana_lots_for(w.conn, w.loom, beam_id=first)] == [w.lot("B-032")]


def test_one_beam_left_on_a_double_beam_loom_needs_no_choice(w):
    one, two = double(w)
    w.save("beam_finish", {"date": date(2026, 12, 10), "load_id": one})
    assert queries.loom_board(w.conn, DAY)[0]["status"] == "Running"
    assert doff(w)["load_id"] == two
    assert [k for k, _ in queries.choices(w.conn, "running_looms")] == [w.loom]


def test_beam_loading_screen_offers_the_looms_weavers(qtbot, w):
    set_loom(w, weavers={"Morning": [w.weaver]})
    page = page_of(window(qtbot, w.conn), "operations.beam_loading")
    put(page, date=DAY, loom_id=w.loom, beam_id=w.beam("BM-0101"))
    assert page.form.field("weavers").value() == {"Morning": [w.weaver]}
    page.form.field("weavers").set_value({"Night": [w.nadeem]})
    page.save()
    assert page.message.text() == "Saved BL-0001"
    page.load(page.model.row(0)["id"])
    assert page.form.field("weavers").value() == {"Night": [w.nadeem]}


def test_screens_for_a_double_beam_loom(qtbot, w):
    double(w)
    win = window(qtbot, w.conn)
    grid = page_of(win, "operations.daily_production")
    grid.date.set_value(date(2026, 12, 10))
    grid.shift.set_value("Morning")
    grid.load_looms()
    assert [r["beam_no"] for r in grid.grid.model.rows] == ["BM-0101", "BM-0102"]
    for key in ("operations.daily_production", "operations.doffing"):
        page = page_of(win, key)
        page = getattr(page, "entries", page)
        put(page, loom_id=w.loom)
        editor = page.form.field("beam_id").editor
        assert [editor.itemData(i) for i in range(editor.count())] == [w.beam("BM-0101"), w.beam("BM-0102")]
    board = page_of(win, "operations.loom_status").board
    assert "BM-0101" in board.tile_text(0) and "BM-0102" in board.tile_text(0)
