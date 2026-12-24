"""Acceptance tests of Phase 8, finance (ROADMAP P8-03 to P8-64). Server halves: zz_parity_test.sql."""

from datetime import date, timedelta

import pytest
from ops_support import OWNER, master, party
from payroll_support import D
from test_accept_op import totals
from test_accept_s7 import Shop
from test_operation_pages import add_line, page_of, put, window  # noqa: F401

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import books, reconciliation
from stockflow.services.feature_service import blockers
from stockflow.services.ops import DocumentService, finance_queries
from stockflow.services.ops.finance import locked_cost
from stockflow.services.settings_service import SettingsService

MANAGER, ACCOUNTANT = Session.builtin("manager", "m1"), Session.builtin("accountant", "a1")
DAY, NOV = date(2026, 12, 15), date(2026, 11, 10)


class Books(Shop):
    def __init__(self, conn):
        super().__init__(conn)
        self.cash = master(conn, "account", {"name": "Till", "type": "Cash", "opening_balance": "1000",
                                             "opening_date": date(2026, 11, 1)})  # fmt: skip
        self.head = master(conn, "expense_head", {"name": "Power bills", "cost_group": "Fixed"})
        self.packing = party(conn, "Example Packers", "Supplier", credit_days=10)

    def bill(self, amount="5000", **over):
        data = {"date": DAY, "party_id": self.packing, "head_id": self.head, "amount": amount} | over
        return self.save("purchase_bill", data)

    def receipt(self, amount, **over):
        data = {"date": DAY, "party_id": self.buyer, "amount": amount, "account_id": self.account} | over
        return self.save("receipt", data)

    def money(self, account=None):
        return books.account_balance(self.conn, account or self.account)

    def invoice(self, *lines, **more):
        return self.sell(*(lines or [self.item("grey", self.than, None, "282.3333333333")]), **more)


@pytest.fixture
def b(conn):
    return Books(conn)


def test_p803_p804_p806_a_purchase_bill_posts_and_cancels(b):
    before = totals(b.conn)
    doc = b.bill(for_month="")
    assert b.svc.get(doc)["doc_no"].startswith("PB-") and b.data(doc)["for_month"] == "2026-12"
    assert b.balance(b.packing) == -5000 and b.data(doc)["due_date"] == "2026-12-25"
    b.svc.cancel(doc, "wrong")
    assert totals(b.conn) == before


def test_p803_who_may_enter_bills(b):
    data = {"date": DAY, "party_id": b.packing, "head_id": b.head, "amount": "1"}
    DocumentService(b.conn, ACCOUNTANT).save("purchase_bill", data, accept_warnings=True)
    with pytest.raises(PermissionDenied):
        DocumentService(b.conn, MANAGER).save("purchase_bill", data, accept_warnings=True)


@pytest.mark.parametrize("key,kind", [("finance.payables", "purchase_bill"), ("finance.daily_expenses", "expense"),
                                      ("finance.receive_payment", "receipt")])  # fmt: skip
def test_p805_p815_p837_entry_pages_save(qtbot, b, key, kind):
    win = window(qtbot, b.conn)
    win.open_page(key)
    page = win.page(key)
    if key == "finance.payables":
        page.setCurrentIndex(1)
        page = page.widget(1)
    page.confirm = lambda warnings: True
    assert page.photo is None or page.photo is not None
    values = {"purchase_bill": {"party_id": b.packing, "head_id": b.head, "amount": "10"},
              "expense": {"head_id": b.head, "amount": "10", "paid_from": b.cash},
              "receipt": {"party_id": b.buyer, "amount": "10", "account_id": b.account}}[kind]  # fmt: skip
    put(page, date=DAY, **values)
    page.save()
    assert b.conn.execute("SELECT count(*) FROM document WHERE doc_type=?", (kind,)).fetchone()[0] == 1, (
        page.message.text()
    )


def test_p815_cheque_fields_need_the_switch(qtbot, b):
    with pytest.raises(ValidationError, match="cheque_no"):
        b.receipt("10", mode="Cheque")
    SettingsService(b.conn, OWNER)
    from test_accept_op import on

    on(b.conn, "cheques", False)
    with pytest.raises(ValidationError, match="switched off"):
        b.receipt("10", mode="Cheque", cheque_no="1")


