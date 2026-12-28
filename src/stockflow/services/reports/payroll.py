"""Payroll reports (PRD Part 13 §9.6). Every one needs View Salaries (BR-91). Totals equal the Worker Ledger."""

from __future__ import annotations

import json
from datetime import date
from typing import Any

from stockflow.services import books
from stockflow.services.detail_service import Ref
from stockflow.services.ops import contract_sheet, worker_advances
from stockflow.services.ops.base import ZERO
from stockflow.services.posting import EARNING_SOURCES
from stockflow.services.reports.base import (
    AS_OF,
    PAY,
    Column,
    Report,
    Request,
    dec,
    dmy,
    doc_ref,
    documents,
    names,
)


def _balances(r: Request) -> list[dict[str, Any]]:
    """Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions, positive = we owe the worker (PRD F-41)."""
    rows = []
    for w in r.conn.execute(
        "SELECT e.id, e.name, e.job, e.pay_type, dsum(l.amount) AS balance FROM employee AS e "
        "JOIN worker_line_live AS l ON l.employee_id = e.id WHERE l.entry_date <= ? GROUP BY e.id ORDER BY e.name",
        (r.end.isoformat(),),
    ):
        balance = dec(w["balance"])
        if not balance:
            continue
        rows.append(
            {
                "worker": w["name"],
                "job": w["job"],
                "pay_type": w["pay_type"],
                "owed_to": balance if balance > 0 else None,
                "owed_by": -balance if balance < 0 else None,
                "balance": balance,
                "ref": Ref("employee", w["id"]),
            }
        )
    return rows


def _earnings(r: Request) -> list[dict[str, Any]]:
    """Contract earnings and their adjustments by worker, quality and grade (FIN-60)."""
    kinds = (*EARNING_SOURCES, "earning_adjustment")
    marks = ",".join("?" * len(kinds))
    found = r.conn.execute(
        "SELECT w.employee_id, e.name AS worker, q.quality_name AS quality, d.data ->> 'grade' AS grade, "  # noqa: S608
        "dsum(w.quantity) AS quantity, dsum(w.amount) AS amount FROM worker_line_live AS w "
        "LEFT JOIN employee AS e ON e.id = w.employee_id LEFT JOIN document AS d ON d.id = w.source_id "
        "LEFT JOIN beam AS b ON w.source_type = 'beam_loading' AND b.id = d.data ->> 'beam_id' "
        "LEFT JOIN quality AS q ON q.id = coalesce(d.data ->> 'quality_id', b.quality_id) "
        f"WHERE w.source_type IN ({marks}) AND w.entry_date BETWEEN ? AND ? "
        "GROUP BY w.employee_id, q.id, grade ORDER BY e.name, q.quality_name, grade",
        (*kinds, *r.between()),
    )
    return [
        {
            "worker": x["worker"],
            "quality": x["quality"] or "",
            "grade": x["grade"] or "",
            "quantity": dec(x["quantity"]),
            "amount": dec(x["amount"]),
            "ref": Ref("employee", x["employee_id"]),
        }
        for x in found
    ]


def _salary_register(r: Request) -> list[dict[str, Any]]:
    """Every salary sheet row whose month falls in the date range."""
    workers = names(r.conn, "employee", "name")
    rows = []
    for x in r.conn.execute(
        "SELECT s.* FROM salary_sheet_row AS s JOIN document_live AS d ON d.id = s.sheet_id "
        "WHERE s.month BETWEEN ? AND ? ORDER BY s.month, s.doc_no",
        (f"{r.start:%Y-%m}", f"{r.end:%Y-%m}"),
    ):
        row = dict(x)
        rows.append(
            {
                "month": f"{row['month'][5:]}-{row['month'][:4]}",
                "doc_no": row["doc_no"],
                "worker": workers.get(row["employee_id"], ""),
                "days": dec(row["days_present"]),
                "gross": dec(row["gross"]),
                "advance": dec(row["advance_deduction"]),
                "other": dec(row["other_deduction"]),
                "net": dec(row["net"]),
                "ref": doc_ref(row["sheet_id"]),
            }
        )
    return rows


def _advances(r: Request) -> list[dict[str, Any]]:
    """Advances and loans still owed, with their age."""
    workers = names(r.conn, "employee", "name")
    rows = []
    for d in documents(r, ("advance",), dated=False):
        if d["doc_date"] > r.end.isoformat():
            continue
        data = json.loads(d["data"])
        if data.get("amount") is None:
            continue
        owed = worker_advances.outstanding(r.conn, d["id"], data["amount"])
        if owed <= 0:
            continue
        days = (r.end - date.fromisoformat(d["doc_date"])).days
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "doc_no": d["doc_no"],
                "worker": workers.get(data.get("employee_id"), ""),
                "type": data.get("advance_type", ""),
                "amount": dec(data["amount"]),
                "outstanding": owed,
                "days": days,
                "ageing": "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+",
                "ref": doc_ref(d["id"]),
            }
        )
    return rows


