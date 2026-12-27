"""Regression tests for BUG-01, BUG-02, BUG-03, BUG-06, BUG-07 and BUG-15."""

from decimal import Decimal

import pytest

from stockflow import app
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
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
