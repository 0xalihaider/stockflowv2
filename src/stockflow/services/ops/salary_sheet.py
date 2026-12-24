"""The monthly Salary Sheet (PRD v3 Part 11 §7.6; FIN-40, FIN-41, F-30, F-31, PD-72). Saving is "Post Sheet";
cancelling is "unpost". Keep in step with private.doc_salary_sheet.

Posting writes each worker's Gross as Earned (and Other Deduction as a deduction) to the Worker Ledger. An advance
deduction is data["recoveries"] with no second ledger line. No money moves: Pay Worker (ops/pay_worker.py) does
that, storing data["sheet_payments"] = [{"sheet_id", "employee_id", "amount"}] with "salary_sheet:<id>" in its
`uses`, which
also blocks unposting a paid sheet and names the payment (BR-06).

The Cost Sheet takes the Gross of the sheets of its month (view salary_sheet).
"""

from __future__ import annotations

import json
import sqlite3
from calendar import monthrange
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.formulas import earned_salary, net_salary, overtime_amount
from stockflow.domain.money import display
from stockflow.domain.pay import SALARY_TYPES, pay_on
from stockflow.services.month_lock import check_month_open
from stockflow.services.ops.attendance import month_totals
from stockflow.services.ops.base import ZERO, Built, Context, DocType, need, number, one, q6, s, text
from stockflow.services.ops.worker_advances import open_advances
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read


def salary_terms(
    conn: sqlite3.Connection, employee_id: str, month: date, until: date | None = None
) -> tuple[Decimal | None, int, int]:
    """(monthly salary, salaried days, days in the month) of `month`'s month. The salary is the average over the
    days the worker is on salary, so a change mid-month is pro-rata (F-30). None = a salaried day has no salary.
    `until` = the last day counted, for a Final Settlement."""
    row = one(
        conn,
        "SELECT e.pay_type, e.joining_date, e.leaving_date, p.rate, p.pay_history FROM employee AS e "
        "LEFT JOIN employee_pay AS p ON p.id = e.id WHERE e.id=?",
        employee_id,
    )
    days = monthrange(month.year, month.month)[1]
    if row is None:
        return None, 0, days
    history = json.loads(row["pay_history"] or "[]")
    total, salaried, missing = ZERO, 0, False
    for number_ in range(days):
        day = month.replace(day=1) + timedelta(days=number_)
        iso = day.isoformat()
        if (row["joining_date"] and iso < row["joining_date"]) or (row["leaving_date"] and iso > row["leaving_date"]):
            continue
        if until and day > until:
            continue
        entry = pay_on(history, day)
        if entry is None and history and not row["joining_date"]:
            entry = history[0]  # entered without a joining date: the first pay type also holds before it
        if (entry["pay_type"] if entry else row["pay_type"]) not in SALARY_TYPES:
            continue
        salaried += 1
        rate = (entry["rate"] if entry else None) or row["rate"]
        if rate in (None, ""):
            missing = True
        else:
            total += Decimal(str(rate))
    return (None if missing or not salaried else q6(total / salaried)), salaried, days


def eligible(conn: sqlite3.Connection, month: date, *, skip: str = "") -> list[str]:
    """Active salary workers of the month who are on no other sheet of it."""
    taken = {
        r[0]
        for r in conn.execute(
            "SELECT employee_id FROM salary_sheet_row WHERE month=? AND sheet_id <> ?", (f"{month:%Y-%m}", skip)
        )
    }
    rows = conn.execute("SELECT id FROM employee WHERE active=1 ORDER BY name, employee_code").fetchall()
    return [r[0] for r in rows if r[0] not in taken and salary_terms(conn, r[0], month)[1]]


def paid(conn: sqlite3.Connection, sheet_id: str, employee_id: str | None = None) -> Decimal:
    value = conn.execute(
        "SELECT dsum(p.value ->> 'amount') FROM document_live AS d, json_each(d.data, '$.sheet_payments') AS p "
        "WHERE p.value ->> 'sheet_id' = ? AND p.value ->> 'employee_id' = coalesce(?, p.value ->> 'employee_id')",
        (sheet_id, employee_id),
    ).fetchone()[0]
    return Decimal(value or 0)


def salary_pay(
    ctx: Context,
    worker: dict[str, Any],
    line: dict[str, Any],
    salary: Decimal,
    salaried: int,
    month_days: int,
) -> dict[str, Decimal]:
    """One salaried worker's month: days, overtime, bonus and what they come to (F-30, F-31)."""
    conn, name = ctx.conn, worker["name"]
    own = one(conn, "SELECT working_days, ot_factor FROM employee_pay WHERE id=?", worker["id"]) or {}
    working = Decimal(str(own.get("working_days") or read(conn, "working_days_per_month")))
    factor = Decimal(str(own.get("ot_factor") or read(conn, "overtime_rate_factor")))
    marked = month_totals(conn, worker["id"], ctx.on)
    days = number(line, "days_present", default=marked[0] if marked else q6(working * salaried / month_days))
    if days > month_days:
        raise ValidationError("days_present", f"{name}: the month has {month_days} days")
    if days > working:
        ctx.warnings.append(f"{name}: more days present than working days")
    hours = number(line, "ot_hours", default=marked[1] if marked else 0)
    return {
        "working": working,
        "factor": factor,
        "days": days,
        "hours": hours,
        "bonus": number(line, "bonus", default=0),
        "earned": q6(earned_salary(salary, days, working)),
        "overtime": q6(overtime_amount(hours, salary, working, factor)),
    }


