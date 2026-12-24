"""P5-01..P5-07, P8-07..P8-09: Bora Entry, its payment, and paying bills."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World, legacy_gatepasses

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import books
from stockflow.services.ops import DocumentService, NeedsConfirmation, queries

D = Decimal
TODAY = date(2026, 12, 2)


@pytest.fixture
def w(conn):
    return World(conn)


def bill_of(w, doc_id):
    row = w.conn.execute("SELECT id FROM bill WHERE source_id=? ORDER BY rowid DESC", (doc_id,)).fetchone()
    return books.bill_state(w.conn, row[0], TODAY) if row else None


def counts(conn):
    tables = ("document", "stock_movement", "ledger_line", "cash_line", "bill", "gatepass", "outbox", "audit_log")
    return {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}


def test_the_prd_example(w):
    legacy_gatepasses(w.conn)
    doc = w.bora()
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == 500
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 500
    state = bill_of(w, doc)
    assert (state.total, state.balance, state.status) == (300000, 300000, "Unpaid")
    assert w.conn.execute("SELECT due_date FROM bill").fetchone()[0] == "2026-12-31"
    assert books.party_balance(w.conn, w.supplier) == -300000
    row = w.svc.get(doc)
    assert row["doc_no"] == "BE-0001" and row["data"]["bill_total"] == "300000"
    assert w.conn.execute("SELECT direction, returnable FROM gatepass").fetchone()[:] == ("inward", 0)


def test_job_work_yarn_makes_stock_but_no_bill(w):
    lines = [w.line("C-001", "Tana", rate="0")]
    doc = w.bora(party_id=w.client, owner="client", lines=lines)
    assert w.stock("tana_store", owner="client", owner_party_id=w.client) == 500
    assert bill_of(w, doc) is None and books.party_balance(w.conn, w.client) == 0


@pytest.mark.parametrize(
    "change, field",
    [
        ({"party_id": None}, "party_id"),
        ({"lines": []}, "lines"),
        ({"lines": [{"yarn_type": "Cotton", "count": "30", "bags": "1", "rate_per_10": "1"}]}, "use"),
        ({"paid_now": "300001"}, "paid_now"),
    ],
)
def test_blocks(w, change, field):
    before = counts(w.conn)
    with pytest.raises(ValidationError) as error:
        w.bora(**change)
    assert error.value.field == field and counts(w.conn) == before


def test_line_blocks_and_auto_lot_number(w):
    with pytest.raises(ValidationError, match="bags"):
        w.bora(lines=[w.line("T-1", "Tana", bags="0")])
    with pytest.raises(ValidationError, match="rate"):
        w.bora(lines=[w.line("T-1", "Tana", rate="0")])
    w.bora()
    with pytest.raises(ValidationError, match="T-031"):
        w.bora()
    w.bora(lines=[w.line("", "Tana")])
    assert w.lot("T-032")


def test_the_same_form_saved_twice_is_one_entry(w):
    data = {"date": date(2026, 12, 1), "party_id": w.supplier, "lines": [w.line("T-1", "Tana")]}
    first = w.save("bora_entry", data, doc_id="d1", post_id="p1")
    before = counts(w.conn)
    assert w.save("bora_entry", data, doc_id="d1", post_id="p1") == first
    assert counts(w.conn) == before


def test_edit_reverses_and_posts_again(w):
    doc = w.bora()
    lines = w.svc.get(doc)["data"]["lines"]
    lines[0]["bags"], lines[0]["weighed_lbs"] = "4", None
    with pytest.raises(ValidationError, match="reason"):
        w.save("bora_entry", w.svc.get(doc)["data"] | {"lines": lines}, doc_id=doc)
    w.save("bora_entry", w.svc.get(doc)["data"] | {"lines": lines}, doc_id=doc, reason="wrong bags")
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == 400
    assert books.party_balance(w.conn, w.supplier) == -270000
    assert bill_of(w, doc).total == 270000
    assert w.conn.execute("SELECT count(*) FROM audit_log WHERE action='edit' AND entity='document'").fetchone()[0] == 1


def test_cancel_nets_every_book_to_zero(w):
    doc = w.bora(paid_now="100000", paid_from=w.account)
    assert books.account_balance(w.conn, w.account) == 450000
    assert bill_of(w, doc).status == "Partly Paid"
    w.svc.cancel(doc, "entered twice")
    assert w.stock("tana_store") == 0 and w.stock("bana_store") == 0
    assert books.party_balance(w.conn, w.supplier) == 0
    assert books.account_balance(w.conn, w.account) == 550000
    assert bill_of(w, doc).status == "Cancelled"
    assert [r[0] for r in w.conn.execute("SELECT status FROM document")] == ["cancelled", "cancelled"]


def test_manager_cannot_edit_or_cancel_unless_the_setting_allows_own_same_day(conn):
    w = World(conn)
    manager = DocumentService(conn, Session.builtin("manager", "u2"))
    data = {"date": date.today(), "party_id": w.supplier, "lines": [w.line("T-1", "Tana")]}
    doc = manager.save("bora_entry", data, accept_warnings=True)
    with pytest.raises(PermissionDenied):
        manager.cancel(doc, "no")
    with pytest.raises(PermissionDenied):
        manager.save("bora_entry", data, doc_id=doc, reason="x", accept_warnings=True)
    from stockflow.services.settings_service import SettingsService

    SettingsService(conn, OWNER).set("manager_edit_own_same_day", True)
    manager.save("bora_entry", manager.get(doc)["data"], doc_id=doc, reason="typo", accept_warnings=True)


def test_over_limit_warns_and_saves_only_when_accepted(w):
    from stockflow.services.party_service import PartyService

    PartyService(w.conn, OWNER).update(w.supplier, {"credit_limit": "100000"})
    before = counts(w.conn)
    with pytest.raises(NeedsConfirmation) as asked:
        w.svc.save("bora_entry", {"date": date(2026, 12, 1), "party_id": w.supplier, "lines": [w.line("T-1", "Tana")]})
    assert "limit" in asked.value.warnings[0] and counts(w.conn) == before


def test_make_payment_oldest_first_partial_over_and_advance(w):
    old = w.bora(lines=[w.line("T-1", "Tana", bags="1")])  # 30,000
    new = w.bora(date=date(2026, 12, 2), lines=[w.line("T-2", "Tana", bags="1")])
    pay = {"date": date(2026, 12, 3), "party_id": w.supplier, "account_id": w.account, "mode": "Cash"}
    w.save("payment", pay | {"amount": "40000"})
    assert (bill_of(w, old).status, bill_of(w, new).paid) == ("Paid", 10000)
    w.save("payment", pay | {"amount": "25000"})  # 20,000 settles, 5,000 stays as advance
    assert bill_of(w, new).status == "Paid" and books.party_balance(w.conn, w.supplier) == 5000
    third = w.bora(date=date(2026, 12, 4), lines=[w.line("T-3", "Tana", bags="1")])
    assert bill_of(w, third).paid == 5000  # the advance is used by itself
    assert books.account_balance(w.conn, w.account) == 550000 - 65000


def test_payment_blocks_and_cancel(w):
    bora = w.bora(lines=[w.line("T-1", "Tana", bags="1")])
    pay = {"date": date(2026, 12, 3), "party_id": w.supplier, "account_id": w.account, "mode": "Cash"}
    with pytest.raises(ValidationError, match="amount"):
        w.save("payment", pay | {"amount": "0"})
    bill = w.conn.execute("SELECT id FROM bill").fetchone()[0]
    with pytest.raises(ValidationError):
        w.save("payment", pay | {"amount": "10", "allocations": [{"bill_id": bill, "amount": "11"}]})
    paid = w.save("payment", pay | {"amount": "30000"})
    with pytest.raises(ValidationError):  # two payments cannot over-pay one bill
        w.save("payment", pay | {"amount": "1", "allocations": [{"bill_id": bill, "amount": "1"}]})
    with pytest.raises(ValidationError, match="paid"):
        w.svc.cancel(bora, "no")
    w.svc.cancel(paid, "wrong party")
    assert bill_of(w, bora).status == "Unpaid" and books.account_balance(w.conn, w.account) == 550000


def test_a_cheque_moves_no_money_until_it_clears(w):
    w.bora()
    w.save("payment", {"date": TODAY, "party_id": w.supplier, "account_id": w.account, "mode": "Cheque",
                       "cheque_no": "77", "cheque_date": TODAY, "amount": "1000"})  # fmt: skip
    assert books.account_balance(w.conn, w.account) == 550000
    assert books.party_balance(w.conn, w.supplier) == -299000


def test_payables_list(w):
    w.bora()
    w.save("payment", {"date": TODAY, "party_id": w.supplier, "account_id": w.account, "mode": "Cash",
                       "amount": "200000"})  # fmt: skip
    rows, totals = queries.payables(w.conn, OWNER, today=date(2027, 1, 10))
    (row,) = rows
    assert (row["paid"], row["balance"], row["days_overdue"], row["status"]) == (200000, 100000, 10, "Partly Paid")
    assert totals == {"owed": 100000, "due_7_days": 0, "overdue": 100000}
    assert queries.payables(w.conn, OWNER, today=date(2027, 1, 10), status="Paid")[0] == []
    with pytest.raises(PermissionDenied):
        queries.payables(w.conn, Session.builtin("manager"), today=TODAY)
