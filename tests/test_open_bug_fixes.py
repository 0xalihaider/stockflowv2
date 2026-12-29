"""Regression tests for BUG-01 to BUG-05, BUG-06, BUG-07 and BUG-15."""

import sqlite3
from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow import app
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
from stockflow.services.detail_service import DOCUMENT, Ref, _picked, detail
from stockflow.services.ops.weaving_checks import doffed_over_logged


def test_bug06_a_number_too_large_to_compute_with_is_refused():
    for value in ("1e30", "99999999999999999999999", "-1e19"):
        with pytest.raises(ValidationError):
            to_decimal(value)
    assert to_decimal("999999999999.999999") == Decimal("999999999999.999999")


def test_bug07_an_unexpected_error_is_logged(caplog, monkeypatch):
    monkeypatch.setattr(app.QMessageBox, "critical", lambda *args: None)  # a real box would wait for a click
    app.show_unexpected_error(RuntimeError, RuntimeError("boom"), None)
    assert "unexpected error" in caplog.text


def test_bug15_nothing_typed_in_daily_production_raises_no_warning():
    doffed_over_logged(None, {}, Decimal(100), Decimal(0))  # would fail on ctx=None if it warned


def test_bug05_a_cancelled_entry_still_shows_its_lot_numbers(conn):
    w = World(conn)
    entry = w.bora()
    lot = w.lot("T-031")
    w.svc.cancel(entry, "typed twice")
    assert conn.execute("SELECT count(*) FROM yarn_lot WHERE id=?", (lot,)).fetchone()[0] == 0
    found = detail(conn, OWNER, Ref(DOCUMENT, entry))
    items = [row[found.effects[0].headers.index("Item")] for row in found.effects[0].rows]
    assert "T-031" in items and lot not in str(found.effects)


def test_bug04_a_picked_item_reads_as_words(conn):
    w = World(conn)
    w.bora()
    lot = w.lot("T-031")
    assert _picked(conn, f"grey|{lot}") == "Grey · T-031"
    assert _picked(conn, f"{lot}|packed_lot_id|{lot}") == "T-031 · T-031"


def test_pd98_the_same_supplier_invoice_twice_is_warned_not_blocked(conn):
    world = World(conn, OWNER)
    first = world.bora(invoice_no="SUP/9")
    again = {"date": date(2026, 12, 1), "party_id": world.supplier, "owner": "own", "credit_days": 30,
             "invoice_no": " sup/9 ", "lines": [world.line("T-099", "Tana")]}  # fmt: skip
    with pytest.raises(Exception, match="(?i)already has invoice sup/9"):
        world.save("bora_entry", again, accept_warnings=False)
    assert first and world.save("bora_entry", again)


def test_the_audit_log_cannot_be_deleted(conn):
    World(conn, OWNER)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute("DELETE FROM audit_log")
