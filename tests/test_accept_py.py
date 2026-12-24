"""Acceptance tests of Phase PY, services (ROADMAP PY-01 to PY-29). The server halves are in zz_parity_test.sql
(payroll documents and worker ledger) and zz_accept_py_test.sql."""

from datetime import date

import pytest
from ops_support import OWNER, master
from payroll_support import DAY, D, Payroll

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import available, migrate
from stockflow.services.feature_service import FeatureService
from stockflow.services.masters import EMPLOYEE, RATE_CARD, MasterService
from stockflow.services.ops import DocumentService
from stockflow.services.ops.earnings import earning_lines
from stockflow.services.ops.worker_advances import advance_rows
from stockflow.services.ops.worker_ledger import ledger
from stockflow.services.settings_service import SettingsService

ACCOUNTANT = Session.builtin("accountant", "a1")
MANAGER = Session.builtin("manager", "m1")


@pytest.fixture
def w(conn):
    return Payroll(conn)


@pytest.fixture
def loom(w):
    """A beam running, so thans can be doffed."""
    w.chain_to_loom()
    return w


def employees(conn, session=OWNER):
    return MasterService(conn, session, EMPLOYEE)


def rate(conn, amount, **more):
    data = {"job": "Weaver", "basis": "meter", "rate": amount, "effective_from": date(2026, 1, 1)} | more
    return master(conn, "rate_card", data)


def lines(conn, worker):
    return [tuple(r) for r in conn.execute(
        "SELECT kind, amount FROM worker_line_live WHERE employee_id=? ORDER BY created_at, id", (worker,))]  # fmt: skip  # noqa: E501


# -- PY-01, PY-02: employees ---------------------------------------------------------------------------------------
def test_py01_pay_is_kept_apart_and_opening_posts_one_line(w):
    worker = w.salary_worker("Open", "20000", opening_balance="1500", opening_date=date(2026, 12, 1))
    assert "rate" not in [r[1] for r in w.conn.execute("PRAGMA table_info(employee)")]
    assert w.conn.execute("SELECT rate FROM employee_pay WHERE id=?", (worker,)).fetchone()[0] == D(20000)
    assert [(k, D(a)) for k, a in lines(w.conn, worker)] == [("opening", D(1500))]


def test_py01_an_upgrade_keeps_every_employee(tmp_path, monkeypatch):
    from stockflow.infrastructure.db import migrations

    every = available()
    conn = connect(tmp_path / "old.sqlite3")
    monkeypatch.setattr(migrations, "available", lambda: [m for m in every if m[0] < 41])
    migrate(conn, tmp_path / "backups")
    conn.execute(
        "INSERT INTO employee (id, employee_code, name, job, pay_type, active, version, sync_state) "
        "VALUES ('e1', 'E-001', 'Old', 'Weaver', 'Per pick', 1, 1, 'synced')"
    )
    monkeypatch.setattr(migrations, "available", lambda: every)
    migrate(conn, tmp_path / "backups")
    assert tuple(conn.execute("SELECT name, pay_type FROM employee").fetchone()) == ("Old", "Per pick")
    conn.close()


def test_py02_pay_types_cannot_overlap(w):
    with pytest.raises(ValidationError, match="must be after"):
        employees(w.conn).update(w.salaried, {"pay_type": "Contract", "effective_date": date(2026, 1, 1)})


def test_py02_cannot_deactivate_with_a_balance(w):
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "10", "adjust_reason": "x"})
    with pytest.raises(ValidationError, match="balance is not zero"):
        employees(w.conn).set_active(w.weaver, False)


def test_py02_a_manager_reads_no_pay(w):
    row = employees(w.conn, MANAGER).get(w.salaried)
    assert not {"rate", "current_balance", "pay_history", "opening_balance"} & set(row)
    assert row["name"] == "Saleem" and row["job"] == "Weaver"


