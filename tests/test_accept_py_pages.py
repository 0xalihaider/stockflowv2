"""Acceptance tests of the Phase PY screens (ROADMAP PY-04, 08, 09, 12, 16, 20, 23, 26)."""

from datetime import date

import pytest
from payroll_support import DAY, D, Payroll
from test_operation_pages import add_line, cell, page_of, put, window  # noqa: F401

from stockflow.services.feature_service import FeatureService
from stockflow.ui.pages import worker_ledger as ledger_page


@pytest.fixture
def w(conn):
    return Payroll(conn)


def rows(model):
    return [model.row(i) for i in range(model.rowCount())]


def posted(conn, doc_type):
    return [r[0] for r in conn.execute("SELECT id FROM document WHERE doc_type=? AND status='active'", (doc_type,))]


def printed(qtbot, page, print_it, tmp_path):
    for language in ("en", "ur"):
        page.language.setCurrentIndex(page.language.findData(language))
        target = tmp_path / f"{language}.pdf"
        print_it(to_pdf=target)
        assert target.read_bytes().startswith(b"%PDF") and target.stat().st_size > 1000


def test_py04_add_rates_for_two_jobs(qtbot, conn, w):
    page = page_of(window(qtbot, conn), "payroll.rate_card")
    before = page.model.rowCount()
    for job, amount in (("Fitter", "500"), ("Helper", "50")):
        put(page, job=job, basis="beam", rate=amount, effective_from=date(2026, 1, 1))
        page.save()
    assert page.model.rowCount() == before + 2


def test_py08_the_list_and_an_adjustment_with_a_reason(qtbot, conn, w):
    page = page_of(window(qtbot, conn), "payroll.earnings")
    put(page.form, employee_id=w.weaver, amount="25", adjust_reason="Bonus")
    page.form.confirm = lambda warnings: True
    page.form.save()
    assert posted(conn, "earning_adjustment"), page.form.message.text()
    page.entries.model.reload()
    assert [(r["worker"], r["amount"]) for r in rows(page.entries.model)] == [("Akram", D(25))]


def test_py09_the_grid_is_saved_and_the_switch_hides_it(qtbot, conn, w):
    FeatureService(conn, w.svc.session).set("attendance_register", True)
    page = page_of(window(qtbot, conn), "payroll.attendance")
    page.new()
    assert page.grid.model.rowCount() == 1  # salary workers only
    cell(page.grid.model, 0, "attendance_status", "Half day")
    page.save()
    assert posted(conn, "attendance"), page.message.text()
    assert conn.execute("SELECT count(*) FROM outbox WHERE entity='document'").fetchone()[0]
    FeatureService(conn, w.svc.session).set("attendance_register", False)
    assert "payroll.attendance" not in window(qtbot, conn)._items


def test_py12_an_advance_with_a_plan(qtbot, conn, w):
    page = page_of(window(qtbot, conn), "payroll.advances")
    form = page.form
    form.confirm = lambda warnings: True
    put(form, date=DAY, employee_id=w.weaver, amount="3000", paid_from=w.account, recovery_plan="instalment",
        instalment="500")  # fmt: skip
    form.save()
    page.entries.model.reload()
    [row] = rows(page.entries.model)
    assert (row["outstanding"], row["sync_text"] != "") == (D(3000), True), form.message.text()


def test_py16_py23_create_post_pay_two_and_print_a_slip(qtbot, conn, w, tmp_path):
    w.salary_worker("Zahid", "24000")
    win = window(qtbot, conn)
    page = page_of(win, "payroll.salary_sheet")
    page.form.field("month").set_value("2026-12")
    page.create_sheet()
    assert page.grid.model.rowCount() == 2
    page.save()
    [sheet] = posted(conn, "salary_sheet")
    page.load(sheet)
    page.sheet_pay.account.setCurrentIndex(page.sheet_pay.account.findData(w.account))
    page.sheet_pay.all_btn.click()
    assert len(posted(conn, "pay_worker")) == 2, page.message.text()
    pay = page_of(win, "payroll.pay_worker")
    pay.load(posted(conn, "pay_worker")[0])
    printed(qtbot, pay, pay.print_slip, tmp_path)


def test_py20_build_a_contract_sheet_and_print_it(qtbot, conn, w, tmp_path):
    w.chain_to_loom()
    w.doff("100")
    page = page_of(window(qtbot, conn), "payroll.contract_sheet")
    put(page, date=date(2026, 12, 31), period_from=date(2026, 12, 1), period_to=date(2026, 12, 31))
    page.create_sheet()
    assert page.grid.model.rowCount() == 1, page.message.text()
    page.save()
    [sheet] = posted(conn, "contract_sheet")
    page.load(sheet)
    printed(qtbot, page, page.print_sheet, tmp_path)


def test_py26_running_balance_detail_and_print(qtbot, conn, w, tmp_path, monkeypatch):
    w.advance(w.weaver, "2000")
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "500", "adjust_reason": "x"})
    page = page_of(window(qtbot, conn), "payroll.worker_ledger")
    page.worker.setCurrentIndex(page.worker.findData(w.weaver))
    assert [r["balance"] for r in rows(page.model)] == [D(-2000), D(-1500)]
    assert "1,500" in page.balance.text()
    opened = []
    monkeypatch.setattr(ledger_page, "show_detail", lambda *a: opened.append(a))
    page.table.clicked.emit(page.model.index(0, 0))
    assert opened
    printed(qtbot, page, page.print_khata, tmp_path)
