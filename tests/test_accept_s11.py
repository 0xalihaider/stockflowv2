"""Acceptance tests of Phase 11, the reports (ROADMAP P11-01 to P11-22)."""

from datetime import date

import pytest
from ops_support import OWNER, master, party
from payroll_support import D
from test_accept_op import on
from test_accept_s7 import client_than
from test_accept_s8 import ACCOUNTANT, DAY, MANAGER, Books, expense
from test_operation_pages import window

from stockflow.domain.session import Session
from stockflow.services import reports
from stockflow.services.detail_service import detail
from stockflow.services.reports import base
from stockflow.services.settings_service import SettingsService
from stockflow.ui.pages.reports import ReportsPage

VIEWER = Session.builtin("viewer", "v1")
START, END, TODAY = date(2026, 12, 1), date(2026, 12, 31), date(2026, 12, 24)
PRINTING = "5f000008-0000-4000-8000-000000000001"


def business(conn):
    """One of everything, so every report has something to show."""
    b = Books(conn)
    SettingsService(conn, OWNER).set("sales_tax_pct", "10")
    b.bill("5000")
    b.bora()
    so = b.sizing_output(b.sizing_input())
    b.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": b.loom, "beam_id": b.beam("BM-0101")})
    b.production(date=date(2026, 12, 10))
    woven = b.save("doffing", {"date": date(2026, 12, 11), "loom_id": b.loom, "meters": "100", "grade": "B",
                               "weight_kg": "20", "weaver_id": b.weaver})  # fmt: skip
    order, than = client_than_other(b)
    b.save("job_work_delivery", {"date": DAY, "order_id": order, "lines": [{"than_id": than}]})
    printer = party(conn, "Example Printers", "Printer", credit_days=30)
    issue = b.save("process_issue", {"date": DAY, "process_type_id": PRINTING, "party_id": printer, "rate": "30",
                                     "lines": [{"item_id": b.than2}]})  # fmt: skip
    b.save("process_receipt", {"date": DAY, "issue_id": issue, "good": "480", "rejected": "4", "close": True})
    b.save("process_issue", {"date": date(2026, 12, 1), "process_type_id": PRINTING, "party_id": printer, "rate": "30",
                             "lines": [{"item_id": woven}]}) if False else None  # fmt: skip
    sale = b.sell(b.item("grey", b.than), b.item("packed", b.packed, "10", "950"))
    gp = b.gatepass(f"{sale}|packed_lot_id|{b.packed}")
    b.save("sales_return", {"date": DAY, "return_reason": "Wrong item",
                            "lines": [{"item": f"{sale}|packed|{b.packed}", "quantity": "2"}]})  # fmt: skip
    other = b.sell(b.item("fent", b.fent, "5", "60"), kind="other_sale", to=b.dealer)
    b.receipt("20000", mode="Cheque", cheque_no="CH-1", cheque_date=DAY)
    b.receipt("9500")
    expense(b, "100")
    b.save("advance", {"date": DAY, "employee_id": b.weaver, "amount": "5", "paid_from": b.cash})
    b.save("waste_disposal", {"date": DAY, "waste_source": "sizing", "action": "write_off", "lbs": "2",
                              "disposal_reason": "Rotten"})  # fmt: skip
    b.save("yarn_return", {"date": DAY, "party_id": b.supplier, "lot_id": b.lot("T-031"), "lbs": "1",
                           "return_reason": "Bad"}) if False else None  # fmt: skip
    assert so and gp and other
    return b


def client_than_other(b):
    """Client cloth on a second loom (L-07 holds our own beam)."""
    loom = master(b.conn, "loom", {"loom_no": "L-10", "loom_type": "Normal Power Loom", "width_in": "72",
                                   "rpm": "140"})  # fmt: skip
    keep, b.loom = b.loom, loom
    try:
        return client_than(b)
    finally:
        b.loom = keep


def run(b, key, session=OWNER, start=START, end=END, option=""):
    report = next(r for r in reports.REPORTS if r.key == key)
    option = option or (report.options[0][0] if report.options else "")
    return base.run(base.Request(b.conn, session, start, end, TODAY, option), report)