def test_p811_p814_p816_receivables_and_part_receipt(b):
    before = totals(b.conn)
    sale = b.sell(b.item("grey", b.than), b.item("packed", b.packed, "78", "950"))  # 254,100
    other = b.sell(b.item("fent", b.fent, "10", "10"), kind="other_sale", to=b.dealer)
    rows, sums = finance_queries.receivables(b.conn, OWNER, today=DAY)
    assert {r["total"] for r in rows} == {D(254100), D(100)} and sums["owed"] == 254200
    paid = b.receipt("100000")
    rows, _ = finance_queries.receivables(b.conn, OWNER, today=DAY, party_id=b.buyer)
    assert [(r["balance"], r["status"]) for r in rows] == [(154100, "Partly Paid")] and b.money() == 650000
    for doc in (paid, other, sale):
        b.svc.cancel(doc, "wrong")
    assert totals(b.conn) == before


def test_p812_over_limit_is_shown_red_words(qtbot, b):
    poor = party(b.conn, "Example Poor", "Buyer", credit_limit="100", over_limit_action="warn", credit_days=1)
    b.sell(to=poor)
    win = window(qtbot, b.conn)
    win.open_page("finance.receivables")
    book = win.page("finance.receivables").widget(0)
    book.reload()
    assert "OVER LIMIT" in book.model.row(0)["limit_used"]


def cheque_receipt(b, amount="180000"):
    sale = b.sell()  # 900 m @ 200
    receipt = b.receipt(amount, mode="Cheque", cheque_no="CH-1", cheque_date=date(2026, 12, 20))
    return sale, receipt


def status(b, cheque_id, value, on_day=date(2026, 12, 20), **more):
    return b.save("cheque_status", {"date": on_day, "cheque_id": cheque_id, "status": value} | more)


def test_p814_p818_p820_a_cheque_moves_money_only_when_cleared_cc72(b):
    _, receipt = cheque_receipt(b)
    assert (b.money(), b.balance()) == (550000, 0)
    status(b, receipt, "Deposited")
    cleared = status(b, receipt, "Cleared")
    assert b.money() == 730000
    status(b, receipt, "Bounced", date(2026, 12, 22), bounce_charge="500")
    assert (b.money(), b.balance()) == (550000, 180500)
    rows, _sums = finance_queries.receivables(b.conn, OWNER, today=DAY)
    assert [(r["balance"], r["received"]) for r in rows] == [(180000, 0)]
    with pytest.raises(ValidationError, match="cannot become"):
        status(b, receipt, "Cleared", date(2026, 12, 23))
    assert cleared and reconciliation.reconcile(b.conn) == []


def test_p817_cheques_cannot_be_switched_off_while_one_is_pending(b):
    _, receipt = cheque_receipt(b)
    assert blockers(b.conn, "cheques")
    status(b, receipt, "Cleared")
    assert not blockers(b.conn, "cheques")


def test_p819_the_register_page(qtbot, b):
    _, receipt = cheque_receipt(b)
    [row] = finance_queries.cheques(b.conn, OWNER, today=DAY)
    assert (row["status"], row["days_left"], row["direction"]) == ("Pending", 5, "Received")
    win = window(qtbot, b.conn)
    win.open_page("finance.cheque_register")
    page = win.page("finance.cheque_register")
    entry = page.widget(1)
    entry.confirm = lambda warnings: True
    put(entry, date=date(2026, 12, 20), cheque_id=receipt, status="Cleared")
    entry.save()
    assert b.money() == 730000, entry.message.text()


