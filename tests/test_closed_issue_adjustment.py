"""INV-R10 (PRD Part 7 §3.1): no At processor adjustment on a closed issue, until the closing receipt is cancelled.

The server half is supabase/tests/zz_closed_issue_adjustment_test.sql.
"""

# ruff: noqa: F811  (the imported fixture `w` is a test argument)

import pytest
from test_bug13_processor_adjustment import adjust, held, receive, snapshot, unbalanced, w  # noqa: F401

from stockflow.domain.errors import ValidationError


@pytest.mark.parametrize(("good", "close"), [("97", True), ("100", False)], ids=["closing receipt", "all came back"])
def test_a_closed_issue_takes_no_adjustment_until_the_receipt_is_cancelled(w, good, close):
    receipt = receive(w, good, close=close)
    before = snapshot(w)
    for counted in ("5", "97"):
        with pytest.raises(ValidationError, match="PI-.* is closed; cancel the receipt that closed it first"):
            adjust(w, counted)
    assert snapshot(w) == before
    assert held(w) == 0

    w.svc.cancel(receipt, "entered wrong")
    adjust(w, "97")
    assert held(w) == 97
    receive(w, "97")
    assert held(w) == 0
    assert not unbalanced(w)


def test_a_part_received_issue_still_takes_one(w):
    receive(w, "50", close=False)
    adjust(w, "47")
    assert held(w) == 47


def test_an_adjustment_already_on_a_closed_issue_can_still_be_cancelled(w, monkeypatch):
    """Saved before this check: cancelling it is the remedy."""
    receive(w, "100")
    with monkeypatch.context() as m:
        m.setattr("stockflow.services.ops.inventory.issue_status", lambda *a: "Open")
        doc = adjust(w, "5")
    with pytest.raises(ValidationError, match="is closed"):
        adjust(w, "3", doc_id=doc, reason="recount")
    w.svc.cancel(doc, "should not exist")
    assert held(w) == 0
    assert not unbalanced(w)
