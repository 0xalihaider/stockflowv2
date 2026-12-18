"""Possible-duplicate warnings (SYNC-25): warn, show the match, let the person save anyway."""

from datetime import date

import pytest
from posting_support import purchase
from PySide6.QtWidgets import QMessageBox

from stockflow.services import duplicates
from stockflow.ui.duplicate_warning import confirm_not_duplicate

DAY = date(2026, 12, 18)


def test_a_payment_that_looks_repeated_is_found(conn):
    purchase(conn)
    matches = duplicates.find(conn, "payment", {"party_id": "p1", "amount": "200000", "date": DAY})
    assert matches == ["BE-0001 on 18-12-2026: Rs 200,000.00"]
    assert duplicates.find(conn, "payment", {"party_id": "p1", "amount": "199999", "date": DAY}) == []


def test_a_supplier_bill_that_looks_repeated_is_found(conn):
    purchase(conn)
    bill = {"party_id": "p1", "total": "300000", "date": DAY}
    assert duplicates.find(conn, "purchase_bill", bill) == ["BE-0001 on 18-12-2026: Rs 300,000.00"]
    assert duplicates.find(conn, "purchase_bill", bill | {"party_id": "p2"}) == []


def test_a_screen_registers_its_own_rule(conn, monkeypatch):
    monkeypatch.setattr(duplicates, "RULES", dict(duplicates.RULES))
    assert duplicates.find(conn, "expense", {}) == []
    duplicates.register("expense", lambda c, data: ["EX-0001"])
    assert duplicates.find(conn, "expense", {}) == ["EX-0001"]


@pytest.mark.parametrize(("button", "saves"), [(QMessageBox.StandardButton.Yes, True),
                                              (QMessageBox.StandardButton.No, False)])  # fmt: skip
def test_the_warning_shows_the_match_and_the_person_decides(qtbot, monkeypatch, button, saves):
    shown = []
    monkeypatch.setattr(QMessageBox, "question", lambda parent, title, text, *a: shown.append(text) or button)
    assert confirm_not_duplicate(None, ["EX-0001 on 18-12-2026"]) is saves
    assert "EX-0001 on 18-12-2026" in shown[0]


def test_no_match_asks_nothing(qtbot, monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *a: pytest.fail("asked"))
    assert confirm_not_duplicate(None, [])