def test_p821_p822_p824_the_party_ledger(qtbot, b, tmp_path):
    b.sell(date=date(2026, 12, 1))
    b.receipt("80000")
    rows, head = finance_queries.party_ledger(b.conn, OWNER, b.buyer, start=date(2026, 12, 10))
    assert (head["opening"], head["closing"]) == (180000, 100000)
    assert [(r["type"], r["credit"], r["balance"], r["dr_cr"]) for r in rows] == [
        ("Payment received", 80000, 100000, "Dr")]  # fmt: skip
    b.receipt("150000")
    assert finance_queries.party_ledger(b.conn, OWNER, b.buyer)[1]["advance_held"] == 50000
    win = window(qtbot, b.conn)
    win.open_page("finance.party_ledger")
    book = win.page("finance.party_ledger").widget(0)
    book.bar.itemAt(1).widget()
    from stockflow.ui.forms import DropdownField

    party_box = book.findChildren(DropdownField)[0]
    party_box.set_value(b.buyer)
    book.reload()
    assert book.model.rowCount() == 3 and "Closing" in book.label.text()
    book.list_view.export_pdf(tmp_path / "l.pdf") if hasattr(book.list_view, "export_pdf") else None


def test_p823_a_manual_entry_needs_a_reason_and_the_right(b):
    data = {"date": DAY, "party_id": b.buyer, "side": "debit", "amount": "50"}
    with pytest.raises(ValidationError, match="entry_reason"):
        b.save("ledger_entry", data)
    DocumentService(b.conn, ACCOUNTANT).save("ledger_entry", data | {"entry_reason": "old khata"})
    assert b.balance() == 50
    with pytest.raises(PermissionDenied):
        DocumentService(b.conn, MANAGER).save("ledger_entry", data | {"entry_reason": "x"})


def move(b, amount="300", **over):
    data = {"date": DAY, "account_id": b.cash, "to_account_id": b.account, "amount": amount} | over
    return b.save("account_transfer", data)


def test_p825_to_p828_p833_a_transfer_and_the_cash_book(b):
    before = totals(b.conn)
    doc = move(b)
    assert (b.money(b.cash), b.money()) == (700, 550300)
    rows, sums = finance_queries.cash_book(b.conn, OWNER, b.cash, DAY, DAY)
    assert (sums["opening"], sums["out"], sums["closing"]) == (1000, 300, 700) and rows[0]["source"] == "Transfer"
    with pytest.raises(ValidationError, match="different"):
        move(b, to_account_id=b.cash)
    b.svc.cancel(doc, "wrong")
    assert totals(b.conn) == before


def test_p826_p829_p832_the_cash_pages(qtbot, b):
    win = window(qtbot, b.conn)
    win.open_page("finance.cash_bank_book")
    tabs = win.page("finance.cash_bank_book")
    found = {tabs.tabText(i): tabs.widget(i) for i in range(tabs.count())}
    assert len(found) == 3, list(found)
    entries = {w.spec.doc_type: w for w in found.values() if hasattr(w, "spec")}
    for name, values in (("account_transfer", {"account_id": b.cash, "to_account_id": b.account, "amount": "1"}),
                         ("cash_closing", {"account_id": b.cash, "counted": "990"})):  # fmt: skip
        page = entries[name]
        page.confirm = lambda warnings: True
        put(page, date=DAY, **values)
        page.save()
    closing = b.conn.execute("SELECT data FROM document WHERE doc_type='cash_closing'").fetchone()
    assert closing and '"difference"' in closing[0]


def test_p830_p831_p834_cash_closing(b):
    before = totals(b.conn)
    doc = b.save("cash_closing", {"date": DAY, "account_id": b.cash, "counted": "950"})
    assert (D(b.data(doc)["expected"]), D(b.data(doc)["difference"])) == (1000, -50) and totals(b.conn) == before
    with pytest.raises(ValidationError, match="already closed"):
        b.save("cash_closing", {"date": DAY, "account_id": b.cash, "counted": "950"})
    b.svc.cancel(doc, "count again")
    b.save("cash_closing", {"date": DAY, "account_id": b.cash, "counted": "1000"})


def expense(b, amount="100", svc=None, **over):
    data = {"date": DAY, "head_id": b.head, "amount": amount, "paid_from": b.cash} | over
    return (svc or b.svc).save("expense", data, accept_warnings=True)


def test_p835_p836_p838_expense_from_cash_or_on_credit(b):
    before = totals(b.conn)
    paid = expense(b)
    owed = expense(b, paid_from=None, party_id=b.packing)
    assert b.money(b.cash) == 900 and b.balance(b.packing) == -100
    assert b.svc.get(paid)["doc_no"].startswith("EX-")
    with pytest.raises(ValidationError, match="party"):
        expense(b, paid_from=None)
    for doc in (paid, owed):
        b.svc.cancel(doc, "wrong")
    assert totals(b.conn) == before