# -- PY-03, PY-04: rate card ---------------------------------------------------------------------------------------
def test_py03_cc54_a_rate_change_applies_by_doffing_date(loom):
    rate(loom.conn, "0.20", effective_from=date(2026, 12, 15))
    before = loom.doff("100", date=date(2026, 12, 14))
    after = loom.doff("100", date=date(2026, 12, 15))
    assert [
        D(r[0])
        for r in (
            loom.conn.execute("SELECT amount FROM worker_line WHERE source_id=?", (d,)).fetchone()
            for d in (before, after)
        )
    ] == [12, 20]


def test_py03_quality_and_grade_beat_quality_only(loom):
    rate(loom.conn, "0.30", quality_id=loom.quality)
    rate(loom.conn, "0.40", quality_id=loom.quality, grade="A")
    than = loom.doff("100")
    assert D(loom.conn.execute("SELECT amount FROM worker_line WHERE source_id=?", (than,)).fetchone()[0]) == 40


def test_py03_accountant_views_only(w):
    service = MasterService(w.conn, ACCOUNTANT, RATE_CARD)
    assert service.list_page()
    with pytest.raises(PermissionDenied):
        service.create({"job": "Weaver", "basis": "beam", "rate": "50", "effective_from": DAY})


def test_py04_switch_off_is_refused_while_a_balance_exists(w):
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "10", "adjust_reason": "x"})
    with pytest.raises(ValidationError):
        FeatureService(w.conn, OWNER).set("contract_pay", False)


# -- PY-05 to PY-08: earnings ---------------------------------------------------------------------------------------
def test_py05_shift_meters_split_the_pay_cc13(loom):
    rate(loom.conn, "20", effective_from=date(2026, 12, 1))
    loom.production(meters="30", weaver_id=loom.weaver, shift="Morning")
    loom.production(meters="10", weaver_id=loom.second, shift="Night", bana_lbs="1")
    than = loom.doff("1000")
    assert (loom.owed(loom.weaver), loom.owed(loom.second)) == (D(15000), D(5000))
    post = loom.conn.execute("SELECT client_doc_id FROM outbox WHERE entity_id=?", (than,)).fetchone()[0]
    loom.svc.save("doffing", {}, post_id=post)  # a replay of the same entry changes nothing
    assert loom.owed(loom.weaver) == D(15000)


def test_py05_a_missing_rate_blocks_and_names_the_worker(loom):
    helper = master(loom.conn, "employee", {"name": "Nadeem", "job": "Fitter", "pay_type": "Contract"})
    with pytest.raises(ValidationError, match="Nadeem"):
        loom.doff("100", split_method="manual",
                  shares=[{"employee_id": loom.weaver, "pct": "50"}, {"employee_id": helper, "pct": "50"}])  # fmt: skip


def test_py05_shares_must_total_100_cc13(loom):
    with pytest.raises(ValidationError, match="not 100%"):
        loom.doff("100", split_method="manual",
                  shares=[{"employee_id": loom.weaver, "pct": "60"}, {"employee_id": loom.second, "pct": "30"}])  # fmt: skip  # noqa: E501


def test_py06_a_fitter_is_paid_per_beam_once_and_cancel_takes_it_back_cc63(w):
    fitter = master(w.conn, "employee", {"name": "Fida", "job": "Fitter", "pay_type": "Contract",
                                         "contract_basis": "beam"})  # fmt: skip
    rate(w.conn, "500", job="Fitter", basis="beam")
    w.bora()
    w.sizing_output(w.sizing_input())
    load = w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom, "beam_id": w.beam("BM-0101"),
                                   "fitter_id": fitter})  # fmt: skip
    assert w.owed(fitter) == D(500)
    w.svc.cancel(load, "wrong beam")
    assert w.owed(fitter) == 0


