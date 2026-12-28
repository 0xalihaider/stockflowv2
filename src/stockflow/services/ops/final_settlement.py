"""Final Settlement when a worker leaves (PRD v3 Part 11 §7.8; FIN-69, CC-57, CC-58). Keep in step with
private.doc_final_settlement.

One save, dated the leaving day: the salary of that month up to it (unless a sheet already holds it), then everything
the worker has is netted. What we owe is paid; what the worker owes may be received in cash and the rest written off
by the Owner (the expense "Bad debts – workers", data["written_off_amount"]). Advances are closed by
data["recoveries"] (netted or received) and data["written_off"], unpaid sheets by data["sheet_payments"]. The
employee record is not changed here: it can be made inactive once the balance is 0.
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.ops.base import ZERO, Built, Context, DocType, need, number, one, q6, s, text
from stockflow.services.ops.pay_worker import balance, sheet_dues
from stockflow.services.ops.salary_sheet import salary_pay, salary_terms
from stockflow.services.ops.worker_advances import BAD_DEBTS, BAD_DEBTS_ID, open_advances
from stockflow.services.posting import Posting

_SALARY = ("monthly_salary", "working_days", "days_present", "earned_salary", "ot_hours", "ot_amount", "bonus")


def _sheet_of(conn: sqlite3.Connection, employee_id: str, month: date, skip: str) -> str | None:
    row = one(
        conn,
        "SELECT doc_no FROM salary_sheet_row WHERE month=? AND employee_id=? AND sheet_id <> ?",
        f"{month:%Y-%m}",
        employee_id,
        skip,
    )
    return row["doc_no"] if row else None


class FinalSettlement(DocType):
    name, title, menu, series = "final_settlement", "Final Settlement", "payroll.pay_worker", "final_settlement"
    editable = False

    def _salary(self, ctx: Context, worker: dict[str, Any], data: dict[str, Any]) -> tuple[dict[str, Any], Decimal]:
        conn, name = ctx.conn, worker["name"]
        before = ctx.on.replace(day=1) - timedelta(days=1)
        if salary_terms(conn, worker["id"], before)[1] and not _sheet_of(conn, worker["id"], before, ctx.doc_id):
            ctx.warnings.append(f"{name} is on no salary sheet of {before:%b %Y}: post it too")
        salary, salaried, month_days = salary_terms(conn, worker["id"], ctx.on, ctx.on)
        sheet = _sheet_of(conn, worker["id"], ctx.on, ctx.doc_id)
        if not salaried or sheet:
            if sheet:
                ctx.warnings.append(f"the salary of {ctx.on:%b %Y} is already on {sheet}: none is added")
            return dict.fromkeys(_SALARY), ZERO
        if salary is None:
            raise ValidationError("employee_id", f"{name} has no salary on record")
        parts = salary_pay(ctx, worker, data, salary, salaried, month_days)
        row = {
            "monthly_salary": s(salary),
            "working_days": s(parts["working"]),
            "days_present": s(parts["days"]),
            "earned_salary": s(parts["earned"]),
            "ot_hours": s(parts["hours"]),
            "ot_amount": s(parts["overtime"]),
            "bonus": s(parts["bonus"]),
        }
        return row, parts["earned"] + parts["overtime"] + parts["bonus"]

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        if not ctx.session.permissions.has_flag("view_salaries"):
            raise PermissionDenied("Your role does not see salaries")
        worker = need(conn, "employee", data.get("employee_id"), "employee_id")
        name = worker["name"]
        salary, gross = self._salary(ctx, worker, data)

        other = number(data, "other_deduction", default=0)
        reason = text(data, "deduction_reason")
        if other and not reason:
            raise ValidationError("deduction_reason", "say why it is deducted")
        before = balance(conn, worker["id"])
        advances = open_advances(conn, worker["id"])
        outstanding = sum((a["outstanding"] for a in advances), ZERO)
        if other > max(ZERO, before + outstanding + gross):
            raise ValidationError("other_deduction", "not above what is unpaid")
        net = before + gross - other  # positive = we pay the worker
        pay, owed = max(ZERO, net), max(ZERO, -net)
        received = number(data, "received", default=0)
        if received > owed:
            raise ValidationError("received", f"receivable from {name} is only {display(owed)}")
        written = owed - received if data.get("write_off") else ZERO
        write_off_reason = text(data, "write_off_reason", required=bool(written))
        head = None
        if written:
            if ctx.session.role != "owner":  # FIN-44
                raise PermissionDenied("Only the Owner writes off a worker's receivable")
            head = one(
                conn,
                "SELECT id, name FROM expense_head WHERE id=? OR name=? ORDER BY id<>? LIMIT 1",
                BAD_DEBTS_ID,
                BAD_DEBTS,
                BAD_DEBTS_ID,
            )
            if head is None:
                raise ValidationError("expense_head", f"the expense head {BAD_DEBTS} is missing")
        left_owing = written + received - owed  # 0 or below
        if not (gross or other or before or outstanding):
            raise ValidationError("employee_id", f"there is nothing to settle for {name}")

        account = None
        if pay or received:
            account = need(conn, "account", data.get("paid_from"), "paid_from")
            if books.account_balance(conn, account["id"]) + received < pay:
                ctx.warnings.append(f"{account['name']} would go below zero")
        if left_owing:
            ctx.warnings.append(
                f"{display(-left_owing)} is still receivable from {name}: they cannot be made inactive yet"
            )

        uses: list[str] = []
        sheet_payments = []
        for doc_type, sheet_id, due in sheet_dues(conn, worker["id"]):
            sheet_payments.append({"sheet_id": sheet_id, "employee_id": worker["id"], "amount": s(due)})
            uses.append(f"{doc_type}:{sheet_id}")

        # advances, oldest first (PD-72): netted against what was earned, then received in cash, then written off
        netted = max(ZERO, outstanding - owed)
        taken = netted + min(outstanding - netted, received)
        gone = min(outstanding - taken, written)
        recoveries: list[dict[str, str | None]] = []
        written_off: list[dict[str, str | None]] = []
        for a in advances:
            used = min(a["outstanding"], taken)
            taken -= used
            if used > 0:
                recoveries.append({"advance_id": a["id"], "amount": s(used)})
            forgiven = min(a["outstanding"] - used, gone)
            gone -= forgiven
            if forgiven > 0:
                written_off.append({"advance_id": a["id"], "amount": s(forgiven)})
            if used or forgiven:
                uses.append(f"advance:{a['id']}")

        out = {
            "date": ctx.on.isoformat(),
            "month": f"{ctx.on:%Y-%m}",
            "employee_id": worker["id"],
            "paid_from": account["id"] if account else None,
            "notes": text(data, "notes"),
            **salary,
            "gross": s(q6(gross)),
            "other_deduction": s(other),
            "deduction_reason": reason,
            "balance_before": s(before),
            "advance_outstanding": s(outstanding),
            "amount": s(pay),
            "received": s(received),
            "write_off": bool(written),
            "write_off_reason": write_off_reason if written else "",
            "written_off_amount": s(written),
            "expense_head_id": head["id"] if head else None,
            "expense_head": head["name"] if head else None,
            "balance_after": s(left_owing),
            "recoveries": recoveries,
            "written_off": written_off,
            "sheet_payments": sheet_payments,
        }

        money = account["id"] if account else ""  # set whenever money moves

        def post(p: Posting) -> None:
            if gross:
                p.worker("final_settlement", worker["id"], "earned", q6(gross))
            if other:
                p.worker("final_settlement", worker["id"], "deduction", other)
            if received:
                p.cash("wages", money, money_in=received)
                p.worker("final_settlement", worker["id"], "adjustment", received)
            if pay:
                p.cash("wages", money, money_out=pay)
                p.worker("final_settlement", worker["id"], "paid", pay)
            if written:
                p.worker("final_settlement", worker["id"], "write_off", written)

        return Built(out, post, uses=list(dict.fromkeys(uses)), creates=[f"final_settlement:{ctx.doc_id}"])

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        left = row["data"].get("balance_after")
        if left is None:  # the amounts may be hidden
            return "Saved"
        return "Settled" if not Decimal(left) else "Balance pending"