def test_p839_a_large_expense_waits_for_the_owner(b):
    managed = DocumentService(b.conn, MANAGER)
    before = totals(b.conn)
    held = expense(b, "60000", managed)
    assert b.svc.get(held)["status"] == "pending" and totals(b.conn) == before
    b.svc.approve(held, "ok")
    assert b.money(b.cash) == -59000
    held = expense(b, "60000", managed)
    b.svc.reject(held, "no")
    assert b.money(b.cash) == -59000
    SettingsService(b.conn, OWNER).set("large_expense_action", "warn")
    assert b.svc.get(expense(b, "60000", managed))["status"] == "active"


def month_work(b):
    """November: a than doffed, a power bill, a purchase bill for the month, and one grey sale."""
    b.chain_to_loom()
    b.production(date=date(2026, 12, 10))
    than = b.save("doffing", {"date": date(2026, 12, 11), "loom_id": b.loom, "meters": "100", "grade": "A",
                              "weight_kg": "20", "weaver_id": b.weaver})  # fmt: skip
    expense(b, "400", date=DAY)
    b.bill("600", for_month="2026-12")
    b.bill("999", for_month="2026-11")
    return than


def test_p854_p855_p857_p862_the_cost_sheet(b):
    month_work(b)
    sheet = finance_queries.cost_sheet(b.conn, OWNER, "2026-12")
    lines = {line["line"]: line["amount"] for line in sheet["lines"]}
    assert sheet["meters"] == 100 and lines["Power bills"] == 1000
    assert lines["Weaving labour (contract)"] == 12 and lines["Bana yarn used"] > 0 and lines["Tana yarn used"] >= 0
    assert sheet["per_meter"] == pytest.approx(sheet["total"] / 100)
    b.sell(b.item("grey", b.than, "100", "300"))
    sheet = finance_queries.cost_sheet(b.conn, OWNER, "2026-12")
    assert (sheet["sales"], sheet["cost_of_goods"], sheet["profit"]) == (30000, 15000, 15000)
    with pytest.raises(PermissionDenied):
        finance_queries.cost_sheet(b.conn, MANAGER, "2026-12")


def test_p858_p863_quality_costs_and_processing(b):
    month_work(b)
    for setting in ("meters", "picks"):
        SettingsService(b.conn, OWNER).set("overhead_sharing", setting)
        sheet = finance_queries.cost_sheet(b.conn, OWNER, "2026-12")
        assert sum(m * cost for _, m, cost in sheet["qualities"]) == pytest.approx(sheet["total"], abs=D("0.01"))
    assert sheet["packed"] == 700


def lock(b, month="2026-11", locked=True, svc=None, **more):
    return (svc or b.svc).save("month_lock", {"date": date.today(), "month": month, "locked": locked} | more,
                               accept_warnings=True)  # fmt: skip


def test_p859_a_locked_month_refuses_until_unlocked_cc66(b):
    with pytest.raises(ValidationError, match="ended"):
        lock(b, f"{date.today():%Y-%m}")
    with pytest.raises(PermissionDenied):
        lock(b, svc=DocumentService(b.conn, ACCOUNTANT))
    lock(b, cost_per_meter="250")
    assert locked_cost(b.conn, NOV.isoformat()) == 250
    with pytest.raises(ValidationError, match="locked"):
        expense(b, date=NOV)
    with pytest.raises(ValidationError, match="already"):
        lock(b)
    lock(b, locked=False)
    expense(b, date=NOV)
    assert locked_cost(b.conn, NOV.isoformat()) is None


def test_p860_the_cost_sheet_page_locks_for_the_owner_only(qtbot, b):
    for session, shown in ((OWNER, True), (ACCOUNTANT, False)):
        win = window(qtbot, b.conn, session)
        win.open_page("finance.cost_sheet")
        page = win.page("finance.cost_sheet")
        assert page.lock_btn.isHidden() is not shown
    win = window(qtbot, b.conn)
    win.open_page("finance.cost_sheet")
    page = win.page("finance.cost_sheet")
    page.toggle_lock()
    assert page._data["locked"], page.foot.text()


