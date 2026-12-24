"""Contract earnings and Earning Adjustments (PRD v3 Part 6 §2.8, Part 11 §7.4; FIN-62 to FIN-64).

A PC that may not see pay writes no earning: the server does (private.settle_earnings keeps in step with `settle`).
An earning is never edited or reversed. What an entry should pay is compared with what it has paid, and the
difference is one more line, so a payment already made is never touched (CC-17, CC-20).
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Iterable, Mapping
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.pay import is_contract, pay_on
from stockflow.domain.session import Session
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.ops import queries
from stockflow.services.ops.base import ZERO, Built, Context, DocType, need, one, q6, s, text
from stockflow.services.posting import EARNING_SOURCES, Posting
from stockflow.services.rates import worker_rate
from stockflow.services.settings_service import read

SPLIT_METHODS = ("shift_meters", "equal", "manual")
_PAY_FIELDS = {"rate", "pay_type", "contract_basis", "rate_override", "pay_history"}


@dataclass(frozen=True)
class Earning:
    employee_id: str
    amount: Decimal
    quantity: Decimal
    rate: Decimal


def sees_pay(conn: sqlite3.Connection, session: Session) -> bool:
    """Whether this PC holds the pay types and the Rate Card this user's earnings are worked out from."""
    perms = session.permissions
    return (
        perms.has_flag("view_salaries")
        and perms.can("payroll.rate_card")
        and perms.can("masters.employees")
        and not hidden(conn, session, "employee") & _PAY_FIELDS
        and "rate" not in hidden(conn, session, "rate_card")
    )


def contract_worker(conn: sqlite3.Connection, employee_id: str, on: date) -> dict[str, Any] | None:
    """(id, name, job, basis) of a worker on contract on that date; None for a salary worker."""
    row = one(
        conn,
        "SELECT e.id, e.name, e.job, e.pay_type, p.contract_basis, p.pay_history FROM employee AS e "
        "LEFT JOIN employee_pay AS p ON p.id = e.id WHERE e.id=?",
        employee_id,
    )
    if row is None:
        return None
    entry = pay_on(json.loads(row["pay_history"] or "[]"), on)
    pay_type = entry["pay_type"] if entry else row["pay_type"]
    if not is_contract(pay_type):
        return None
    basis = row["contract_basis"] or ("day" if pay_type == "Daily" else None)
    return {"id": row["id"], "name": row["name"], "job": row["job"], "basis": basis}


def _rate(
    conn: sqlite3.Connection, worker: Mapping[str, Any], basis: str, on: date, **keys: str | None
) -> Decimal | None:
    return worker_rate(conn, worker["id"], job=worker["job"], basis=basis, on=on, **keys)


def _missing(conn: sqlite3.Connection, worker: Mapping[str, Any], on: date, field: str, **keys: str | None) -> None:
    quality = one(conn, "SELECT quality_name FROM quality WHERE id=?", keys.get("quality_id"))
    said = [f"{worker['name']} ({worker['job']})"]
    if quality:
        said.append(quality["quality_name"])
    if keys.get("grade"):
        said.append(f"grade {keys['grade']}")
    raise ValidationError(
        field,
        f"no rate for {', '.join(said)} on {on:%d-%m-%Y}: add a rate in Contract Rate Card"
        + (" or give the worker a 0 share with a reason" if field == "shares" else ""),
    )


# -- working out what an entry pays ----------------------------------------------------------------------------------
def split(
    ctx: Context, data: Mapping[str, Any], loads: list[dict[str, Any]], loom: dict[str, Any]
) -> tuple[str, dict[str, Decimal], Decimal, list[str], str]:
    """(method, {worker: weight}, total weight, production rows used, reason) of one than (F-39, PD-46, CC-13,
    CC-15). A worker's share is weight ÷ total."""
    conn = ctx.conn
    method = str(data.get("split_method") or read(conn, "earning_split_method"))
    if method not in SPLIT_METHODS:
        raise ValidationError("split_method", f"must be one of {', '.join(SPLIT_METHODS)}")
    defaults = {e for load in loads for ids in queries.load_weavers(conn, load["id"], loom).values() for e in ids}
    woven: dict[str, Decimal] = {}
    used: list[str] = []
    if is_on(conn, "daily_production"):
        for row in _shift_rows(ctx, [load["id"] for load in loads]):
            used.append(row["id"])
            meters = Decimal(row["meters"])
            if row["weaver_id"] and meters > 0:
                woven[row["weaver_id"]] = woven.get(row["weaver_id"], ZERO) + meters
    if method == "manual":
        return method, *_typed_split(conn, data), used, text(dict(data), "split_reason")
    weights = woven if method == "shift_meters" and woven else {e: Decimal(1) for e in woven or defaults}
    return method, weights, sum(weights.values(), ZERO), used, ""