def test_py07_cancelling_a_paid_than_keeps_the_payment_cc20(loom):
    than = loom.doff("1000")
    assert loom.owed(loom.weaver) == D(120)
    loom.pay(loom.weaver, amount="120")
    money = loom.cash()
    loom.svc.cancel(than, "measured twice")
    assert loom.cash() == money and loom.owed(loom.weaver) == D(-120)
    loom.doff("1500")
    assert loom.owed(loom.weaver) == D(60)  # the next pay is reduced


def test_py07_a_manager_cannot_adjust(w):
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).save(
            "earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "1", "adjust_reason": "x"}
        )


def test_py08_the_list_shows_worker_than_and_source(loom):
    loom.doff("100")
    [row] = earning_lines(loom.conn, OWNER)
    assert (row["worker"], row["source_text"], row["amount"]) == ("Akram", "Doffing", D(12))
    assert row["source_no"] and row["quality"]


# -- PY-09: attendance ---------------------------------------------------------------------------------------------
def test_py09_marked_days_and_overtime_flow_to_the_sheet(w):
    FeatureService(w.conn, OWNER).set("attendance_register", True)
    for day, status, hours in ((1, "Present", "2"), (2, "Half day", "0"), (3, "Absent", "0")):
        w.save("attendance", {"date": date(2026, 12, day), "lines": [
            {"employee_id": w.salaried, "attendance_status": status, "ot_hours": hours}]})  # fmt: skip
    line = w.data(w.sheet({"employee_id": w.salaried}))["lines"][0]
    assert (D(line["days_present"]), D(line["ot_hours"])) == (D("1.5"), D(2))
    assert w.conn.execute("SELECT count(*) FROM outbox WHERE payload LIKE '%attendance%'").fetchone()[0]


# -- PY-11, PY-13: advances -----------------------------------------------------------------------------------------
def test_py11_an_advance_is_cash_out_and_a_worker_line(w):
    before = w.cash()
    adv = w.advance(w.weaver, "2000")
    assert w.cash() == before - 2000 and w.owed(w.weaver) == -2000
    assert w.data(adv)["recovery_plan"] == "full"


def test_py11_a_large_advance_by_a_manager_waits_for_approval(w, monkeypatch):
    from dataclasses import replace

    from stockflow.domain.permissions import Permissions

    base = MANAGER.permissions
    grants = base.grants | {("payroll.advances", "view"), ("payroll.advances", "add")}
    boss = replace(MANAGER, permissions=Permissions(grants, base.flags | {"view_salaries"}))
    doc = DocumentService(w.conn, boss).save(
        "advance", {"date": DAY, "employee_id": w.weaver, "amount": "25000", "paid_from": w.account},
        accept_warnings=True,
    )  # fmt: skip
    assert w.conn.execute("SELECT status FROM document WHERE id=?", (doc,)).fetchone()[0] == "pending"
    assert w.owed(w.weaver) == 0


def test_py11_write_off_is_an_owner_expense(w):
    adv = w.advance(w.weaver, "700")
    out = w.data(w.save("advance_write_off", {"date": DAY, "advance_id": adv, "write_off_reason": "Flood"}))
    assert (out["expense_head"], D(out["amount"])) == ("Bad debts – workers", D(700))
    assert w.owed(w.weaver) == 0
    assert advance_rows(w.conn, OWNER)[0]["status_text"] == "Written off"


def test_py11_a_failed_save_leaves_nothing(w, monkeypatch):
    from stockflow.services.ops import service

    def boom(*a, **k):
        raise RuntimeError("power cut")

    counts = lambda: [w.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0]  # noqa: E731, S608
                      for t in ("document", "cash_line", "worker_line", "outbox", "audit_log")]  # fmt: skip
    before = counts()
    monkeypatch.setattr(service, "audit", boom)
    with pytest.raises(RuntimeError):
        w.advance(w.weaver, "100")
    assert counts() == before


def test_py13_cancel_nets_to_zero_with_a_reason(w):
    money = w.cash()
    adv = w.advance(w.weaver, "2000")
    with pytest.raises(ValidationError, match="reason"):
        w.svc.cancel(adv, " ")
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).cancel(adv, "no")
    w.svc.cancel(adv, "not given")
    assert w.cash() == money and w.owed(w.weaver) == 0


