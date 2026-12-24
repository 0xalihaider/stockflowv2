"""P6R-17 (PRD Part 6 §2.9, BR-29, CC-21): the Loom Status Board v3."""

from dataclasses import replace
from datetime import date, datetime

import pytest
from ops_support import OWNER, World
from test_operation_pages import page_of, window

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.permissions import NOTHING
from stockflow.services.detail_service import Ref, detail
from stockflow.services.feature_service import apply_server_row
from stockflow.services.field_service import FieldService
from stockflow.services.ops import board

NOW = datetime(2026, 12, 12, 12, 0)


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    return world


def tile(w, session=OWNER):
    return board.tiles(w.conn, session, NOW)[0]


def doff(w, meters):
    return w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": meters, "grade": "A"})


def stop(w, **over):
    data = {"date": date(2026, 12, 9), "time": "09:05", "loom_id": w.loom, "state": "Stopped"}
    return w.save("loom_state", data | {"stop_reason": "Power cut"} | over)


def weavers(w):
    w.conn.execute("UPDATE loom SET weavers=json_object('Morning', json_array(?)) WHERE id=?", (w.weaver, w.loom))


def test_cloth_on_loom_is_what_was_woven_and_not_yet_doffed(w):
    assert tile(w)["cloth_on_loom"] == 0
    w.production()  # 30 m
    assert tile(w)["cloth_on_loom"] == 30
    than = doff(w, "10")
    assert tile(w)["cloth_on_loom"] == 20
    w.svc.cancel(than, "wrong")
    assert tile(w)["cloth_on_loom"] == 30


def test_a_than_longer_than_logged_leaves_nothing_on_the_loom(w):
    w.production()
    doff(w, "31")
    assert tile(w)["cloth_on_loom"] == 0


def test_cc14_cloth_of_a_finished_beam_stays_on_the_loom_until_doffed(w):
    w.production()
    load = w.conn.execute("SELECT id FROM beam_load").fetchone()[0]
    w.save("beam_finish", {"date": date(2026, 12, 10), "load_id": load, "last_than_crosses": True})
    assert (tile(w)["status"], tile(w)["cloth_on_loom"]) == ("Beam change", 30)
    w.save("beam_loading", {"date": date(2026, 12, 10), "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
    assert tile(w)["cloth_on_loom"] == 30


def test_cc21_a_loom_stopped_for_days_shows_reason_and_start(w):
    stop(w)
    found = tile(w)
    assert (found["status"], found["stop_reason"]) == ("Stopped", "Power cut")
    assert found["stopped_since"] == datetime(2026, 12, 9, 9, 5)
    stop(w, date=date(2026, 12, 10), state="Running", stop_reason=None)
    assert tile(w)["stopped_since"] is None


def test_board_needs_the_view_right(w):
    with pytest.raises(PermissionDenied):
        tile(w, replace(OWNER, permissions=NOTHING))


def test_daily_production_off_hides_woven_figures(w):
    w.production()
    apply_server_row(w.conn, {"key": "daily_production", "enabled": False, "version": 2})
    found = tile(w)
    assert (found["cloth_on_loom"], found["today_meters"], found["last_efficiency"]) == (None, None, None)


def test_hidden_fields_are_not_on_the_tile(w):
    weavers(w)
    w.production()
    stop(w)
    rules = FieldService(w.conn, OWNER)
    for key in ("loom.weavers", "beam_stock.meters_left", "production.efficiency", "beam_loading.expected_finish"):
        rules.set(key, "hidden", role="owner")
    found = tile(w)
    assert (found["weaver"], found["last_efficiency"], found["expected_finish"]) == ("", None, None)
    assert [b["meters_left"] for b in found["beams"]] == [None]
    assert found["cloth_on_loom"] == 30


def test_board_tile_shows_weavers_cloth_and_stoppage(qtbot, w):
    weavers(w)
    w.production()
    doff(w, "10")
    stop(w)
    text = page_of(window(qtbot, w.conn), "operations.loom_status").board.tile_text(0)
    assert "Morning: Akram" in text
    assert "On loom since last doff 20.0 m" in text
    assert "Power cut since 09-12-2026 09:05" in text


def test_click_on_a_tile_opens_the_looms_detail_view_with_its_history(qtbot, w):
    stop(w)
    board_page = page_of(window(qtbot, w.conn), "operations.loom_status").board
    board_page.view.clicked.emit(board_page.model.index(0))
    assert board_page.detail is not None and board_page.detail.data.ref == Ref("loom", w.loom)
    history = [x.text for x in board_page.detail.data.links if x.direction == "History"]
    assert any("Beam Loading" in x for x in history)
    assert any("LS-0001" in x and "Power cut" in x for x in history)


def test_loom_history_lists_only_screens_the_role_may_open(w):
    stop(w)
    grants = frozenset(g for g in OWNER.permissions.grants if g[0] != "operations.beam_loading")
    session = replace(OWNER, permissions=replace(OWNER.permissions, grants=grants))
    texts = [x.text for x in detail(w.conn, session, Ref("loom", w.loom)).links]
    assert any("Power cut" in x for x in texts)
    assert not any("Beam Loading" in x for x in texts)
