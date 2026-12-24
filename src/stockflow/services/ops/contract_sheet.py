"""The Contract Pay Sheet for any period (PRD v3 Part 11 §7.7; FIN-68, FIN-70, FIN-72, PD-72, CC-59, CC-60).
Saving is "Post Sheet"; cancelling is "unpost". Keep in step with private.doc_contract_sheet.

Earnings are already in the Worker Ledger, dated the doffing (so a period across two months keeps each in its own
month). The sheet adds none: it posts only Other Deduction. An advance deduction is data["recoveries"] with no
second ledger line. No money moves: Pay Worker (ops/pay_worker.py) does that, storing
data["sheet_payments"] = [{"sheet_id", "employee_id", "amount"}] with "contract_sheet:<id>" in its `uses`, which
also blocks unposting a paid sheet and names the payment (BR-06).

Net payable = everything unpaid up to the period end (Earnings + Adjustments + Earlier balance) − Advance
Deduction − Other Deduction. Earlier balance is what is left of the ledger balance, so anything already paid
comes off it.
"""

from __future__ import annotations

import json
import sqlite3
from calendar import monthrange
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display
from stockflow.services.feature_service import is_on
from stockflow.services.ops.base import ZERO, Built, Context, DocType, as_date, need, number, one, q6, s, text
from stockflow.services.ops.earnings import contract_worker
from stockflow.services.ops.salary_sheet import paid
from stockflow.services.ops.worker_advances import open_advances
from stockflow.services.posting import EARNING_SOURCES, Posting
from stockflow.services.settings_service import read

_EARNED = ", ".join(repr(x) for x in EARNING_SOURCES)
# the entries of a period that still pay the worker something (a cancelled one nets to nothing)
_PAYING = (
    "SELECT source_id FROM worker_line_live WHERE employee_id=? AND source_type=? "
    "GROUP BY source_id HAVING CAST(dsum(amount) AS REAL) <> 0"
)


def _sum(conn: sqlite3.Connection, where: str, *args: Any) -> Decimal:
    value = conn.execute(f"SELECT dsum(amount) FROM worker_line_live WHERE {where}", args).fetchone()[0]  # noqa: S608
    return Decimal(value or 0)


def unpaid(conn: sqlite3.Connection, employee_id: str, start: date, end: date) -> tuple[Decimal, Decimal, Decimal]:
    """(earnings in the period, adjustments in it, everything unpaid up to its end before any advance is
    taken off)."""
    period = (employee_id, start.isoformat(), end.isoformat())
    within = "employee_id=? AND entry_date BETWEEN ? AND ? AND kind="
    earned = _sum(conn, within + "'earned'", *period)
    adjusted = _sum(conn, within + "'adjustment'", *period)
    later = _sum(
        conn, "employee_id=? AND entry_date > ? AND kind IN ('earned', 'adjustment')", employee_id, end.isoformat()
    )
    owed = sum((a["outstanding"] for a in open_advances(conn, employee_id)), ZERO)
    return earned, adjusted, _sum(conn, "employee_id=?", employee_id) - later + owed


def on_contract(conn: sqlite3.Connection, employee_id: str, start: date, end: date) -> bool:
    if contract_worker(conn, employee_id, end):
        return True
    return bool(
        conn.execute(
            f"SELECT 1 FROM worker_line_live WHERE employee_id=? AND source_type IN ({_EARNED}) "  # noqa: S608
            "AND entry_date BETWEEN ? AND ?",
            (employee_id, start.isoformat(), end.isoformat()),
        ).fetchone()
    )


def _other_sheet(conn: sqlite3.Connection, employee_id: str, start: date, end: date, skip: str) -> str | None:
    row = one(
        conn,
        "SELECT doc_no FROM contract_sheet_row WHERE employee_id=? AND period_from <= ? AND period_to >= ? "
        "AND sheet_id <> ? ORDER BY doc_no LIMIT 1",
        employee_id,
        end.isoformat(),
        start.isoformat(),
        skip,
    )
    return row["doc_no"] if row else None