def _shift_rows(ctx: Context, load_ids: list[str]) -> list[sqlite3.Row]:
    """Daily Production on these loads since the last doff. Thans cut at the same stop share the same rows."""
    conn = ctx.conn
    marks = ",".join("?" * len(load_ids))
    day = ctx.on.isoformat()
    others = conn.execute(
        "SELECT doc_date, data FROM document_live WHERE doc_type='doffing' AND id <> ? AND doc_date <= ? "  # noqa: S608
        f"AND (data ->> 'load_id' IN ({marks}) OR data ->> 'prev_load_id' IN ({marks})) ORDER BY doc_date, id",
        (ctx.doc_id, day, *load_ids, *load_ids),
    ).fetchall()
    taken = [(r["doc_date"], json.loads(r["data"]).get("split_rows") or []) for r in others]
    used = {row for _, rows in taken for row in rows}
    last = taken[-1][0] if taken else ""
    found = conn.execute(
        f"SELECT id, weaver_id, meters FROM production_row WHERE load_id IN ({marks}) "  # noqa: S608
        "AND doc_date >= ? AND doc_date <= ? ORDER BY id",
        (*load_ids, last, day),
    ).fetchall()
    fresh = [r for r in found if r["id"] not in used]
    if fresh or last != day:
        return fresh
    same = set(taken[-1][1])
    return [r for r in found if r["id"] in same]


def _typed_split(conn: sqlite3.Connection, data: Mapping[str, Any]) -> tuple[dict[str, Decimal], Decimal]:
    weights: dict[str, Decimal] = {}
    for line in data.get("shares") or []:
        worker = need(conn, "employee", line.get("employee_id"), "shares")["id"]
        if worker in weights:
            raise ValidationError("shares", "a worker is listed twice")
        pct = q6(to_decimal(line.get("pct") or "0", "shares"))
        if pct < 0:
            raise ValidationError("shares", "a share cannot be below 0")
        weights[worker] = pct
    total = sum(weights.values(), ZERO)
    if total != 100:
        raise ValidationError("shares", f"the shares add up to {s(total)}%, not 100%")
    if any(not pct for pct in weights.values()) and not text(dict(data), "split_reason"):
        raise ValidationError("split_reason", "say why a worker's share is 0")
    return weights, total


def share_lines(weights: Mapping[str, Decimal], total: Decimal) -> list[dict[str, Any]]:
    """The shares in percent, as stored; they add up to exactly 100."""
    workers = sorted(weights)
    out, left = [], Decimal(100)
    for number, worker in enumerate(workers, start=1):
        pct = left if number == len(workers) else q6(weights[worker] * 100 / total)
        left -= pct
        out.append({"employee_id": worker, "pct": s(pct)})
    return out


def split_text(conn: sqlite3.Connection, lines: Iterable[Mapping[str, Any]]) -> str:
    names = dict(conn.execute("SELECT id, name FROM employee").fetchall())
    return " · ".join(
        f"{names.get(x['employee_id'], '?')} {Decimal(x['pct']).quantize(Decimal('0.01')).normalize():f}%"
        for x in lines
    )


def doffing_earnings(
    ctx: Context,
    weights: Mapping[str, Decimal],
    total: Decimal,
    meters: Decimal,
    *,
    quality_id: str,
    grade: str,
    loom_type: str | None,
) -> list[Earning]:
    """F-38: Than Meters × Share × Rate, for each contract worker paid per meter."""
    out = []
    keys: dict[str, str | None] = {"quality_id": quality_id, "grade": grade, "loom_type": loom_type}
    for worker_id in sorted(weights):
        worker = contract_worker(ctx.conn, worker_id, ctx.on)
        weight = weights[worker_id]
        if worker is None or worker["basis"] not in (None, "meter") or not weight:
            continue
        rate = _rate(ctx.conn, worker, "meter", ctx.on, **keys)
        if rate is None:
            _missing(ctx.conn, worker, ctx.on, "shares", **keys)
            continue
        out.append(Earning(worker_id, q6(meters * weight * rate / total), q6(meters * weight / total), rate))
    return out


