"""BUG-13 (BR-06, INV-R10): an At processor adjustment is fixed once cloth was received on the issue after it.

The server half is supabase/tests/zz_processor_adjustment_test.sql.
"""

import threading
from datetime import date

import pytest
from ops_support import OWNER, World, party
from test_accept_op import on
from test_operation_pages import page_of, put, window

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.connection import connect
from stockflow.services.ops import DocumentService
from stockflow.services.reconciliation import reconcile

DAY = date(2026, 12, 15)
PRINT = "5f000008-0000-4000-8000-000000000001"


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    world.production()
    world.than = world.save("doffing", {"date": date(2026, 12, 11), "loom_id": world.loom, "meters": "100",
                                        "grade": "A", "weight_kg": "25"})  # fmt: skip
    on(conn, "processing")
    printer = party(conn, "Example Printers", "Printer")
    world.issue = world.save("process_issue", {"date": DAY, "process_type_id": PRINT, "party_id": printer,
                                               "rate": "30", "lines": [{"item_id": world.than}]})  # fmt: skip
    return world


def adjust(w, counted="97", **kw):
    data = {"date": DAY, "place": "at_processor", "issue_id": w.issue, "item_id": w.than, "counted": counted,
            "adjust_reason": kw.pop("why", "Statement agreed")}  # fmt: skip
    return w.save("stock_adjustment", data, **kw)


def receive(w, good="97", close=True, **kw):
    return w.save("process_receipt", {"date": DAY, "issue_id": w.issue, "good": good, "close": close}, **kw)


def held(w):
    return w.stock("at_processor", than_id=w.than)


def unbalanced(w):
    return [f.detail for f in reconcile(w.conn) if f.rule == "INV-R10"]


def snapshot(w):
    """Every document, book line, audit line and queued upload."""
    tables = ("document", "stock_movement", "ledger_line", "audit_log", "outbox")
    return {t: [tuple(r) for r in w.conn.execute(f"SELECT * FROM {t} ORDER BY rowid")] for t in tables}  # noqa: S608


def refused(w, doc, receipt):
    """Edit (reason only, then quantity) and cancel are refused, name the receipt and write nothing."""
    before, at = snapshot(w), held(w)
    number = w.svc.get(receipt)["doc_no"]
    old = w.svc.get(doc)["data"]["counted"]
    for attempt in (
        lambda: adjust(w, old, why="Reason only", doc_id=doc, reason="typo"),
        lambda: adjust(w, "80", doc_id=doc, reason="recount"),
        lambda: w.svc.cancel(doc, "wrong"),
    ):
        with pytest.raises(ValidationError, match=f"already used by {number}; cancel that receipt first"):
            attempt()
        assert snapshot(w) == before
        assert held(w) == at


def test_before_a_receipt_the_adjustment_can_be_edited_and_cancelled(w):
    doc = adjust(w)
    assert held(w) == 97
    adjust(w, "95", doc_id=doc, reason="recount")
    assert held(w) == 95
    w.svc.cancel(doc, "wrong")
    assert held(w) == 100


def test_after_a_closing_receipt_edit_and_cancel_are_refused(w):
    doc = adjust(w)
    receipt = receive(w)
    refused(w, doc, receipt)
    assert held(w) == 0
    assert not unbalanced(w)


def test_after_a_part_receipt_too_and_cancelling_the_receipt_frees_it(w):
    doc = adjust(w)
    receipt = receive(w, "50", close=False)
    refused(w, doc, receipt)
    w.svc.cancel(receipt, "entered wrong")
    adjust(w, "95", doc_id=doc, reason="recount")
    assert held(w) == 95


def test_an_adjustment_made_after_a_part_receipt_stays_changeable(w):
    first = receive(w, "50", close=False)
    doc = adjust(w, "47")
    # editing the earlier receipt must not turn it into a later one
    w.save("process_receipt", w.svc.get(first)["data"], doc_id=first, reason="note")
    adjust(w, "45", doc_id=doc, reason="recount")
    w.svc.cancel(doc, "wrong")


def test_a_close_that_took_nothing_still_protects_the_adjustment(w):
    doc = adjust(w, "0")
    receipt = w.save("process_receipt", {"date": DAY, "issue_id": w.issue, "close": True})
    assert not w.conn.execute("SELECT 1 FROM stock_movement WHERE source_id=?", (receipt,)).fetchone()
    refused(w, doc, receipt)


def test_a_receipt_saved_during_an_edit_never_leaves_cloth_behind(w, db_path):
    """Two connections: whichever takes the write lock first wins; the other is worked out after it."""
    doc = adjust(w)
    data = w.svc.get(doc)["data"] | {"counted": "90"}
    start, errors = threading.Barrier(2), {}

    def run(name, work):
        conn = connect(db_path)
        try:
            start.wait()
            work(DocumentService(conn, OWNER))
        except Exception as e:  # noqa: BLE001
            errors[name] = e
        finally:
            conn.close()

    threads = [
        threading.Thread(target=run, args=("edit", lambda s: s.save(
            "stock_adjustment", data, doc_id=doc, reason="recount", accept_warnings=True))),
        threading.Thread(target=run, args=("receipt", lambda s: s.save(
            "process_receipt", {"date": DAY, "issue_id": w.issue, "good": "90", "close": True},
            accept_warnings=True))),
    ]  # fmt: skip
    for t in threads:
        t.start()
    for t in threads:
        t.join(20)
    assert "receipt" not in errors, errors
    if "edit" in errors:  # the receipt went first
        assert "already used by" in str(errors["edit"])
    assert held(w) == 0
    assert not unbalanced(w)


def test_the_screen_says_why_and_changes_nothing(qtbot, w):
    doc = adjust(w)
    number = w.svc.get(receive(w))["doc_no"]
    page = page_of(window(qtbot, w.conn), "inventory.stock_adjustment")
    page.load(doc)
    before = snapshot(w)
    for act in (page.save, page.cancel_entry):
        page.message.setText("")
        put(page, reason="typo")
        act()
        assert f"already used by {number}; cancel that receipt first" in page.message.text()
        assert snapshot(w) == before