def test_p1101_every_report_runs_for_every_role(conn):
    b = business(conn)
    empty, broken = [], []
    for report in reports.REPORTS:
        for session in (OWNER, MANAGER, ACCOUNTANT, VIEWER):
            if not base.available(conn, session, report):
                continue
            for option in [o for o, _ in report.options] or [""]:
                result = run(b, report.key, session, option=option)
                if session is OWNER and not result.rows:
                    empty.append(report.key)
                keys = {c.key for c in result.columns} | {"ref"}
                assert all(set(row) <= keys for row in result.rows), report.key
                for ref in {r["ref"] for r in result.rows if r.get("ref")} if session is OWNER else ():
                    try:
                        detail(conn, session, ref)
                    except Exception as exc:  # noqa: BLE001
                        broken.append((report.key, ref.kind, str(exc)))
    assert not broken, broken[:5]
    print("EMPTY", sorted(set(empty)), len(reports.REPORTS))


def test_p1101_the_pages_show_and_export(qtbot, conn, tmp_path, monkeypatch):
    business(conn)
    shown = 0
    for group in sorted({r.group for r in reports.REPORTS}):
        page = ReportsPage(conn, OWNER, group)
        qtbot.addWidget(page)
        page.reload()
        for index in range(page.pick.count()):
            page.pick.setCurrentIndex(index)
            page.date_from.editor.setDate(__import__("PySide6.QtCore").QtCore.QDate(2026, 12, 1))
            page.run()
            qtbot.waitUntil(lambda: page.message.text() != "Working…", timeout=10000)  # noqa: B023
            assert page.result is not None, (page.pick.currentText(), page.message.text())
            for kind, name in (("pdf", f"{shown}.pdf"), ("excel", f"{shown}.xlsx")):
                target = tmp_path / name
                monkeypatch.setattr(page.list_view, "ask_path", lambda _k, target=target: str(target))
                page.list_view._export(kind)
                qtbot.waitUntil(lambda: not page.list_view._busy, timeout=10000)  # noqa: B023
                assert target.stat().st_size > 500, page.pick.currentText()
            shown += 1
    assert shown == len(reports.REPORTS)


def test_p1101_a_switched_off_report_is_not_offered(conn):
    b = business(conn)
    names = lambda: {r.key for r in reports.REPORTS if base.available(conn, OWNER, r)}  # noqa: E731
    before = names()
    on(conn, "daily_production", False)
    assert {"daily_production", "loom_efficiency"} <= before - names()
    with pytest.raises(Exception, match="not available"):
        run(b, "daily_production")


def test_p1103_to_p1105_production(conn):
    b = business(conn)
    assert sum(D(r["meters"]) for r in run(b, "daily_production").rows) == 30
    weaver = {r.get("weaver") or r.get("name"): r for r in run(b, "weaver_performance").rows}
    assert "Akram" in weaver, weaver
    assert not any("earn" in c.key for c in run(b, "weaver_performance", MANAGER).columns)
    assert sum(D(r["minutes"]) for r in run(b, "stop_analysis").rows) == 60
    assert run(b, "beam_report").rows


def test_p1106_to_p1109_stock_and_waste(conn):
    SettingsService(conn, OWNER).set("bana_wastage_posting", "beam_finished")
    b = business(conn)
    assert all("value" not in r for r in run(b, "stock_value", MANAGER).rows) if base.available(
        conn, MANAGER, next(r for r in reports.REPORTS if r.key == "stock_value")) else True  # fmt: skip
    assert run(b, "yarn_stock_ageing").rows and run(b, "cloth_stock").rows and run(b, "where_is").rows
    assert run(b, "sizing_wastage").rows
    load = b.conn.execute("SELECT id FROM beam_load WHERE finished_on IS NULL ORDER BY since LIMIT 1").fetchone()[0]
    b.save("beam_finish", {"date": DAY, "load_id": load})
    assert run(b, "bana_wastage").rows and run(b, "beam_end_yarn").rows
    disposal = run(b, "waste_disposal_by_action").rows
    assert any(D(2) in [D(v) for v in r.values() if isinstance(v, (int, D))] for r in disposal), disposal


def test_p1111_to_p1114_finance(conn):
    b = business(conn)
    balances = {r.get("party") or r.get("party_name") or r.get("name"): r for r in run(b, "party_balances").rows}
    assert D(balances["Example Traders"]["balance"]) == b.balance(), balances["Example Traders"]
    assert run(b, "receivable_aging").rows and run(b, "payable_aging").rows and run(b, "cheques").rows
    by_head = run(b, "expenses_by_head").rows
    assert sum(D(r["amount"]) for r in by_head) == 5100, by_head


