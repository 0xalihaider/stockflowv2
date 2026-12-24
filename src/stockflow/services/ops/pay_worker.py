"""Pay Worker (PRD v3 Part 11 §7.0, §7.8; FIN-67, F-41, F-42, F-43, PD-72, CC-51 to CC-53, CC-61, CC-62).
Keep in step with private.doc_pay_worker.

One save: money out of an account and a "paid" Worker Ledger line. The money first fills the unpaid posted pay
sheets of the worker (the one in `sheet_id`, then oldest first), stored as data["sheet_payments"] with
"<sheet type>:<id>" in `uses`. Without a sheet the payment is just as valid.

With B = ledger balance less the other deduction, O = advances outstanding and U = max(0, B + O) (what is earned
and unpaid before advances), a payment P:
  recovers min(O, max(0, U - P - sheet money still due)) of the advances, oldest first (PD-72), and
  is, above U, a new advance: an Advance entry made with this one (data["advance_id"]).
So after every payment the advances outstanding are what the worker owes. A pay entry is never edited: cancel it
(money back in) and enter it again.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services import approvals, books
from stockflow.services.ops.base import ZERO, Built, Context, DocType, need, number, q6, s, text
from stockflow.services.ops.salary_sheet import paid
from stockflow.services.ops.worker_advances import open_advances
from stockflow.services.posting import Posting, derived_id

# sheet type -> the line value that is to be paid
_SHEETS = {"salary_sheet": "net", "contract_sheet": "pay_now"}


def balance(conn: sqlite3.Connection, employee_id: str) -> Decimal:
    """F-41: positive = we owe the worker."""
    value = conn.execute("SELECT dsum(amount) FROM worker_line_live WHERE employee_id=?", (employee_id,)).fetchone()[0]
    return Decimal(value or 0)


def owed(conn: sqlite3.Connection, employee_id: str) -> Decimal:
    return sum((a["outstanding"] for a in open_advances(conn, employee_id)), ZERO)


def sheet_dues(conn: sqlite3.Connection, employee_id: str, first: str | None = None) -> list[tuple[str, str, Decimal]]:
    """(sheet type, sheet id, still to pay) of the worker's posted sheets: `first`, then oldest first."""
    out = []
    rows = conn.execute(
        "SELECT d.doc_type, d.id, l.value ->> 'net' AS net, l.value ->> 'pay_now' AS pay_now "
        "FROM document_live AS d, json_each(d.data, '$.lines') AS l "
        "WHERE d.doc_type IN ('salary_sheet', 'contract_sheet') AND l.value ->> 'employee_id' = ? "
        "ORDER BY d.id <> ?, d.doc_date, d.doc_no",
        (employee_id, first or ""),
    ).fetchall()
    for row in rows:
        due = Decimal(row[_SHEETS[row["doc_type"]]] or 0) - paid(conn, row["id"], employee_id)
        if due > 0:
            out.append((row["doc_type"], row["id"], due))
    return out


