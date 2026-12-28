"""Read side of Finance (PRD Part 10): Receivables, Party Ledger, Cheque Register, Cash and Bank Book, Cost Sheet."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.session import Session
from stockflow.services import books
from stockflow.services.field_service import hidden, without
from stockflow.services.inventory.stock import lot_cost
from stockflow.services.ops import final_cost
from stockflow.services.ops.base import ZERO, q6
from stockflow.services.ops.finance import cheque_state, expected_cash
from stockflow.services.posting import EARNING_SOURCES
from stockflow.services.settings_service import read

LEDGER_TYPES = {
    "opening": "Opening", "bora": "Yarn bill", "sizing_bill": "Sizing bill", "process_bill": "Processing bill",
    "purchase_bill": "Purchase bill", "debit_note": "Debit note", "purchase_return": "Purchase return",
    "sales_invoice": "Sales invoice", "sales_return": "Sales return", "conversion_bill": "Conversion bill",
    "waste_sale": "Other sale", "payment": "Payment made", "receipt": "Payment received",
    "cheque_bounce": "Cheque bounced", "expense": "Expense", "manual": "Adjustment",
}  # fmt: skip
CASH_SOURCES = {
    "payment": "Payment", "receipt": "Receipt", "expense": "Expense", "salary": "Salary", "wages": "Contract pay",
    "advance": "Advance", "transfer": "Transfer", "cheque_cleared": "Cheque cleared",
}  # fmt: skip


def receivables(
    conn: sqlite3.Connection,
    session: Session,
    *,
    today: date | None = None,
    party_id: str | None = None,
    status: str | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Decimal]]:
    """Every invoice to collect: sales, conversion bills, other and waste sales (PRD §6.3)."""
    session.permissions.require("finance.receivables", "view")
    today = today or date.today()
    found = conn.execute(
        "SELECT b.id, b.bill_no, b.party_id, p.party_name, p.credit_limit, b.bill_date, b.due_date "
        "FROM bill_live AS b LEFT JOIN party AS p ON p.id = b.party_id WHERE b.direction='receivable' "
        "AND b.id NOT IN (SELECT bill_id FROM bill_void_live) ORDER BY b.due_date, b.bill_no"
    ).fetchall()
    rows: list[dict[str, Any]] = []
    totals = {"owed": ZERO, "due_7_days": ZERO, "overdue": ZERO}
    owed_by: dict[str, Decimal] = {}
    for bill in found:
        if party_id and bill["party_id"] != party_id:
            continue
        state = books.bill_state(conn, bill["id"], today)
        if state.status == "Refused" or (
            status and status != state.status and not (status == "Overdue" and state.overdue)
        ):
            continue
        due = date.fromisoformat(bill["due_date"])
        totals["owed"] += state.balance
        if state.overdue:
            totals["overdue"] += state.balance
        elif due <= today + timedelta(days=7):
            totals["due_7_days"] += state.balance
        limit = Decimal(bill["credit_limit"] or 0)
        party = bill["party_id"]
        if party not in owed_by:
            owed_by[party] = books.party_balance(conn, party)
        rows.append(
            dict(bill)
            | {
                "total": state.total,
                "received": state.paid,
                "balance": state.balance,
                "days_overdue": max((today - due).days, 0) if state.balance > 0 else 0,
                "status": state.status,
                "overdue": state.overdue,
                "credit_limit": limit or None,
                "limit_used": f"{q6(owed_by[party] / limit * 100):.0f}%" if limit else "",
                "over_limit": bool(limit and owed_by[party] > limit),
            }
        )
    names = hidden(conn, session, "receivables")
    if "balance" in names:
        totals = {}
    return [without(row, names) for row in rows], totals


def party_ledger(
    conn: sqlite3.Connection, session: Session, party_id: str, start: date | None = None, end: date | None = None
) -> tuple[list[dict[str, Any]], dict[str, Any]]:
    """The statement of one party with a running balance, and its header (PRD §6.5)."""
    session.permissions.require("finance.party_ledger", "view")
    found = conn.execute(
        "SELECT id, entry_date, source_type, source_id, source_no, debit, credit FROM ledger_line_live "
        "WHERE party_id=? AND entry_date<=? ORDER BY entry_date, created_at, source_no, id",
        (party_id, (end or date.max).isoformat()),
    ).fetchall()
    balance = opening = ZERO
    rows: list[dict[str, Any]] = []
    for line in found:
        debit, credit = Decimal(line["debit"]), Decimal(line["credit"])
        balance += debit - credit
        if start and line["entry_date"] < start.isoformat():
            opening = balance
            continue
        rows.append(
            {
                "id": line["id"],
                "source_id": line["source_id"],
                "date": line["entry_date"],
                "type": LEDGER_TYPES.get(line["source_type"], line["source_type"]),
                "reference": line["source_no"],
                "description": _description(conn, line["source_id"]),
                "debit": debit or None,
                "credit": credit or None,
                "balance": abs(balance),
                "dr_cr": "Dr" if balance > 0 else "Cr" if balance < 0 else "",
            }
        )
    party = conn.execute("SELECT credit_limit, credit_days FROM party WHERE id=?", (party_id,)).fetchone()
    limit = Decimal((party and party["credit_limit"]) or 0)
    header = {
        "opening": opening,
        "closing": balance,
        "credit_limit": limit,
        "credit_days": party["credit_days"] if party else 0,
        "available": formulas.available_credit(limit, balance) if limit else None,
        "advance_held": _advance_held(conn, party_id),
    }
    names = hidden(conn, session, "party_ledger")
    if "balance" in names:
        header = {}
    return [without(row, names) for row in rows], header


def _description(conn: sqlite3.Connection, source_id: str) -> str:
    row = conn.execute("SELECT data FROM document WHERE id=?", (source_id,)).fetchone()
    if row is None:
        return ""
    data = json.loads(row[0])
    return str(data.get("entry_reason") or data.get("description") or data.get("notes") or "")


def _advance_held(conn: sqlite3.Connection, party_id: str) -> Decimal:
    """Money paid or received and not yet set against any bill."""
    held = ZERO
    for row in conn.execute(
        "SELECT id, data ->> 'amount' AS amount FROM document_live WHERE party_id=? "
        "AND doc_type IN ('payment', 'receipt', 'debit_note', 'yarn_return')",
        (party_id,),
    ).fetchall():
        if cheque_state(conn, row["id"])[0] in ("Bounced", "Cancelled"):
            continue
        used = conn.execute("SELECT dsum(amount) FROM bill_allocation_live WHERE source_id=?", (row["id"],)).fetchone()
        held += max(Decimal(row["amount"] or 0) - Decimal(used[0] or 0), ZERO)
    return held


def cheques(
    conn: sqlite3.Connection, session: Session, *, status: str = "", today: date | None = None
) -> list[dict[str, Any]]:
    """Cheques given and received, with where each stands (PRD §6.6)."""
    session.permissions.require("finance.cheque_register", "view")
    today = today or date.today()
    out = []
    for row in conn.execute(
        "SELECT d.id, d.doc_type, d.doc_no, d.data, p.party_name FROM document_live AS d "
        "LEFT JOIN party AS p ON p.id = d.party_id WHERE d.doc_type IN ('payment', 'receipt') "
        "AND d.data ->> 'mode'='Cheque' ORDER BY d.data ->> 'cheque_date', d.doc_no"
    ).fetchall():
        data = json.loads(row["data"])
        now, since, entry = cheque_state(conn, row["id"])
        if status and status != now:
            continue
        deposited = ""
        if entry and now in ("Deposited", "Cleared"):
            found = conn.execute(
                "SELECT a.name FROM document AS d JOIN account AS a ON a.id = d.data ->> 'account_id' WHERE d.id=?",
                (entry,),
            ).fetchone()
            deposited = found[0] if found else ""
        on = data.get("cheque_date")
        out.append(
            {
                "id": row["id"],
                "doc_no": row["doc_no"],
                "cheque_no": data.get("cheque_no"),
                "direction": "Received" if row["doc_type"] == "receipt" else "Issued",
                "party_name": row["party_name"],
                "bank": data.get("cheque_bank", ""),
                "amount": Decimal(data.get("amount") or 0),
                "cheque_date": on,
                "status": now,
                "status_date": since,
                "deposited_to": deposited,
                "days_left": (date.fromisoformat(on) - today).days if on and now in ("Pending", "Deposited") else None,
            }
        )
    names = hidden(conn, session, "cheque_register")
    return [without(row, names) for row in out]


def cash_book(
    conn: sqlite3.Connection, session: Session, account_id: str, start: date | None = None, end: date | None = None
) -> tuple[list[dict[str, Any]], dict[str, Decimal]]:
    """One account: every line with its running balance (FIN-13, F-29)."""
    session.permissions.require("finance.cash_bank_book", "view")
    first = start or date(1900, 1, 1)
    balance = expected_cash(conn, account_id, first - timedelta(days=1))
    totals = {"opening": balance, "in": ZERO, "out": ZERO}
    rows = []
    for line in conn.execute(
        "SELECT c.id, c.entry_date, c.source_type, c.source_id, c.source_no, c.money_in, c.money_out, "
        "p.party_name FROM cash_line_live AS c LEFT JOIN party AS p ON p.id = c.party_id "
        "WHERE c.account_id=? AND c.entry_date>=? AND c.entry_date<=? "
        "ORDER BY c.entry_date, c.created_at, c.source_no, c.id",
        (account_id, first.isoformat(), (end or date.max).isoformat()),
    ).fetchall():
        money_in, money_out = Decimal(line["money_in"]), Decimal(line["money_out"])
        balance += money_in - money_out
        totals["in"] += money_in
        totals["out"] += money_out
        rows.append(
            {
                "id": line["id"],
                "source_id": line["source_id"],
                "date": line["entry_date"],
                "source": CASH_SOURCES.get(line["source_type"], line["source_type"]),
                "reference": line["source_no"],
                "party_head": line["party_name"] or _head_or_worker(conn, line["source_id"]),
                "money_in": money_in or None,
                "money_out": money_out or None,
                "balance": balance,
            }
        )
    totals["closing"] = balance
    names = hidden(conn, session, "cash_book")
    if "balance" in names:
        totals = {}
    return [without(row, names) for row in rows], totals


def _head_or_worker(conn: sqlite3.Connection, source_id: str) -> str:
    row = conn.execute(
        "SELECT coalesce(h.name, e.name, '') FROM document AS d "
        "LEFT JOIN expense_head AS h ON h.id = d.data ->> 'head_id' "
        "LEFT JOIN employee AS e ON e.id = d.data ->> 'employee_id' WHERE d.id=?",
        (source_id,),
    ).fetchone()
    return str(row[0]) if row else ""


# -- the Monthly Cost Sheet (PRD §6.9) ---------------------------------------


def _consumed(conn: sqlite3.Connection, place: str, month: str) -> list[sqlite3.Row]:
    """What production, doffing and beam finishing used up from a place in the month, net of reversals."""
    return conn.execute(
        "SELECT beam_id, lot_id, loom_id, -dsum(quantity) AS used FROM stock_movement_live "
        "WHERE place=? AND owner='own' AND substr(move_date, 1, 7)=? "
        "AND source_type IN ('production', 'doffing', 'beam_finished') "
        "AND ((reverses_id IS NULL AND CAST(quantity AS REAL) < 0) "
        "OR (reverses_id IS NOT NULL AND CAST(quantity AS REAL) > 0)) "
        "GROUP BY beam_id, lot_id, loom_id",
        (place, month),
    ).fetchall()


def _lot_rates(conn: sqlite3.Connection) -> dict[str, Decimal | None]:
    return {r["id"]: lot_cost(r) for r in conn.execute("SELECT id, cost_per_lb, rate_per_10 FROM yarn_lot")}


def _beam_info(conn: sqlite3.Connection, rates: dict[str, Decimal | None]) -> dict[str, dict[str, Any]]:
    """Length, tana lbs and its cost per lb, quality and sizing charge of every beam."""
    beams = {r["id"]: dict(r) for r in conn.execute("SELECT * FROM beam")}
    by_doc: dict[str, list[dict[str, Any]]] = {}
    for beam in beams.values():
        by_doc.setdefault(beam["doc_id"], []).append(beam)
    for doc_id, group in by_doc.items():
        row = conn.execute("SELECT data FROM document WHERE id=?", (doc_id,)).fetchone()
        bill = Decimal(json.loads(row[0]).get("bill") or 0) if row else ZERO
        length = sum((Decimal(b["length"]) for b in group), ZERO)
        for beam in group:
            known = [rates.get(x) for x in json.loads(beam["lot_ids"])]
            costs = [c for c in known if c is not None]
            beam["cost_per_lb"] = sum(costs, ZERO) / len(costs) if costs else ZERO
            beam["sizing"] = bill * Decimal(beam["length"]) / length if length else ZERO
    return beams


def cost_sheet(conn: sqlite3.Connection, session: Session, month: str) -> dict[str, Any]:
    """Everything the screen shows for one month (YYYY-MM). Nothing is stored (PD-03: actual movements)."""
    session.permissions.require("finance.cost_sheet", "view")
    rates = _lot_rates(conn)
    beams = _beam_info(conn, rates)
    ppi = {r["id"]: Decimal(r["ppi"] or 0) for r in conn.execute("SELECT id, ppi FROM quality")}
    names = {r["id"]: r["quality_name"] for r in conn.execute("SELECT id, quality_name FROM quality")}

    meters: dict[str, Decimal] = {}  # own doffed meters per quality
    job_meters = ZERO
    for row in conn.execute(
        "SELECT data FROM document_live WHERE doc_type='doffing' AND substr(doc_date, 1, 7)=?", (month,)
    ).fetchall():
        data = json.loads(row[0])
        value = Decimal(data.get("meters") or 0)
        if data.get("owner", "own") == "client":
            job_meters += value
        else:
            meters[data["quality_id"]] = meters.get(data["quality_id"], ZERO) + value
    total_meters = sum(meters.values(), ZERO)

    tana: dict[str, Decimal] = {}  # Rs per quality
    sizing: dict[str, Decimal] = {}
    bana: dict[str, Decimal] = {}
    for used in _consumed(conn, "on_loom", month):
        beam = beams.get(used["beam_id"])
        if not beam or not Decimal(beam["length"]):
            continue
        share = Decimal(used["used"]) / Decimal(beam["length"])
        quality = beam["quality_id"]
        tana[quality] = tana.get(quality, ZERO) + share * Decimal(beam["yarn_lbs"] or 0) * beam["cost_per_lb"]
        sizing[quality] = sizing.get(quality, ZERO) + share * beam["sizing"]
    for used in _consumed(conn, "on_loom_bana", month):
        beam = beams.get(used["beam_id"])
        quality = beam["quality_id"] if beam else ""
        bana[quality] = bana.get(quality, ZERO) + Decimal(used["used"]) * (rates.get(used["lot_id"]) or ZERO)

    weaving = beam_day = salaries = ZERO
    for line in conn.execute(
        "SELECT source_type, kind, amount FROM worker_line_live WHERE substr(entry_date, 1, 7)=? "
        "AND kind IN ('earned', 'adjustment')",
        (month,),
    ).fetchall():
        amount = Decimal(line["amount"])
        if line["source_type"] in ("salary_sheet", "final_settlement"):
            salaries += amount
        elif line["source_type"] in ("beam_loading", "attendance"):
            beam_day += amount
        elif line["source_type"] in (*EARNING_SOURCES, "earning_adjustment"):
            weaving += amount

    heads: dict[str, Decimal] = {}
    for row in conn.execute(
        "SELECT d.data ->> 'amount' AS amount, h.name, h.include_in_cost FROM document_live AS d "
        "JOIN expense_head AS h ON h.id = d.data ->> 'head_id' "
        "WHERE d.doc_type IN ('expense', 'purchase_bill') AND d.data ->> 'for_month'=?",
        (month,),
    ).fetchall():
        if row["include_in_cost"]:
            heads[row["name"]] = heads.get(row["name"], ZERO) + Decimal(row["amount"] or 0)

    lines = [
        ("Tana yarn used", sum(tana.values(), ZERO)),
        ("Bana yarn used", sum(bana.values(), ZERO)),
        ("Sizing", sum(sizing.values(), ZERO)),
        ("Weaving labour (contract)", weaving),
        ("Staff salaries", salaries),
    ]
    if read(conn, "cost_include_beam_day") and beam_day:
        lines.append(("Per-beam and per-day pay", beam_day))
    lines += sorted(heads.items())
    total = sum((amount for _, amount in lines), ZERO)
    per_meter = q6(formulas.cost_per_meter(total, total_meters)) if total_meters else None

    # by quality: yarn and sizing are its own; the rest is shared by meters or picks (OQ-07)
    by_picks = read(conn, "overhead_sharing") == "picks"
    weights = {q: m * ppi.get(q, ZERO) if by_picks else m for q, m in meters.items()}
    weight_total = sum(weights.values(), ZERO)
    overhead = total - sum(tana.values(), ZERO) - sum(bana.values(), ZERO) - sum(sizing.values(), ZERO)
    qualities = []
    for quality, value in meters.items():
        own = tana.get(quality, ZERO) + bana.get(quality, ZERO) + sizing.get(quality, ZERO)
        share = overhead * weights[quality] / weight_total if weight_total else ZERO
        qualities.append((names.get(quality, "?"), value, q6((own + share) / value) if value else None))

    sales, cost_of_goods, by_type = sales_of_month(conn, month)
    other = _other_income(conn, month)
    profit = formulas.profit_estimate(sales, cost_of_goods, other)
    printed, packed = _processing(conn, month)
    locked = conn.execute("SELECT 1 FROM month_lock WHERE month=? AND locked=1", (month,)).fetchone()
    return {
        "month": month,
        "meters": total_meters,
        "job_meters": job_meters,
        "total": total,
        "per_meter": per_meter,
        "lines": [
            {
                "line": name,
                "amount": amount,
                "per_meter": q6(amount / total_meters) if total_meters else None,
                "share": f"{amount / total * 100:.0f}%" if total else "",
            }
            for name, amount in lines
        ],
        "qualities": sorted(qualities),
        "sales": sales,
        "sales_by_type": by_type,
        "cost_of_goods": cost_of_goods,
        "other_income": other,
        "profit": profit,
        "printed": printed,
        "packed": packed,
        "locked": bool(locked),
    }


def sale_lines(conn: sqlite3.Connection, doc_type: str, data: dict[str, Any]) -> list[tuple[str, Decimal, Any]]:
    """(sale type, value, line) of each line of an invoice or a return: after the discount and without tax, so that
    a sale and its return cancel out. A return's value is negative."""
    if doc_type == "sales_return":
        # a return's amounts already have the discount off and the tax on (PD-69)
        found = conn.execute("SELECT data ->> 'tax_pct' FROM document WHERE id=?", (data.get("invoice_id"),)).fetchone()
        factor = -Decimal(100) / (100 + Decimal((found and found[0]) or 0))
    else:
        subtotal = Decimal(data.get("subtotal") or 0)
        factor = (subtotal - Decimal(data.get("discount") or 0)) / subtotal if subtotal else Decimal(1)
    out = []
    for line in data.get("lines") or []:
        # a return line names the sale and the item: its type is the sold item's
        kind = str(line.get("sold_item") or line.get("item", "")).partition("|")[0] or "other"
        out.append((kind, q6(Decimal(line.get("amount") or 0) * factor), line))
    return out