class SalarySheet(DocType):
    name, title, menu, series = "salary_sheet", "Salary Sheet", "payroll.salary_sheet", "salary_sheet"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        if not ctx.session.permissions.has_flag("view_salaries"):
            raise PermissionDenied("Your role does not see salaries")
        month = f"{ctx.on:%Y-%m}"
        if ctx.old and ctx.old["data"].get("month") not in (None, month):
            raise ValidationError("date", "the month cannot change: unpost this sheet and make another")
        check_month_open(conn, ctx.on.replace(day=1))
        given = data.get("lines")
        if given is None:  # Create Salary Sheet
            given = [{"employee_id": i} for i in eligible(conn, ctx.on, skip=ctx.doc_id)]
        lines: list[dict[str, Any]] = []
        recoveries: list[dict[str, str | None]] = []
        for line in given:
            row, taken = self._line(ctx, line)
            if any(x["employee_id"] == row["employee_id"] for x in lines):
                raise ValidationError("employee_id", "a worker is listed twice")
            lines.append(row)
            recoveries += taken
        total_gross = sum((Decimal(x["gross"]) for x in lines), ZERO)
        if total_gross <= 0:
            raise ValidationError("lines", "no salary to post")
        out = {
            "date": ctx.on.isoformat(),
            "month": month,
            "lines": lines,
            "recoveries": recoveries,
            "total_gross": s(total_gross),
            "total_net": s(sum((Decimal(x["net"]) for x in lines), ZERO)),
        }

        def post(p: Posting) -> None:
            for x in lines:
                if Decimal(x["gross"]):
                    p.worker("salary_sheet", x["employee_id"], "earned", x["gross"])
                if Decimal(x["other_deduction"]):
                    p.worker("salary_sheet", x["employee_id"], "deduction", x["other_deduction"])

        uses = list(dict.fromkeys(f"advance:{r['advance_id']}" for r in recoveries))
        return Built(out, post, uses=uses, creates=[f"salary_sheet:{ctx.doc_id}"])

    def _line(self, ctx: Context, line: dict[str, Any]) -> tuple[dict[str, Any], list[dict[str, str | None]]]:
        conn = ctx.conn
        worker = need(conn, "employee", line.get("employee_id"), "employee_id")
        name = worker["name"]
        salary, salaried, month_days = salary_terms(conn, worker["id"], ctx.on)
        if not salaried:
            raise ValidationError("employee_id", f"{name} is not on salary in this month")
        if salary is None:
            raise ValidationError("employee_id", f"{name} has no salary on record")
        other_sheet = one(
            conn,
            "SELECT doc_no FROM salary_sheet_row WHERE month=? AND employee_id=? AND sheet_id <> ?",
            f"{ctx.on:%Y-%m}",
            worker["id"],
            ctx.doc_id,
        )
        if other_sheet:
            raise ValidationError("employee_id", f"{name} is already on {other_sheet['doc_no']}")
        parts = salary_pay(ctx, worker, line, salary, salaried, month_days)
        days, hours, bonus, earned, overtime = (parts[k] for k in ("days", "hours", "bonus", "earned", "overtime"))
        working, factor = parts["working"], parts["factor"]
        other = number(line, "other_deduction", default=0)
        reason = text(line, "deduction_reason")
        if other and not reason:
            raise ValidationError("deduction_reason", f"{name}: say why it is deducted")
        gross = earned + overtime + bonus
        if other > gross:
            raise ValidationError("other_deduction", f"{name}: not above the gross {display(gross)}")

        advances = open_advances(conn, worker["id"])
        owed = sum((a["outstanding"] for a in advances), ZERO)
        planned = ZERO
        for a in advances:
            if a["recovery_plan"] == "full":
                planned += a["outstanding"]
            elif a["recovery_plan"] == "instalment":
                planned += min(Decimal(a["instalment"]), a["outstanding"])
        deduction = number(line, "advance_deduction", default=min(planned, gross - other))
        if deduction > min(owed, gross - other):
            raise ValidationError("advance_deduction", f"{name}: not above {display(min(owed, gross - other))}")
        taken: list[dict[str, str | None]] = []
        left = deduction
        for a in advances:  # oldest first (PD-72)
            amount = min(left, a["outstanding"])
            if amount <= 0:
                break
            taken.append({"advance_id": a["id"], "amount": s(amount)})
            left -= amount

        return {
            "employee_id": worker["id"],
            "monthly_salary": s(salary),
            "working_days": s(working),
            "days_present": s(days),
            "earned_salary": s(earned),
            "ot_hours": s(hours),
            "ot_factor": s(factor),
            "ot_amount": s(overtime),
            "bonus": s(bonus),
            "gross": s(gross),
            "advance_outstanding": s(owed),
            "advance_deduction": s(deduction),
            "other_deduction": s(other),
            "deduction_reason": reason,
            "net": s(net_salary(earned, overtime, bonus, deduction, other)),
        }, taken

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        net = row["data"].get("total_net")
        if net is None:  # the amounts may be hidden
            return "Saved"
        done = paid(conn, row["id"])
        if done >= Decimal(net):
            return "Paid"
        return "Partly paid" if done > 0 else "Unpaid"