def fitter_earnings(ctx: Context, fitter_id: str | None, quality_id: str, loom_type: str | None) -> list[Earning]:
    """FIN-63: per beam fitted. A worker with no basis of their own is paid if the card has a per-beam rate."""
    worker = contract_worker(ctx.conn, fitter_id, ctx.on) if fitter_id else None
    if worker is None or worker["basis"] not in (None, "beam"):
        return []
    keys: dict[str, str | None] = {"quality_id": quality_id, "loom_type": loom_type}
    rate = _rate(ctx.conn, worker, "beam", ctx.on, **keys)
    if rate is None:
        if worker["basis"] == "beam":
            _missing(ctx.conn, worker, ctx.on, "fitter_id", **keys)
        return []
    return [Earning(worker["id"], rate, Decimal(1), rate)]


# -- the "Contract earning event" setting (Part 14 §10.8, OQ-11): cloth is paid once -----------------------------------
# A production entry made while the setting says Daily Production is stamped pay_event="production" and keeps that
# stamp through edits. Doffing pays only the part of a than whose rows carry no stamp, so switching the setting either
# way never pays the same meters twice.
def pay_event(ctx: Context) -> str | None:
    """ "production" or None (at doffing) for the entry being saved; a saved entry keeps its own."""
    if ctx.old:
        return ctx.old["data"].get("pay_event")
    return "production" if read(ctx.conn, "earning_event") == "production" else None


def meter_earnings(
    ctx: Context, worker_id: str | None, meters: Decimal, *, quality_id: str, loom_type: str | None
) -> list[Earning]:
    """A production row's meters × rate, for a contract weaver paid per meter. No grade is known yet."""
    worker = contract_worker(ctx.conn, worker_id, ctx.on) if worker_id else None
    if worker is None or worker["basis"] not in (None, "meter") or not meters:
        return []
    keys: dict[str, str | None] = {"quality_id": quality_id, "loom_type": loom_type}
    rate = _rate(ctx.conn, worker, "meter", ctx.on, **keys)
    if rate is None:
        _missing(ctx.conn, worker, ctx.on, "weaver_id", **keys)
        return []
    return [Earning(worker["id"], q6(meters * rate), meters, rate)]


def unpaid_meters(ctx: Context, meters: Decimal, rows: list[str], event: str | None) -> Decimal:
    """The meters of a than that Doffing still has to pay."""
    total = paid = ZERO
    for row in ctx.conn.execute(
        "SELECT data ->> 'meters' AS meters, data ->> 'pay_event' AS event FROM document_live "
        "WHERE id IN (SELECT value FROM json_each(?))",
        (json.dumps(rows),),
    ):
        total += Decimal(row["meters"])
        if row["event"] == "production":
            paid += Decimal(row["meters"])
    if total:
        return q6(meters * (total - paid) / total)
    if event == "production" and is_on(ctx.conn, "daily_production"):
        ctx.warnings.append("earnings come from Daily Production and none is recorded: this than pays nothing")
        return ZERO
    return meters


def day_earnings(
    conn: sqlite3.Connection, worker_id: str | None, on: date, entry_id: str, **keys: str | None
) -> list[Earning]:
    """FIN-63: one day's pay for a day-rate worker, once however many entries name them that day."""
    worker = contract_worker(conn, worker_id, on) if worker_id else None
    if worker is None or worker["basis"] != "day":
        return []
    if conn.execute(
        "SELECT 1 FROM worker_line_live WHERE employee_id=? AND entry_date=? AND source_type='production' "
        "AND source_id <> ? GROUP BY source_id HAVING CAST(dsum(amount) AS REAL) <> 0",
        (worker_id, on.isoformat(), entry_id),
    ).fetchone():
        return []
    rate = _rate(conn, worker, "day", on, **keys)
    if rate is None:
        _missing(conn, worker, on, "weaver_id", **keys)
        return []
    return [Earning(worker["id"], rate, Decimal(1), rate)]


