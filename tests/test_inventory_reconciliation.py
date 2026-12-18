"""INV-R4 (beams) and INV-R5 (cloth) against real documents: clean books agree, planted rows are reported."""

from datetime import date

import pytest
from ops_support import World
from test_reconciliation import movement

from stockflow.services.reconciliation import reconcile


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    world.production()
    world.save("doffing", {"date": date(2026, 12, 11), "loom_id": world.loom, "meters": "100", "grade": "A",
                           "weight_kg": "25"})  # fmt: skip
    return world


def test_a_full_run_has_no_differences(w):
    assert reconcile(w.conn) == []


def test_a_beam_ready_twice_is_reported(w):
    movement(w.conn, "x1", "1", place="beams_ready", unit="beam", beam_id=w.beam("BM-0102"), lot_id=None)
    assert "INV-R4" in {f.rule for f in reconcile(w.conn)}


def test_a_beam_holding_more_than_its_length_is_reported(w):
    movement(w.conn, "x2", "500", place="on_loom", unit="m", beam_id=w.beam("BM-0101"), loom_id=w.loom, lot_id=None)
    assert "INV-R4" in {f.rule for f in reconcile(w.conn)}


def test_stock_for_a_beam_that_has_no_sizing_output_is_reported(w):
    movement(w.conn, "x3", "1", place="beams_ready", unit="beam", beam_id="ghost", lot_id=None)
    assert "INV-R4" in {f.rule for f in reconcile(w.conn)}


def test_cloth_without_a_doffed_than_is_reported(w):
    movement(w.conn, "x4", "50", place="grey_cloth", unit="m", than_id="ghost", quality_id="q", grade="A", lot_id=None)
    assert "INV-R5" in {f.rule for f in reconcile(w.conn)}