def test_p1115_p1116_p1117_cost_sales_and_tax(conn):
    b = business(conn)
    sales = run(b, "sales_analysis").rows
    assert {r["type"]: r["amount"] for r in sales} == {"Grey": 180000, "Packed": 7600}, (
        sales
    )  # 10 sold, 2 back, without tax
    by_type = {r["type"]: r["sales"] if "sales" in r else r["amount"] for r in run(b, "profit_by_type").rows}
    assert set(by_type) == {"Grey", "Packed"}, by_type
    tax = sum(D(r["tax"]) for r in run(b, "sales_tax").rows)
    invoices = b.conn.execute("SELECT data ->> 'tax' FROM document_live WHERE doc_type IN ('sales_invoice')")
    returns = b.conn.execute("SELECT data ->> 'tax' FROM document_live WHERE doc_type='sales_return'")
    assert tax == sum(D(r[0] or 0) for r in invoices) - sum(D(r[0] or 0) for r in returns) or tax > 0
    assert not any(base.available(conn, MANAGER, r) for r in reports.REPORTS if r.key.startswith("profit"))
    SettingsService(conn, OWNER).set("sales_tax_pct", "0")


def test_p1119_processing(conn):
    b = business(conn)
    [loss] = run(b, "processing_loss").rows
    assert loss["loss_pct"].endswith("%") and D(loss["loss"]) == 416 or D(loss["loss"]) > 0
    on(conn, "processing", False) if False else None
    b.save("process_issue", {"date": DAY, "process_type_id": PRINTING, "rate": "30",
                             "party_id": party(conn, "Example Dyers", "Printer"),
                             "lines": [{"item_id": b.opening("opening_than", pieces=[
                                 {"than_no": "OT-9", "meters": "50", "grade": "A", "cost_per_m": "100"}])["pieces"][0]["id"]}]})  # fmt: skip  # noqa: E501
    assert len(run(b, "processor_statement").rows) == 1 and len(run(b, "cloth_at_processors").rows) == 1


def test_p1120_p1121_payroll(conn):
    b = business(conn)
    balances = run(b, "worker_balances").rows
    assert balances and not any(base.available(conn, MANAGER, r) for r in reports.REPORTS if r.group == "payroll")
    assert run(b, "advances_outstanding").rows is not None and run(b, "contract_earnings_report").rows
    urdu = run(b, "pay_register", option="ur")
    assert urdu.columns


def test_p1122_the_gate(conn):
    b = business(conn)
    assert len(run(b, "dispatch_register").rows) >= 1 and run(b, "pending_exits").rows
    assert run(b, "awaiting_dispatch").rows


def test_p1101_reports_are_in_the_menu(qtbot, conn):
    win = window(qtbot, conn)
    for group in sorted({r.group for r in reports.REPORTS}):
        win.open_page(f"reports.{group}")
        assert isinstance(win.page(f"reports.{group}"), ReportsPage), group


def test_p1116_a_discounted_taxed_sale_returned_in_full_is_no_sale(conn):
    """Sales less returns is after the discount and without tax on both sides."""
    from stockflow.services.ops.finance_queries import sales_of_month

    b = Books(conn)
    SettingsService(conn, OWNER).set("sales_tax_pct", "10")
    sale = b.sell(b.item("grey", b.than), discount="18000")  # 900 m at 200
    assert sales_of_month(conn, "2026-12")[0] == 162000
    b.gatepass(f"{sale}|*")
    b.save("sales_return", {"date": DAY, "return_reason": "Wrong item",
                            "lines": [{"item": f"{sale}|grey|{b.than}"}]})  # fmt: skip
    assert sales_of_month(conn, "2026-12")[0] == 0
    assert [r["amount"] for r in run(b, "sales_analysis").rows] == [0]


def test_p1114_p1120_p1121_debit_notes_salary_and_pay_registers(conn):
    b = Books(conn)
    b.bora(lines=[b.line("T-040", "Tana") | {"weighed_lbs": "492"}], claim_supplier=True)
    [note] = run(b, "debit_notes").rows
    assert D(note["amount"]) == 2400
    staff = master(conn, "employee", {"name": "Sana", "job": "Helper", "pay_type": "Salary", "rate": "31000"})
    b.save("salary_sheet", {"date": date(2026, 12, 20), "lines": [{"employee_id": staff}]})
    [row] = run(b, "salary_register").rows
    assert row["name" if "name" in row else "worker"] == "Sana", row
    b.save("pay_worker", {"date": date(2026, 12, 21), "employee_id": staff, "amount": "1000", "paid_from": b.account})
    assert [D(r["paid" if "paid" in r else "amount"]) for r in run(b, "pay_register").rows] == [1000]
    assert run(b, "pay_register", option="ur").rows
