"""Advances and Loans to workers, and their write-off (PRD v3 Part 11 §7.5; FIN-44, FIN-66, F-43). Not the party
advances of advances.py. Keep in step with private.doc_advance and private.doc_advance_write_off.

An advance is money out and a Worker Ledger line, never an expense. What a later payment recovers is stored by that
payment as data["recoveries"] = [{"advance_id", "amount"}], with "advance:<id>" in its `uses`, and posts no second
ledger line (PD-72). Outstanding is always worked out, never stored.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display
from stockflow.domain.pay import ADVANCE_TYPES, CYCLE_DAYS, RECOVERY_PLANS, pay_on
from stockflow.domain.session import Session
from stockflow.services import approvals, books
from stockflow.services.field_service import hidden
from stockflow.services.ops.base import ZERO, Built, Context, DocType, choice, need, number, one, q6, s, text
from stockflow.services.ops.earnings import contract_worker, sees_pay
from stockflow.services.posting import EARNING_SOURCES, Posting
from stockflow.services.settings_service import read

BAD_DEBTS_ID = "5f000009-0000-4000-8000-000000000002"  # seeded on both sides (MS-11)
BAD_DEBTS = "Bad debts – workers"


def recovered(conn: sqlite3.Connection, advance_id: str) -> Decimal:
    value = conn.execute(
        "SELECT dsum(r.value ->> 'amount') FROM document_live AS d, json_each(d.data, '$.recoveries') AS r "
        "WHERE r.value ->> 'advance_id' = ?",
        (advance_id,),
    ).fetchone()[0]
    return Decimal(value or 0)


def written_off(conn: sqlite3.Connection, advance_id: str) -> Decimal:
    """By the Owner's write-off entry, or in a Final Settlement."""
    value = conn.execute(
        "SELECT dsum(a) FROM (SELECT data ->> 'amount' AS a FROM document_live "
        "WHERE doc_type='advance_write_off' AND data ->> 'advance_id' = ? UNION ALL "
        "SELECT w.value ->> 'amount' FROM document_live AS d, json_each(d.data, '$.written_off') AS w "
        "WHERE d.doc_type='final_settlement' AND w.value ->> 'advance_id' = ?)",
        (advance_id, advance_id),
    ).fetchone()[0]
    return Decimal(value or 0)


def outstanding(conn: sqlite3.Connection, advance_id: str, amount: str) -> Decimal:
    """F-43: Advance − Σ recovered; a written-off advance is owed no more."""
    return Decimal(amount) - recovered(conn, advance_id) - written_off(conn, advance_id)


def open_advances(conn: sqlite3.Connection, employee_id: str, *, skip: str = "") -> list[dict[str, Any]]:
    """The worker's advances still owed, oldest first: the order a payment recovers them in."""
    rows = conn.execute(
        "SELECT id, doc_no, doc_date, data FROM document_live WHERE doc_type='advance' AND id <> ? "
        "AND data ->> 'employee_id' = ? ORDER BY doc_date, created_at, doc_no",
        (skip, employee_id),
    ).fetchall()
    out = []
    for row in rows:
        data = json.loads(row["data"])
        left = outstanding(conn, row["id"], data["amount"])
        if left > 0:
            out.append(data | {"id": row["id"], "doc_no": row["doc_no"], "outstanding": left})
    return out


def status(conn: sqlite3.Connection, advance_id: str, amount: str) -> str:
    # a sheet unposted after the write-off: what it had recovered is owed again, so the advance is open
    if outstanding(conn, advance_id, amount) > 0:
        return "Open"
    return "Written off" if written_off(conn, advance_id) else "Recovered"


def _average_earnings(ctx: Context, worker_id: str) -> Decimal | None:
    """What the worker earns in one pay cycle; None when this PC cannot tell."""
    if not sees_pay(ctx.conn, ctx.session):
        return None
    row = one(ctx.conn, "SELECT pay_cycle, rate, pay_history FROM employee_pay WHERE id=?", worker_id)
    if row is None:
        return None
    days = CYCLE_DAYS.get(row["pay_cycle"], CYCLE_DAYS["Monthly"])
    if contract_worker(ctx.conn, worker_id, ctx.on) is None:  # salary: a month's salary, scaled to the cycle
        entry = pay_on(json.loads(row["pay_history"] or "[]"), ctx.on)
        salary = (entry["rate"] if entry else None) or row["rate"]
        return q6(Decimal(str(salary)) * days / CYCLE_DAYS["Monthly"]) if salary else None
    marks = ",".join("?" * len(EARNING_SOURCES))
    total, first = ctx.conn.execute(
        "SELECT dsum(amount), min(entry_date) FROM worker_line_live WHERE employee_id=? AND entry_date <= ? "  # noqa: S608
        f"AND source_type IN ({marks}, 'earning_adjustment')",
        (worker_id, ctx.on.isoformat(), *EARNING_SOURCES),
    ).fetchone()
    if not first:
        return None  # nothing earned yet
    span = max((ctx.on - date.fromisoformat(first)).days + 1, days)
    return q6(Decimal(total) * days / span)