class PayWorker(DocType):
    name, title, menu, series = "pay_worker", "Pay Worker", "payroll.pay_worker", "pay_worker"
    editable = False

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        if not ctx.session.permissions.has_flag("view_salaries"):
            raise PermissionDenied("Your role does not see salaries")
        worker = need(conn, "employee", data.get("employee_id"), "employee_id")
        name = worker["name"]
        account = need(conn, "account", data.get("paid_from"), "paid_from")

        other = number(data, "other_deduction", default=0)
        reason = text(data, "deduction_reason")
        if other and not reason:
            raise ValidationError("deduction_reason", "say why it is deducted")
        left_owing = balance(conn, worker["id"]) - other
        advances = open_advances(conn, worker["id"])
        outstanding = sum((a["outstanding"] for a in advances), ZERO)
        unpaid = max(ZERO, left_owing + outstanding)
        if other > max(ZERO, balance(conn, worker["id"]) + outstanding):
            raise ValidationError("other_deduction", "not above what is unpaid")
        net = max(ZERO, left_owing)  # F-42

        if data.get("amount") in (None, "") and not net:
            raise ValidationError("amount", f"nothing is payable to {name}")
        amount = number(data, "amount", default=net, positive=True)
        excess = q6(max(ZERO, amount - unpaid))

        payments: list[dict[str, str | None]] = []
        uses: list[str] = []
        left, still_due = amount - excess, ZERO
        for doc_type, sheet_id, due in sheet_dues(conn, worker["id"], str(data.get("sheet_id") or "")):
            part = min(left, due)
            left -= part
            still_due += due - part
            if part > 0:
                payments.append({"sheet_id": sheet_id, "employee_id": worker["id"], "amount": s(part)})
                uses.append(f"{doc_type}:{sheet_id}")

        recovered = q6(min(outstanding, max(ZERO, unpaid - amount - still_due)))
        recoveries: list[dict[str, str | None]] = []
        left = recovered
        for a in advances:  # oldest first (PD-72)
            part = min(left, a["outstanding"])
            if part <= 0:
                break
            recoveries.append({"advance_id": a["id"], "amount": s(part)})
            uses.append(f"advance:{a['id']}")
            left -= part

        if excess:
            ctx.warnings.append(f"{display(excess)} is more than is unpaid: it is kept as a new advance")
        elif amount > net:
            ctx.warnings.append(f"{display(amount - net)} is above the net payable: it stays in the advances of {name}")
        if books.account_balance(conn, account["id"]) < amount:
            ctx.warnings.append(f"{account['name']} would go below zero")

        out = {
            "date": ctx.on.isoformat(),
            "employee_id": worker["id"],
            "paid_from": account["id"],
            "amount": s(amount),
            "other_deduction": s(other),
            "deduction_reason": reason,
            "notes": text(data, "notes"),
            "sheet_id": data.get("sheet_id") or None,
            "unpaid": s(unpaid),
            "advance_outstanding": s(outstanding),
            "net_payable": s(net),
            "advance_recovered": s(recovered),
            "new_advance": s(excess),
            "balance_after": s(left_owing - amount),
            "sheet_payments": payments,
            "recoveries": recoveries,
        }
        creates = [f"pay_worker:{ctx.doc_id}"]
        if excess:
            out["advance_id"] = derived_id(ctx.doc_id, "advance")
            creates.append(f"advance:{out['advance_id']}")

        def post(p: Posting) -> None:
            if other:
                p.worker("pay_worker", worker["id"], "deduction", other)
            if amount > excess:  # the rest is posted by the Advance made with this entry
                p.cash("wages", account["id"], money_out=amount - excess)
                p.worker("pay_worker", worker["id"], "paid", amount - excess)

        return Built(out, post, uses=list(dict.fromkeys(uses)), creates=creates)

    def approval(self, ctx: Context, data: dict[str, Any]) -> str:
        return approvals.large_advance(ctx.conn, ctx.session, data["new_advance"])

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        return "Paid"


def due_now(conn: sqlite3.Connection, sheet_id: str, employee_id: str) -> Decimal:
    """What "Pay" on a sheet pays this worker: the sheet's due, never more than is still unpaid."""
    due = next((d for _, i, d in sheet_dues(conn, employee_id, sheet_id) if i == sheet_id), ZERO)
    return min(due, max(ZERO, balance(conn, employee_id) + owed(conn, employee_id)))


def slip(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> dict[str, Any]:
    """The pay slip of a posted entry, as `DocumentService.get` gave it."""
    session.permissions.require("payroll.pay_worker", "view")
    if not session.permissions.has_flag("view_salaries"):
        raise PermissionDenied("Your role does not see salaries")
    data = row["data"]
    worker = conn.execute("SELECT name, employee_code FROM employee WHERE id=?", (data.get("employee_id"),)).fetchone()
    account = conn.execute("SELECT name FROM account WHERE id=?", (data.get("paid_from"),)).fetchone()
    return data | {
        "doc_no": row["doc_no"],
        "worker": worker[0] if worker else "",
        "code": worker[1] if worker else "",
        "account": account[0] if account else "",
    }