# -- writing ----------------------------------------------------------------------------------------------------------
def settle(p: Posting, source_type: str, wanted: Iterable[Earning], *, of: tuple[str, str] | None = None) -> None:
    """Make the entry's earnings come to `wanted`, dated the entry. The first line of a worker is Earned; every
    later difference is an adjustment."""
    source_id = of[0] if of else p.source_id
    marks = ",".join("?" * len(EARNING_SOURCES))
    posted = {
        (r[0], r[1]): Decimal(r[2])
        for r in p.conn.execute(
            "SELECT employee_id, entry_date, dsum(amount) FROM worker_line_live WHERE source_id=? "  # noqa: S608
            f"AND source_type IN ({marks}) GROUP BY employee_id, entry_date",
            (source_id, *EARNING_SOURCES),
        )
    }
    day = p.on.isoformat()
    new = {(e.employee_id, day): e for e in wanted}
    earned = {worker for worker, _ in posted}
    for key in sorted(posted.keys() | new.keys()):
        worker, on = key
        line = new.get(key)
        delta = (line.amount if line else ZERO) - posted.get(key, ZERO)
        if not delta:
            continue
        first = worker not in earned and delta > 0
        p.worker(
            source_type,
            worker,
            "earned" if first else "adjustment",
            delta,
            quantity=line.quantity if line and first else None,
            rate=line.rate if line and first else None,
            on=on,
            of=of,
        )


def cover_day(ctx: Context, p: Posting, worker_id: str | None, on: str, skip: str) -> None:
    """The entry that carried a day's pay is gone: another entry of that worker and date earns it instead."""
    if not worker_id:
        return
    row = one(
        ctx.conn,
        "SELECT id, doc_no, data FROM document_live WHERE doc_type='production' AND id <> ? AND doc_date=? "
        "AND data ->> 'weaver_id' = ? ORDER BY id LIMIT 1",
        skip,
        on,
        worker_id,
    )
    if row is None:
        return
    data = json.loads(row["data"])
    loom = one(ctx.conn, "SELECT loom_type FROM loom WHERE id=?", data["loom_id"])
    wanted = day_earnings(
        ctx.conn,
        worker_id,
        date.fromisoformat(on),
        row["id"],
        quality_id=data["quality_id"],
        loom_type=loom["loom_type"] if loom else None,
    )
    if wanted:
        other = Posting(p.conn, p.post_id, p.source_id, p.source_no, date.fromisoformat(on), p.user_id, p.version)
        other._count = p._count  # one numbering for the save
        settle(other, "production", wanted, of=(row["id"], row["doc_no"]))


def cancelled(ctx: Context, old: Mapping[str, Any]) -> None:
    """After the books are reversed: take back what the cancelled entry earned."""
    kind = str(old["doc_type"])
    if kind not in EARNING_SOURCES or not sees_pay(ctx.conn, ctx.session):
        return
    p = Posting(ctx.conn, ctx.post_id, ctx.doc_id, ctx.doc_no, ctx.on, ctx.session.user_id, old["version"] + 1)
    settle(p, kind, [])
    if kind == "production" and is_on(ctx.conn, "contract_pay"):
        cover_day(ctx, p, old["data"].get("weaver_id"), ctx.on.isoformat(), ctx.doc_id)


# -- reading -----------------------------------------------------------------------------------------------------------
KINDS = {
    "doffing": "Doffing",
    "beam_loading": "Beam Loading",
    "production": "Daily Production",
    "inhouse_packing": "In-house Packing",
    "unpack": "Repack",
    "than_tool": "Regrade",
    "earning_adjustment": "Earning Adjustment",
}


def paid_marks(conn: sqlite3.Connection, employee_ids: Iterable[str]) -> dict[str, tuple[str, Decimal]]:
    """{line id: (on which payment, still unpaid)} of every line that adds to a worker's balance. What was taken
    (payments, advances, deductions) covers what was earned, oldest first. Cancelled pairs do not count."""
    out: dict[str, tuple[str, Decimal]] = {}
    for employee_id in employee_ids:
        lines = conn.execute(
            "SELECT id, kind, source_id, source_no, amount, reverses_id FROM worker_line_live WHERE employee_id=? "
            "ORDER BY entry_date, created_at, id",
            (employee_id,),
        ).fetchall()
        undone = {r["reverses_id"] for r in lines if r["reverses_id"]}
        credits: list[list[Any]] = []  # [line id, source id, still unpaid, [payments], amount]
        taken: list[list[Any]] = []  # [kind, entry number, amount]
        forgiven = ZERO
        for r in lines:
            if r["reverses_id"] or r["id"] in undone:
                continue
            value = Decimal(r["amount"])
            if r["kind"] == "write_off":
                forgiven += value
                continue
            if value > 0:
                credits.append([r["id"], r["source_id"], value, [], value])
                continue
            if r["kind"] == "adjustment":  # less earned by the same entry, not money paid
                for c in credits:
                    if c[1] == r["source_id"] and value < 0:
                        cut = min(c[2], -value)
                        c[2] -= cut
                        c[4] -= cut
                        value += cut
            if value < 0:
                taken.append([r["kind"], r["source_no"], -value])
        for t in taken:  # a written-off advance covers nothing
            if t[0] in ("advance", "loan"):
                cut = min(forgiven, t[2])
                t[2] -= cut
                forgiven -= cut
        number = 0
        for c in credits:
            while c[2] > 0 and number < len(taken):
                part = min(c[2], taken[number][2])
                if part > 0:
                    c[2] -= part
                    taken[number][2] -= part
                    c[3].append(taken[number][1])
                if not taken[number][2]:
                    number += 1
            said = ", ".join(dict.fromkeys(c[3]))
            if c[2] > 0:
                said = f"Part: {said}" if said else "No"
            out[c[0]] = (said, c[2])
    return out