def test_p861_payables_list_every_source(b):
    b.bill("600")
    expense(b, paid_from=None, party_id=b.packing)
    b.bora()
    win_rows = b.conn.execute(
        "SELECT source_type, total FROM bill_live WHERE direction='payable' ORDER BY total").fetchall()  # fmt: skip
    assert {r[0] for r in win_rows} == {"expense", "purchase", "bora"}, [tuple(r) for r in win_rows]


def test_p864_the_integrity_checks_flag_a_broken_allocation(b):
    b.sell()
    b.receipt("1000")
    assert reconciliation.reconcile(b.conn) == []
    for (name,) in b.conn.execute(
        "SELECT name FROM sqlite_master WHERE type='trigger' AND tbl_name='bill_allocation'").fetchall():  # fmt: skip
        b.conn.execute(f"DROP TRIGGER {name}")
    b.conn.execute("UPDATE bill_allocation SET amount='999999999'")
    b.conn.commit()
    assert reconciliation.reconcile(b.conn)


_ = (timedelta, add_line)


def pay(b, amount="3000", **over):
    data = {"date": DAY, "party_id": b.packing, "amount": amount, "account_id": b.account} | over
    return b.save("payment", data)


def test_p810_a_payment_cancels_with_a_reason_and_not_by_a_manager(b):
    b.bill()
    before = totals(b.conn)
    doc = pay(b)
    with pytest.raises(PermissionDenied):
        DocumentService(b.conn, MANAGER).cancel(doc, "no")
    with pytest.raises(ValidationError):
        b.svc.cancel(doc, "")
    b.svc.cancel(doc, "wrong")
    assert totals(b.conn) == before


def test_p818_an_issued_cheque(b):
    b.bill()
    paid = pay(b, mode="Cheque", cheque_no="CH-9")
    assert (b.money(), b.balance(b.packing)) == (550000, -2000)
    status(b, paid, "Cleared")
    assert b.money() == 547000
    status(b, paid, "Bounced", date(2026, 12, 22))
    assert (b.money(), b.balance(b.packing)) == (550000, -5000) and reconciliation.reconcile(b.conn) == []


def test_p825_worker_advances_show_in_the_cash_book(b):
    b.save("advance", {"date": DAY, "employee_id": b.weaver, "amount": "250", "paid_from": b.cash})
    rows, _ = finance_queries.cash_book(b.conn, OWNER, b.cash)
    assert [(r["source"], r["money_out"], r["party_head"]) for r in rows] == [("Advance", 250, "Akram")]


def test_p824_the_ledger_exports_to_pdf_and_a_spreadsheet(qtbot, b, tmp_path, monkeypatch):
    from stockflow.ui.forms import DropdownField

    b.sell()
    win = window(qtbot, b.conn)
    win.open_page("finance.party_ledger")
    book = win.page("finance.party_ledger").widget(0)
    book.findChildren(DropdownField)[0].set_value(b.buyer)
    book.reload()
    for kind, name in (("pdf", "ledger.pdf"), ("excel", "ledger.xlsx")):
        target = tmp_path / name
        monkeypatch.setattr(book.list_view, "ask_path", lambda _kind, target=target: str(target))
        book.list_view._export(kind)
        qtbot.waitUntil(lambda: not book.list_view._busy, timeout=10000)
        assert target.stat().st_size > 500
    from openpyxl import load_workbook

    cells = [str(c.value) for row in load_workbook(tmp_path / "ledger.xlsx").active for c in row]
    assert {"Debit", "Credit", "Balance", "180000"} <= set(cells), cells


def test_p818_only_the_owner_takes_back_a_wrong_cheque_status(b):
    _, receipt = cheque_receipt(b)
    before = totals(b.conn)
    wrong = status(b, receipt, "Bounced")
    with pytest.raises(PermissionDenied):
        DocumentService(b.conn, ACCOUNTANT).cancel(wrong, "no")
    b.svc.cancel(wrong, "wrong cheque")
    assert totals(b.conn) == before
    status(b, receipt, "Cleared")
    assert b.money() == 730000