# -- PY-15, PY-17: salary sheet -------------------------------------------------------------------------------------
def test_py15_the_prd_example(w):
    worker = w.salary_worker("Example", "35000")
    line = w.data(w.sheet({"employee_id": worker, "days_present": "30", "ot_hours": "16"}))["lines"][0]
    assert D(line["earned_salary"]) == 35000 and round(D(line["gross"])) == 37333


def test_py15_a_change_mid_month_is_pro_rata(w):
    employees(w.conn).update(w.salaried, {"rate": "36000", "effective_date": date(2026, 12, 16)})
    line = w.data(w.sheet({"employee_id": w.salaried}))["lines"][0]
    assert round(D(line["monthly_salary"]), 2) == round((15 * D(30000) + 16 * D(36000)) / 31, 2)


def test_py15_the_deduction_never_passes_gross(w):
    w.advance(w.salaried, "45000")
    line = w.data(w.sheet({"employee_id": w.salaried}))["lines"][0]
    assert line["advance_deduction"] == line["gross"] and D(line["net"]) == 0
    with pytest.raises(ValidationError, match="advance_deduction"):
        w.svc.save("salary_sheet", {"date": date(2026, 11, 30), "lines": [
            {"employee_id": w.salaried, "advance_deduction": "999999"}]})  # fmt: skip


def test_py15_no_salary_reaches_a_role_without_the_flag(w):
    sheet = w.sheet({"employee_id": w.salaried})
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).get(sheet)


def test_py17_unpost_reverses_and_a_payment_blocks_it(w):
    sheet = w.sheet({"employee_id": w.salaried})
    paid = w.pay(w.salaried, amount="1000", sheet_id=sheet)
    number = w.conn.execute("SELECT doc_no FROM document WHERE id=?", (paid,)).fetchone()[0]
    with pytest.raises(ValidationError, match=number):
        w.svc.cancel(sheet, "wrong")
    w.svc.cancel(paid, "wrong")
    w.svc.cancel(sheet, "wrong")
    assert w.owed(w.salaried) == 0


# -- PY-19: contract pay sheet --------------------------------------------------------------------------------------
def test_py19_each_month_keeps_its_own_earnings_cc59(loom):
    loom.doff("100", date=date(2026, 12, 30))
    loom.doff("200", date=date(2027, 1, 2))
    months = loom.conn.execute(
        "SELECT substr(entry_date, 1, 7), dsum(amount) FROM worker_line_live WHERE employee_id=? GROUP BY 1",
        (loom.weaver,),
    ).fetchall()
    assert [(m, D(a)) for m, a in months] == [("2026-12", D(12)), ("2027-01", D(24))]
    out = loom.data(loom.save("contract_sheet", {"date": date(2027, 1, 3), "period_from": date(2026, 12, 28),
                                                 "period_to": date(2027, 1, 3)}))  # fmt: skip
    assert D(out["total_earnings"]) == 36


@pytest.mark.parametrize("on", [True, False])
def test_py19_minimum_wage_warns_only_when_on(loom, on):
    FeatureService(loom.conn, OWNER).set("minimum_wage_check", on)
    loom.doff("100")
    _, warnings = loom.svc.preview(
        "contract_sheet", {"date": date(2026, 12, 31), "period_from": date(2026, 12, 1),
                           "period_to": date(2026, 12, 31)})  # fmt: skip
    assert any("minimum wage" in x for x in warnings) is on


# -- PY-22, PY-24: pay worker ---------------------------------------------------------------------------------------
def test_py22_advance_two_thousand_earned_ten_paid_eight_cc51(w):
    w.advance(w.weaver, "2000")
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "10000", "adjust_reason": "x"})
    out = w.data(w.pay(w.weaver, amount="8000"))
    assert (D(out["advance_recovered"]), w.owed(w.weaver)) == (D(2000), 0)