def eligible(conn: sqlite3.Connection, start: date, end: date, *, skip: str = "") -> list[str]:
    """Contract workers with something unpaid, on no other sheet of these days."""
    rows = conn.execute("SELECT id FROM employee WHERE active=1 ORDER BY name, employee_code").fetchall()
    return [
        r[0]
        for r in rows
        if on_contract(conn, r[0], start, end)
        and not _other_sheet(conn, r[0], start, end, skip)
        and unpaid(conn, r[0], start, end)[2] > 0
    ]


def detail(conn: sqlite3.Connection, employee_id: str, start: date, end: date) -> str:
    """Meters by quality and grade, beams fitted and days worked in the period."""
    period = (start.isoformat(), end.isoformat())
    meters: dict[tuple[str, str], Decimal] = {}
    for row in conn.execute(
        "SELECT d.data, q.quality_name FROM document_live AS d "  # noqa: S608
        "LEFT JOIN quality AS q ON q.id = d.data ->> 'quality_id' WHERE d.doc_type='doffing' "
        f"AND d.doc_date BETWEEN ? AND ? AND d.id IN ({_PAYING})",
        (*period, employee_id, "doffing"),
    ):
        data = json.loads(row["data"])
        key = (row["quality_name"] or "", data.get("grade") or "")
        for share in data.get("shares") or []:
            if share["employee_id"] == employee_id:
                part = q6(Decimal(data["meters"]) * Decimal(share["pct"]) / 100)
                meters[key] = meters.get(key, ZERO) + part
    said = [" ".join(x for x in (*key, f"{s(meters[key])} m") if x) for key in sorted(meters)]
    for label, source, what in (("beams", "beam_loading", "d.id"), ("days", "production", "d.doc_date")):
        count = conn.execute(
            f"SELECT count(DISTINCT {what}) FROM document_live AS d WHERE d.doc_type=? "  # noqa: S608
            f"AND d.doc_date BETWEEN ? AND ? AND d.id IN ({_PAYING})",
            (source, *period, employee_id, source),
        ).fetchone()[0]
        if count:
            said.append(f"{label}: {count}")
    return " · ".join(said)