def _pay_register(r: Request) -> list[dict[str, Any]]:
    """Money paid to workers in the range, with a blank column to sign. Balance is the worker's balance now."""
    workers = {w["id"]: w for w in r.conn.execute("SELECT id, employee_code, name FROM employee")}
    rows = []
    for x in r.conn.execute(
        "SELECT source_id, source_no, entry_date, employee_id, dsum(amount) AS amount FROM worker_line_live "
        "WHERE kind='paid' "
        "AND source_type IN ('pay_worker', 'final_settlement') AND entry_date BETWEEN ? AND ? "
        "GROUP BY source_id, employee_id ORDER BY entry_date, source_no",
        r.between(),
    ):
        paid = -dec(x["amount"])
        if not paid:
            continue
        worker = workers.get(x["employee_id"])
        rows.append(
            {
                "date": dmy(x["entry_date"]),
                "doc_no": x["source_no"],
                "code": worker["employee_code"] if worker else "",
                "worker": worker["name"] if worker else "",
                "paid": paid,
                "balance": books.worker_balance(r.conn, x["employee_id"]),
                "signature": "",
                "ref": doc_ref(x["source_id"]),
            }
        )
    return rows


def _minimum_wage(r: Request) -> list[dict[str, Any]]:
    """Contract workers who earned less than the minimum in a whole month of the range (FIN-70)."""
    rows: list[dict[str, Any]] = []
    for w in r.conn.execute("SELECT id, name, job FROM employee ORDER BY name").fetchall():
        for month, earned in contract_sheet.below_minimum(r.conn, w["id"], r.start, r.end):
            rows.append(
                {"month": str(month), "worker": w["name"], "job": w["job"], "earned": earned or ZERO,
                 "ref": Ref("employee", w["id"])}
            )  # fmt: skip
    return rows


REPORTS = (
    Report(
        "worker_balances", "payroll", "Worker Balances",
        (
            Column("worker", "Worker"), Column("job", "Job"), Column("pay_type", "Pay type"),
            Column("owed_to", "Payable", total=True), Column("owed_by", "Receivable", total=True),
            Column("balance", "Balance", total=True, field="worker_ledger.balance"),
        ),
        _balances, dated=AS_OF, flags=(PAY,), filters=("job", "pay_type"),
    ),
    Report(
        "contract_earnings_report", "payroll", "Contract Earnings by Worker, Quality, Grade",
        (
            Column("worker", "Worker"), Column("quality", "Quality"), Column("grade", "Grade"),
            Column("quantity", "Quantity", total=True, field="worker_earning.quantity"),
            Column("amount", "Amount", total=True, field="worker_earning.amount"),
        ),
        _earnings, flags=(PAY,), features=("contract_pay",), filters=("worker", "quality", "grade"),
    ),
    Report(
        "salary_register", "payroll", "Salary Register",
        (
            Column("month", "Month"), Column("doc_no", "Sheet"), Column("worker", "Worker"),
            Column("days", "Days present", number=True, field="salary_sheet.days_present"),
            Column("gross", "Gross", total=True, field="salary_sheet.gross"),
            Column("advance", "Advance", total=True, field="salary_sheet.advance_deduction"),
            Column("other", "Other deduction", total=True, field="salary_sheet.other_deduction"),
            Column("net", "Net", total=True, field="salary_sheet.net"),
        ),
        _salary_register, flags=(PAY,), filters=("month", "worker"),
    ),
    Report(
        "advances_outstanding", "payroll", "Advances Outstanding and Ageing",
        (
            Column("date", "Date"), Column("doc_no", "Entry"), Column("worker", "Worker"), Column("type", "Type"),
            Column("amount", "Given", total=True, field="advance.amount"),
            Column("outstanding", "Outstanding", total=True, field="advance.outstanding"),
            Column("days", "Days", number=True), Column("ageing", "Ageing"),
        ),
        _advances, dated=AS_OF, flags=(PAY,), filters=("worker", "type", "ageing"),
    ),
    Report(
        "pay_register", "payroll", "Pay Register",
        (
            Column("date", "Date"), Column("doc_no", "Payment"), Column("code", "Code"), Column("worker", "Worker"),
            Column("paid", "Paid", total=True, field="pay_worker.amount"),
            Column("balance", "Balance now", total=True, field="worker_ledger.balance"),
            Column("signature", "Signature"),
        ),
        _pay_register, flags=(PAY,), filters=("worker",),
        options=(("en", "English headings"), ("ur", "اردو سرخیاں")),
    ),
    Report(
        "minimum_wage", "payroll", "Minimum Wage Check",
        (
            Column("month", "Month"), Column("worker", "Worker"), Column("job", "Job"),
            Column("earned", "Earned", total=True),
        ),
        _minimum_wage, flags=(PAY,), features=("contract_pay", "minimum_wage_check"), filters=("month", "worker"),
    ),
)  # fmt: skip

# Pay Register headings in Urdu (the option above); they need a translator, like the help texts.
URDU_TITLES = {
    "date": "تاریخ",
    "doc_no": "ادائیگی نمبر",
    "code": "کوڈ",
    "worker": "کاریگر",
    "paid": "ادا شدہ رقم",
    "balance": "بقایا",
    "signature": "دستخط",
}