def test_py22_nothing_is_payable_when_the_advance_is_larger_cc61(w):
    w.advance(w.weaver, "2000")
    with pytest.raises(ValidationError, match="nothing is payable"):
        w.pay(w.weaver)


def test_py22_overpay_becomes_an_advance_cc53(w):
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "100", "adjust_reason": "x"})
    money = w.cash()
    out = w.data(w.pay(w.weaver, amount="150"))
    assert D(out["new_advance"]) == 50 and w.cash() == money - 150 and w.owed(w.weaver) == -50
    assert [r["outstanding"] for r in advance_rows(w.conn, OWNER)] == [D(50)]


def test_py24_cancel_puts_the_money_back_cc62(w):
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "100", "adjust_reason": "x"})
    money = w.cash()
    paid = w.pay(w.weaver)
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).cancel(paid, "no")
    with pytest.raises(ValidationError, match="never edited"):
        w.svc.save("pay_worker", {"date": DAY}, doc_id=paid, reason="x")
    w.svc.cancel(paid, "not handed over")
    assert w.cash() == money and w.owed(w.weaver) == 100


# -- PY-25: final settlement ----------------------------------------------------------------------------------------
def test_py25_wages_owed_are_paid_then_the_worker_leaves_cc58(w):
    w.save("final_settlement", {"date": DAY, "employee_id": w.salaried, "paid_from": w.account})
    assert w.owed(w.salaried) == 0
    employees(w.conn).set_active(w.salaried, False)


def test_py25_an_advance_is_written_off_with_a_reason_cc57(w):
    w.advance(w.weaver, "1000")
    with pytest.raises(ValidationError, match="balance is not zero"):
        employees(w.conn).set_active(w.weaver, False)
    with pytest.raises(ValidationError, match="write_off_reason"):
        w.save("final_settlement", {"date": DAY, "employee_id": w.weaver, "write_off": True})
    w.save("final_settlement", {"date": DAY, "employee_id": w.weaver, "write_off": True, "write_off_reason": "gone"})
    assert w.owed(w.weaver) == 0
    employees(w.conn).set_active(w.weaver, False)


# -- PY-26, PY-27 ---------------------------------------------------------------------------------------------------
def test_py26_the_running_balance_is_f41(w):
    w.advance(w.weaver, "2000")
    w.save("earning_adjustment", {"date": DAY, "employee_id": w.weaver, "amount": "500", "adjust_reason": "x"})
    rows = ledger(w.conn, OWNER, w.weaver)
    assert [r["balance"] for r in rows] == [D(-2000), D(-1500)] and rows[-1]["balance"] == w.owed(w.weaver)


def test_py27_a_manager_reads_no_pay_anywhere(loom):
    loom.doff("100")
    loom.advance(loom.weaver, "10")
    for read in (earning_lines, advance_rows):
        with pytest.raises(PermissionDenied):
            read(loom.conn, MANAGER)
    with pytest.raises(PermissionDenied):
        ledger(loom.conn, MANAGER, loom.weaver)
    with pytest.raises(PermissionDenied):
        MasterService(loom.conn, MANAGER, RATE_CARD).list_page()


# -- PY-29: the earning event ---------------------------------------------------------------------------------------
@pytest.mark.parametrize("first", ["doffing", "production"])
def test_py29_cloth_is_paid_once_when_the_event_is_switched(loom, first):
    settings = SettingsService(loom.conn, OWNER)
    settings.set("earning_event", first)
    loom.production(meters="30", bana_lbs="6")
    settings.set("earning_event", "production" if first == "doffing" else "doffing")
    loom.doff("30")
    assert loom.owed(loom.weaver) == D("3.6")


def test_py29_the_old_per_pick_wage_is_off(w):
    with pytest.raises(ValidationError):
        employees(w.conn).create({"name": "P", "job": "Weaver", "pay_type": "Per pick"})
