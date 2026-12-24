"""P6R-10: debit note from Bora Entry "Claim from supplier" (PRD Part 6 §2.1 step 5, FIN-19, PD-76, CC-01)."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import books
from stockflow.services.ops import TYPES, queries
from stockflow.services.ops.base import Context
from stockflow.services.posting import Posting
from stockflow.services.reconciliation import reconcile

D = Decimal


@pytest.fixture
def w(conn):
    return World(conn)


def claimed(w, **over):
    """500 lbs billed at 300 per lb, 492 weighed."""
    lines = [w.line("T-031", "Tana") | {"weighed_lbs": "492"}]
    return w.bora(lines=lines, claim_supplier=True, **over)


def bill(w, doc):
    row = w.conn.execute(
        "SELECT id FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)", (doc,)
    ).fetchone()
    return books.bill_state(w.conn, row[0], date(2026, 12, 1))


def debits(w):
    return w.conn.execute(
        "SELECT source_no, debit FROM ledger_line_live AS l WHERE source_type='debit_note' AND reverses_id IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM ledger_line_live AS r WHERE r.reverses_id = l.id)"
    ).fetchall()


def test_cc01_claim_debits_the_supplier_once_and_reduces_the_bill(w):
    doc = claimed(w)
    data = w.svc.get(doc)["data"]
    assert data["claim_amount"] == "2400" and data["debit_note_no"].startswith("DN-")
    assert [(r[0], D(str(r[1]))) for r in debits(w)] == [(data["debit_note_no"], 2400)]
    state = bill(w, doc)
    assert (state.total, state.paid, state.balance) == (150000, 2400, 147600)
    assert books.party_balance(w.conn, w.supplier) == -147600
    note = w.svc.get(data["debit_note_id"])
    assert (note["doc_type"], note["parent_id"], note["data"]["amount"]) == ("debit_note", doc, "2400")
    assert reconcile(w.conn) == []


def test_no_claim_without_the_tick(w):
    doc = w.bora(lines=[w.line("T-031", "Tana") | {"weighed_lbs": "492"}])
    assert not debits(w) and bill(w, doc).balance == 150000


@pytest.mark.parametrize("weighed", ["500", "508"])
def test_claim_without_a_short_is_refused(w, weighed):
    with pytest.raises(ValidationError) as error:
        w.bora(lines=[w.line("T-031", "Tana") | {"weighed_lbs": weighed}], claim_supplier=True)
    assert error.value.field == "claim_supplier"


def test_excess_on_one_line_does_not_offset_the_short_on_another(w):
    lines = [w.line("T-031", "Tana") | {"weighed_lbs": "492"}, w.line("B-032", "Bana") | {"weighed_lbs": "510"}]
    assert w.svc.get(w.bora(lines=lines, claim_supplier=True))["data"]["claim_amount"] == "2400"


def test_cc01_cancel_reverses_the_claim(w):
    doc = claimed(w)
    note = w.svc.get(doc)["data"]["debit_note_id"]
    w.svc.cancel(doc, "wrong entry")
    assert not debits(w) and books.party_balance(w.conn, w.supplier) == 0
    assert w.svc.get(note)["status"] == "cancelled"
    assert reconcile(w.conn) == []


def test_edit_reposts_the_claim_under_the_same_number(w):
    doc = claimed(w)
    before = w.svc.get(doc)["data"]
    lines = [before["lines"][0] | {"weighed_lbs": "490"}]
    w.save("bora_entry", before | {"lines": lines}, doc_id=doc, reason="reweighed")
    after = w.svc.get(doc)["data"]
    assert (after["debit_note_no"], after["claim_amount"]) == (before["debit_note_no"], "3000")
    assert len(debits(w)) == 1 and bill(w, doc).balance == 147000
    w.save("bora_entry", after | {"claim_supplier": False}, doc_id=doc, reason="no claim")
    assert not debits(w) and bill(w, doc).balance == 150000
    assert w.svc.get(after["debit_note_id"])["status"] == "cancelled"


def test_a_debit_note_is_not_entered_or_changed_on_its_own(w):
    with pytest.raises(ValidationError):
        w.save("debit_note", {"party_id": w.supplier, "amount": "10"})
    note = w.svc.get(claimed(w))["data"]["debit_note_id"]
    with pytest.raises(ValidationError, match="made by another entry"):
        w.svc.cancel(note, "no")


def test_claim_comes_before_paid_now_and_the_extra_is_an_advance(w):
    doc = claimed(w, paid_now="150000", paid_from=w.account)
    assert bill(w, doc).balance == 0
    assert books.party_balance(w.conn, w.supplier) == 2400  # they owe us the claim back
    later = w.bora(date=date(2026, 12, 2), lines=[w.line("T-040", "Tana")])
    assert bill(w, later).paid == 2400
    assert reconcile(w.conn) == []


def test_claim_comes_before_an_older_advance(w):
    w.save("payment", {"date": date(2026, 12, 1), "party_id": w.supplier, "amount": "200000", "account_id": w.account})
    doc = claimed(w)
    assert bill(w, doc).balance == 0
    paid_by = dict(
        w.conn.execute("SELECT source_type, dsum(amount) FROM bill_allocation_live GROUP BY source_type").fetchall()
    )
    assert {k: D(str(v)) for k, v in paid_by.items()} == {"debit_note": 2400, "advance": 147600}


def test_payables_shows_the_negative_line_and_the_total_matches_the_ledger(w):
    doc = claimed(w)
    rows, totals = queries.payables(w.conn, OWNER, today=date(2026, 12, 1))
    note = next(r for r in rows if r["status"] == "Debit note")
    assert (note["bill_no"], note["total"], note["balance"]) == (w.svc.get(doc)["data"]["debit_note_no"], -2400, 0)
    assert totals["owed"] == 147600 == -books.party_balance(w.conn, w.supplier)
    w.svc.cancel(doc, "wrong")
    assert queries.payables(w.conn, OWNER)[0] == []


def test_what_a_paid_bill_cannot_take_is_an_advance(w):
    """The reusable case (P6R-12, PC-07): the source bill is already paid when the claim is made."""
    doc = w.bora(lines=[w.line("T-031", "Tana")], paid_now="150000", paid_from=w.account)
    bill_id = w.conn.execute("SELECT id FROM bill_live WHERE source_id=?", (doc,)).fetchone()[0]
    values = {"party_id": w.supplier, "amount": "2400", "bill_id": bill_id, "notes": "late claim"}
    on = date(2026, 12, 1)
    with transaction(w.conn):
        ctx = Context(w.conn, OWNER, "note-1", "post-1", on, "DN-900", None)
        built = TYPES["debit_note"].build(ctx, values)
        w.svc._store("note-1", "debit_note", ctx, built.data, built.party_id, [], [], None, parent_id=doc)
        built.post(Posting(w.conn, "post-1", "note-1", "DN-900", on, OWNER.user_id))
    assert books.party_balance(w.conn, w.supplier) == 2400
    rows, totals = queries.payables(w.conn, OWNER)
    assert next(r for r in rows if r["status"] == "Debit note")["balance"] == -2400
    assert totals["owed"] == -2400
    later = w.bora(date=date(2026, 12, 2), lines=[w.line("T-040", "Tana")])
    assert bill(w, later).paid == 2400
    assert queries.payables(w.conn, OWNER)[1]["owed"] == 147600


def test_cc01_a_refused_entry_takes_its_claim_and_payment_with_it(w):
    doc = claimed(w, paid_now="1000", paid_from=w.account)
    w.conn.execute("UPDATE outbox SET status='rejected' WHERE entity_id=?", (doc,))
    w.conn.execute("UPDATE document SET sync_state='rejected' WHERE id=? OR parent_id=?", (doc, doc))
    assert books.party_balance(w.conn, w.supplier) == 0
    assert books.account_balance(w.conn, w.account) == 550000


def test_cc01_screens_tick_the_claim_and_show_the_negative_line(qtbot, w):
    from test_operation_pages import add_line, page_of, put, window

    win = window(qtbot, w.conn)
    page = page_of(win, "operations.bora_entry")
    put(page, date=date(2026, 12, 1), party_id=w.supplier, claim_supplier=True)
    add_line(page.grid, yarn_type="Cotton", count="30", use="Tana", lot_no="T-031", bags="5", lbs_per_bag="100",
             weighed_lbs="492", rate_per_10="3000")  # fmt: skip
    assert page.summary_text("claim_amount") == "2,400.00"
    page.save()
    assert page.message.text() == "Saved BE-0001", page.message.text()
    payables = page_of(win, "finance.payables").widget(0)
    rows = [payables.model.row(i) for i in range(payables.model.rowCount())]
    assert [(r["status"], r["total"]) for r in rows] == [("Partly Paid", 150000), ("Debit note", -2400)]
    payables.table.selectRow(1)
    payables.pay()  # a debit note is not paid
    assert win.current_key() == "finance.payables"
