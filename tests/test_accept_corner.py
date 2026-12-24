"""Corner cases of PRD Part 17 that no phase test names (P14-15). The others carry their CC number in their name."""

from datetime import date

import pytest
from ops_support import OWNER, World
from payroll_support import D
from test_accept_op import on
from test_accept_py import employees
from test_accept_py import w as payroll_world  # noqa: F401
from test_accept_s7 import Shop
from test_operation_pages import add_line, page_of, put, window  # noqa: F401

from stockflow.services.ops import NeedsConfirmation
from stockflow.services.reconciliation import run_checks
from stockflow.services.settings_service import SettingsService


def test_cc15_with_no_production_rows_the_looms_default_weavers_are_paid_and_the_check_flags_it(conn):
    from stockflow.services import masters
    from stockflow.services.masters import MasterService

    w = World(conn)
    w.chain_to_loom()
    looms = MasterService(conn, OWNER, masters.MASTERS["loom"])
    field = next(f.name for f in masters.MASTERS["loom"].fields if "weaver" in f.name)
    looms.update(w.loom, {field: {"Morning": [w.weaver]}})
    w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A",
                       "weight_kg": "20"})  # fmt: skip
    paid = conn.execute("SELECT dsum(amount) FROM worker_line_live WHERE employee_id=?", (w.weaver,)).fetchone()[0]
    assert D(paid) == 12
    flagged = {r.key for r in run_checks(conn, OWNER).results if r.findings}
    assert "doffing_production" in flagged, flagged


def test_cc44_a_buyer_who_collects_now_gets_the_gatepass_at_once(qtbot, conn):
    s = Shop(conn)
    win = window(qtbot, conn)
    win.open_page("sales.invoice")
    page = page_of(win, "sales.invoice")
    page.confirm = lambda warnings: True
    put(page, date=date(2026, 12, 15), party_id=s.buyer)
    add_line(page.grid, item=f"grey|{s.than}", quantity="900", rate="200")
    page.collect_btn.click()
    [(sale,)] = conn.execute("SELECT id FROM document WHERE doc_type='sales_invoice'").fetchall()
    gate = win.page("sales.dispatch_gatepass").widget(0)
    assert [line["item"] for line in gate.data()["lines"]] == [f"{sale}|*"], gate.data()


def test_cc56_salary_to_contract_mid_month(payroll_world):  # noqa: F811
    w = payroll_world
    employees(w.conn).update(w.salaried, {"pay_type": "Contract", "effective_date": date(2026, 12, 16)})
    line = w.data(w.sheet({"employee_id": w.salaried}))["lines"][0]
    assert round(D(line["gross"]), 2) == round(15 * D(30000) / 31, 2), line


_ = (pytest, SettingsService)


@pytest.mark.parametrize("daily_production", [True, False])
def test_cc15_a_doffing_that_pays_nobody_asks_first(conn, daily_production):
    w = World(conn)
    w.chain_to_loom()
    on(conn, "daily_production", daily_production)
    data = {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "100", "grade": "A", "weight_kg": "20"}
    with pytest.raises(NeedsConfirmation, match="nobody earns"):
        w.svc.save("doffing", data)
    assert conn.execute("SELECT count(*) FROM document WHERE doc_type='doffing'").fetchone()[0] == 0
    w.svc.save("doffing", data, accept_warnings=True)
    assert conn.execute("SELECT count(*) FROM worker_line_live").fetchone()[0] == 0