class Advance(DocType):
    name, title, menu, series = "advance", "Advance / Loan", "payroll.advances", "advance"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        worker = need(conn, "employee", data.get("employee_id"), "employee_id")
        kind = choice(data, "advance_type", ADVANCE_TYPES, "Advance")
        amount = number(data, "amount", positive=True)
        account = need(conn, "account", data.get("paid_from"), "paid_from")
        plan = choice(
            data, "recovery_plan", tuple(p for p, _ in RECOVERY_PLANS), "full" if kind == "Advance" else "instalment"
        )
        instalment = number(data, "instalment", positive=True) if plan == "instalment" else None

        owed = sum((a["outstanding"] for a in open_advances(conn, worker["id"], skip=ctx.doc_id)), ZERO)
        limit = Decimal(read(conn, "advance_limit_per_worker"))
        if owed + amount > limit:
            ctx.warnings.append(
                f"advance receivable from {worker['name']} would be {display(owed + amount)}, "
                f"above the limit of {display(limit)}"
            )
        average = _average_earnings(ctx, worker["id"])
        if average is not None and amount > average:
            ctx.warnings.append(f"more than {worker['name']}'s average earnings for one pay cycle")
        if books.account_balance(conn, account["id"]) < amount:
            ctx.warnings.append(f"{account['name']} would go below zero")

        out = {
            "date": ctx.on.isoformat(),
            "employee_id": worker["id"],
            "advance_type": kind,
            "amount": s(amount),
            "paid_from": account["id"],
            "recovery_plan": plan,
            "instalment": s(instalment),
            "notes": text(data, "notes"),
        }

        def post(p: Posting) -> None:
            p.cash("advance", account["id"], money_out=amount)
            p.worker("advance", worker["id"], "loan" if kind == "Loan" else "advance", amount)

        return Built(out, post, creates=[f"advance:{ctx.doc_id}"])

    def approval(self, ctx: Context, data: dict[str, Any]) -> str:
        return approvals.large_advance(ctx.conn, ctx.session, data["amount"])

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        amount = row["data"].get("amount")
        return status(conn, row["id"], amount) if amount else "Saved"  # the amount may be hidden


class AdvanceWriteOff(DocType):
    """The worker will not repay (FIN-44): Owner only. The entry is the expense "Bad debts – workers" (PD-80): it
    carries the head and the amount; no money moves."""

    name, title, menu = "advance_write_off", "Advance Write-off", "payroll.advances"

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        advance = need(ctx.conn, "document", data.get("advance_id"), "advance_id")
        count = ctx.conn.execute(
            "SELECT count(*) FROM document WHERE doc_type='advance_write_off' AND data ->> 'advance_id' = ?",
            (advance["id"],),
        ).fetchone()[0]
        return f"{advance['doc_no']}-WO" + (str(count + 1) if count else "")

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        if ctx.session.role != "owner":
            raise PermissionDenied("Only the Owner writes off an advance")
        advance = need(conn, "document", data.get("advance_id"), "advance_id")
        if advance["doc_type"] != "advance" or advance["status"] != "active":
            raise ValidationError("advance_id", "choose a posted advance")
        if ctx.old and ctx.old["data"]["advance_id"] != advance["id"]:
            raise ValidationError("advance_id", "cannot change: cancel this write-off and make another")
        if ctx.on.isoformat() < advance["doc_date"]:
            raise ValidationError("date", "cannot be before the advance")
        given = json.loads(advance["data"])
        left = outstanding(conn, advance["id"], given["amount"])
        if left <= 0:
            raise ValidationError("advance_id", "nothing is outstanding on this advance")
        reason = text(data, "write_off_reason", required=True)
        head = one(
            conn,
            "SELECT id, name FROM expense_head WHERE id=? OR name=? ORDER BY id<>? LIMIT 1",
            BAD_DEBTS_ID,
            BAD_DEBTS,
            BAD_DEBTS_ID,
        )
        if head is None:
            raise ValidationError("expense_head", f"the expense head {BAD_DEBTS} is missing")
        out = {
            "date": ctx.on.isoformat(),
            "advance_id": advance["id"],
            "advance_no": advance["doc_no"],
            "employee_id": given["employee_id"],
            "amount": s(left),
            "write_off_reason": reason,
            "expense_head_id": head["id"],
            "expense_head": head["name"],
        }

        def post(p: Posting) -> None:
            p.worker("advance_write_off", given["employee_id"], "write_off", left)

        return Built(out, post, uses=[f"advance:{advance['id']}"])


def advance_rows(conn: sqlite3.Connection, session: Session, offset: int = 0, limit: int = 200) -> list[dict[str, Any]]:
    """The advances list: what was given, taken back and still owed, newest first."""
    session.permissions.require("payroll.advances", "view")
    if not session.permissions.has_flag("view_salaries"):
        return []
    gone = hidden(conn, session, "advance", ruled_only=True)
    rows = conn.execute(
        "SELECT d.id, d.doc_no, d.doc_date, d.data, d.status, d.sync_state, e.name AS worker FROM document AS d "
        "LEFT JOIN employee AS e ON e.id = d.data ->> 'employee_id' WHERE d.doc_type='advance' "
        "ORDER BY d.doc_date DESC, d.created_at DESC, d.doc_no DESC LIMIT ? OFFSET ?",
        (limit, offset),
    ).fetchall()
    out = []
    for r in rows:
        data = json.loads(r["data"])
        amount = data.get("amount")
        posted = r["status"] == "active" and amount is not None
        row = {
            "id": r["id"],
            "doc_no": r["doc_no"],
            "date_text": f"{date.fromisoformat(r['doc_date']):%d-%m-%Y}",
            "worker": r["worker"],
            "advance_type": data.get("advance_type"),
            "amount": None if amount is None else Decimal(amount),
            "recovered": recovered(conn, r["id"]) if posted else None,
            "outstanding": outstanding(conn, r["id"], amount) if posted else None,
            "status_text": status(conn, r["id"], amount)
            if posted
            else {"pending": "Pending approval", "cancelled": "Cancelled"}.get(r["status"], ""),
            "sync_state": r["sync_state"],
        }
        out.append({k: (None if k in gone else v) for k, v in row.items()})
    return out