def below_minimum(conn: sqlite3.Connection, employee_id: str, start: date, end: date) -> list[tuple[str, Decimal]]:
    """(month, earnings) of each whole month of the period that a full-month contract worker earned less than the
    Settings minimum in (FIN-70). Empty while the switch is off."""
    if not is_on(conn, "minimum_wage_check"):
        return []
    minimum = Decimal(read(conn, "minimum_wage_monthly"))
    row = one(conn, "SELECT joining_date, leaving_date FROM employee WHERE id=?", employee_id) or {}
    out: list[tuple[str, Decimal]] = []
    first = start if start.day == 1 else date(start.year + start.month // 12, start.month % 12 + 1, 1)
    while True:
        last = first.replace(day=monthrange(first.year, first.month)[1])
        if last > end:
            return out
        whole = not (row.get("joining_date") or "") > first.isoformat() and not (
            row.get("leaving_date") and row["leaving_date"] < last.isoformat()
        )
        if whole and contract_worker(conn, employee_id, first) and contract_worker(conn, employee_id, last):
            total = _sum(
                conn,
                "employee_id=? AND entry_date BETWEEN ? AND ? AND kind IN ('earned', 'adjustment')",
                employee_id,
                first.isoformat(),
                last.isoformat(),
            )
            if total < minimum:
                out.append((f"{first:%b %Y}", total))
        first = date(first.year + first.month // 12, first.month % 12 + 1, 1)


class ContractSheet(DocType):
    name, title, menu, series = "contract_sheet", "Contract Pay Sheet", "payroll.contract_sheet", "contract_sheet"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        if not ctx.session.permissions.has_flag("view_salaries"):
            raise PermissionDenied("Your role does not see salaries")
        start = as_date(data.get("period_from") or ctx.on, "period_from")
        end = as_date(data.get("period_to") or ctx.on, "period_to")
        if start > end:
            raise ValidationError("period_from", "is after the period end")
        if end > ctx.on:
            raise ValidationError("period_to", "cannot be after the sheet date")
        given = data.get("lines")
        if given is None:  # Create Pay Sheet
            given = [{"employee_id": i} for i in eligible(ctx.conn, start, end, skip=ctx.doc_id)]
        lines: list[dict[str, Any]] = []
        recoveries: list[dict[str, str | None]] = []
        for line in given:
            row, taken = self._line(ctx, line, start, end)
            if any(x["employee_id"] == row["employee_id"] for x in lines):
                raise ValidationError("employee_id", "a worker is listed twice")
            lines.append(row)
            recoveries += taken
        if not lines:
            raise ValidationError("lines", "no contract worker has anything unpaid")

        def total(key: str) -> str | None:
            return s(sum((Decimal(x[key]) for x in lines), ZERO))

        out = {
            "date": ctx.on.isoformat(),
            "period_from": start.isoformat(),
            "period_to": end.isoformat(),
            "lines": lines,
            "recoveries": recoveries,
            "total_earnings": total("earnings"),
            "total_net": total("net"),
            "total_pay_now": total("pay_now"),
        }

        def post(p: Posting) -> None:
            for x in lines:
                if Decimal(x["other_deduction"]):
                    p.worker("contract_sheet", x["employee_id"], "deduction", x["other_deduction"])

        uses = list(dict.fromkeys(f"advance:{r['advance_id']}" for r in recoveries))
        return Built(out, post, uses=uses, creates=[f"contract_sheet:{ctx.doc_id}"])

    def _line(
        self, ctx: Context, line: dict[str, Any], start: date, end: date
    ) -> tuple[dict[str, Any], list[dict[str, str | None]]]:
        conn = ctx.conn
        worker = need(conn, "employee", line.get("employee_id"), "employee_id")
        name = worker["name"]
        if not on_contract(conn, worker["id"], start, end):
            raise ValidationError("employee_id", f"{name} is not on contract in this period")
        other_sheet = _other_sheet(conn, worker["id"], start, end, ctx.doc_id)
        if other_sheet:
            raise ValidationError("employee_id", f"{name} is already on {other_sheet} for some of these days")
        earned, adjusted, total = unpaid(conn, worker["id"], start, end)
        if total <= 0:
            raise ValidationError("employee_id", f"{name} has nothing unpaid")

        other = number(line, "other_deduction", default=0)
        reason = text(line, "deduction_reason")
        if other and not reason:
            raise ValidationError("deduction_reason", f"{name}: say why it is deducted")
        if other > total:
            raise ValidationError("other_deduction", f"{name}: not above the unpaid {display(total)}")

        advances = open_advances(conn, worker["id"])
        owed = sum((a["outstanding"] for a in advances), ZERO)
        planned = ZERO
        for a in advances:
            if a["recovery_plan"] == "full":
                planned += a["outstanding"]
            elif a["recovery_plan"] == "instalment":
                planned += min(Decimal(a["instalment"]), a["outstanding"])
        deduction = number(line, "advance_deduction", default=min(planned, total - other))
        if deduction > min(owed, total - other):
            raise ValidationError("advance_deduction", f"{name}: not above {display(min(owed, total - other))}")
        taken: list[dict[str, str | None]] = []
        left = deduction
        for a in advances:  # oldest first (PD-72)
            amount = min(left, a["outstanding"])
            if amount <= 0:
                break
            taken.append({"advance_id": a["id"], "amount": s(amount)})
            left -= amount

        net = total - deduction - other
        pay_now = number(line, "pay_now", default=net)
        if pay_now > net:
            raise ValidationError("pay_now", f"{name}: not above the net payable {display(net)}")
        for month, amount in below_minimum(conn, worker["id"], start, end):
            ctx.warnings.append(f"{name} earned {display(amount)} in {month}, below the minimum wage")

        return {
            "employee_id": worker["id"],
            "detail": detail(conn, worker["id"], start, end),
            "earnings": s(earned),
            "adjustments": s(adjusted),
            "earlier": s(total - earned - adjusted),
            "advance_outstanding": s(owed),
            "advance_deduction": s(deduction),
            "other_deduction": s(other),
            "deduction_reason": reason,
            "net": s(net),
            "pay_now": s(pay_now),
            "carry": s(net - pay_now),
        }, taken

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        due = row["data"].get("total_pay_now")
        if due is None:  # the amounts may be hidden
            return "Saved"
        done = paid(conn, row["id"])
        if done >= Decimal(due):
            return "Paid"
        return "Partly paid" if done > 0 else "Unpaid"