def earning_lines(
    conn: sqlite3.Connection, session: Session, offset: int = 0, limit: int = 200
) -> list[dict[str, Any]]:
    """The Contract Earnings list: every earning and adjustment line, newest first (Part 11 §7.4)."""
    session.permissions.require("payroll.earnings", "view")
    if not session.permissions.has_flag("view_salaries"):
        return []
    kinds = (*EARNING_SOURCES, "earning_adjustment")
    marks = ",".join("?" * len(kinds))
    rows = conn.execute(
        "SELECT w.id, w.entry_date, w.kind, w.source_type, w.source_id, w.source_no, w.reverses_id, w.quantity, "  # noqa: S608
        "w.rate, w.amount, w.employee_id, e.name AS worker, d.data ->> 'grade' AS grade, q.quality_name AS quality "
        "FROM worker_line_live AS w LEFT JOIN employee AS e ON e.id = w.employee_id "
        "LEFT JOIN document AS d ON d.id = w.source_id "
        "LEFT JOIN beam AS b ON w.source_type = 'beam_loading' AND b.id = d.data ->> 'beam_id' "
        "LEFT JOIN quality AS q ON q.id = coalesce(d.data ->> 'quality_id', b.quality_id) "
        f"WHERE w.source_type IN ({marks}) "
        "ORDER BY w.entry_date DESC, w.created_at DESC, w.id LIMIT ? OFFSET ?",
        (*kinds, limit, offset),
    ).fetchall()
    marks_of = paid_marks(conn, {r["employee_id"] for r in rows})
    out = []
    for r in rows:
        row = dict(r)
        row["paid_on"] = marks_of.get(row["id"], ("", ZERO))[0]
        row["date_text"] = f"{date.fromisoformat(row['entry_date']):%d-%m-%Y}"
        row["source_text"] = KINDS[row["source_type"]]
        if row["kind"] == "adjustment" and row["source_type"] != "earning_adjustment":
            row["source_text"] += " (adjustment)"
        if row["reverses_id"]:
            row["source_text"] += " (cancelled)"
        for key in ("quantity", "rate", "amount"):
            row[key] = None if row[key] in (None, "") else Decimal(str(row[key]))
        out.append(row)
    return out


class EarningAdjustment(DocType):
    """The Earning Adjustment form: a rate correction or a bonus, + or −, with a reason (FIN-64, PERM-19)."""

    name, title, menu, series = "earning_adjustment", "Earning Adjustment", "payroll.earnings", "earning_adjustment"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        if ctx.session.role not in ("owner", "accountant"):
            raise PermissionDenied("Only the Owner or an Accountant adjusts earnings")
        worker = need(ctx.conn, "employee", data.get("employee_id"), "employee_id")
        if data.get("amount") in (None, ""):
            raise ValidationError("amount", "required")
        amount = q6(to_decimal(data["amount"], "amount"))
        if not amount:
            raise ValidationError("amount", "not nothing: + pays the worker more, − takes back")
        linked = data.get("linked_id") or None
        if linked and one(ctx.conn, "SELECT 1 AS x FROM document WHERE id=?", linked) is None:
            raise ValidationError("linked_id", "not found")
        out = {
            "date": ctx.on.isoformat(),
            "employee_id": worker["id"],
            "amount": s(amount),
            "adjust_reason": text(data, "adjust_reason", required=True),
            "linked_id": linked,
            "notes": text(data, "notes"),
        }

        def post(p: Posting) -> None:
            p.worker("earning_adjustment", worker["id"], "adjustment", amount)

        return Built(out, post)