def sales_of_month(conn: sqlite3.Connection, month: str) -> tuple[Decimal, Decimal, dict[str, Decimal]]:
    sales = cost = ZERO
    by_type: dict[str, Decimal] = {}
    for row in conn.execute(
        "SELECT doc_type, data FROM document_live WHERE doc_type IN ('sales_invoice', 'sales_return') "
        "AND substr(doc_date, 1, 7)=?",
        (month,),
    ).fetchall():
        data = json.loads(row["data"])
        cost += (-1 if row["doc_type"] == "sales_return" else 1) * Decimal(data.get("cost_of_goods") or 0)
        for kind, amount, _ in sale_lines(conn, row["doc_type"], data):
            by_type[kind] = by_type.get(kind, ZERO) + amount
            sales += amount
    return sales, cost, by_type


def _other_income(conn: sqlite3.Connection, month: str) -> Decimal:
    total = ZERO
    for row in conn.execute(
        "SELECT total FROM bill_live WHERE direction='receivable' AND substr(bill_date, 1, 7)=? "
        "AND source_type IN ('job_work_delivery', 'waste_sale') "
        "AND id NOT IN (SELECT bill_id FROM bill_void_live)",
        (month,),
    ).fetchall():
        total += Decimal(row[0])
    for row in conn.execute(
        "SELECT data ->> 'total' FROM document_live WHERE doc_type='other_sale' AND substr(doc_date, 1, 7)=?", (month,)
    ).fetchall():
        total += Decimal(row[0] or 0)
    return total


def _processing(conn: sqlite3.Connection, month: str) -> tuple[Decimal | None, Decimal | None]:
    """The month's average cost per unit of printed and of packed lots (F-46)."""
    out = []
    for kind in ("printed", "packed"):
        found = conn.execute(
            "SELECT * FROM processed_lot WHERE kind=? AND owner='own' AND substr(doc_date, 1, 7)=?", (kind, month)
        ).fetchall()
        rows = [{"quantity": r["quantity"], "cost_per_unit": final_cost.lot_cost(conn, dict(r))[0]} for r in found]
        rows = [r for r in rows if r["cost_per_unit"] is not None]
        units = sum((Decimal(r["quantity"]) for r in rows), ZERO)
        value = sum((Decimal(r["quantity"]) * Decimal(r["cost_per_unit"]) for r in rows), ZERO)
        out.append(q6(value / units) if units else None)
    return out[0], out[1]
