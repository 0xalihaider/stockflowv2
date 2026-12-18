"""Bora Entry (PRD Part 5 §2.1) and Make Payment (Part 8 §5.2)."""

from __future__ import annotations

import re
import sqlite3
import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display
from stockflow.services import books, duplicates
from stockflow.services.gatepass import Gatepass
from stockflow.services.masters import YARN_TYPES
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops import advances
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    need,
    need_party,
    number,
    q6,
    s,
    text,
)
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

USES = ("Tana", "Bana")
MODES = ("Cash", "Bank transfer", "Cheque", "Online")


def next_lot_no(conn: sqlite3.Connection, use: str, taken: set[str]) -> str:
    """T-031 or B-032: one past the highest ever used, cancelled entries included."""
    prefix = use[0]
    used = [
        r[0]
        for r in conn.execute(
            "SELECT l.value ->> 'lot_no' FROM document AS d, json_each(d.data, '$.lines') AS l "
            "WHERE d.doc_type='bora_entry'"
        )
    ]
    found = [int(m[1]) for n in [*used, *taken] if (m := re.fullmatch(f"{prefix}-([0-9]+)", n or ""))]
    return f"{prefix}-{max(found, default=0) + 1:03d}"


class BoraEntry(DocType):
    name, title, menu, series = "bora_entry", "Bora Entry", "operations.bora_entry", "bora_entry"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        owner = choice(data, "owner", ("own", "client"), "own")
        roles = ("Job Work Client",) if owner == "client" else ("Supplier", "Job Work Client")
        party = need_party(conn, data.get("party_id"), *roles)
        order_id = data.get("order_id") or None
        if order_id:
            order = need(conn, "job_order", order_id, "order_id")
            if owner != "client" or order["party_id"] != party["id"]:
                raise ValidationError("order_id", "is not this client's order")
        lines = self._lines(ctx, data.get("lines") or [], owner)
        total_lbs = sum((Decimal(x["total_lbs"]) for x in lines), ZERO)
        bill = sum((Decimal(x["amount"]) for x in lines), ZERO)
        credit_days = int(number(data, "credit_days", default=party["credit_days"]))
        due = formulas.due_date(ctx.on, credit_days)
        paid = number(data, "paid_now", default="0")
        if paid > bill:
            raise ValidationError("paid_now", f"cannot be more than the bill ({display(bill)})")
        account_id = data.get("paid_from") or None
        if paid > 0:
            need(conn, "account", account_id, "paid_from")
            if read(conn, "paid_now_needs_payment_permission") and not ctx.session.permissions.can(
                "finance.make_payment", "add"
            ):
                raise PermissionDenied("Your role cannot make payments; leave Paid Now empty")
        owner_party = party["id"] if owner == "client" else None
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "owner": owner,
            "owner_party_id": owner_party,
            "order_id": order_id,
            "invoice_no": text(data, "invoice_no"),
            "vehicle_no": text(data, "vehicle_no"),
            "notes": text(data, "notes"),
            "credit_days": credit_days,
            "due_date": due.isoformat(),
            "lines": lines,
            "total_bags": s(sum((Decimal(x["bags"]) for x in lines), ZERO)),
            "total_lbs": s(total_lbs),
            "bill_total": s(bill),
            "paid_now": s(paid),
            "paid_from": account_id if paid > 0 else None,
            "gatepass_no": (ctx.old or {}).get("data", {}).get("gatepass_no")
            or LocalSeries().next(conn, "gatepass_in", ctx.on),
        }

        def post(p: Posting) -> None:
            for line in lines:
                p.movement(
                    "bora",
                    "tana_store" if line["use"] == "Tana" else "bana_store",
                    line["total_lbs"],
                    "lbs",
                    owner=owner,
                    owner_party_id=owner_party,
                    lot_id=line["id"],
                )
            if bill > 0:
                bill_id = p.bill("bora", "payable", party["id"], bill_no=ctx.doc_no, due_date=due, total=bill)
                p.ledger("bora", party["id"], credit=s(bill) or "0")
                if paid == 0:
                    advances.apply(p, party["id"], bill_id)
            items = "; ".join(f"{x['count']}s {x['yarn_type']} {x['use']} x {x['bags']} bags" for x in lines)
            p.gatepass(
                Gatepass(
                    "inward",
                    ctx.on,
                    party_id=party["id"],
                    source_type="bora_entry",
                    source_id=ctx.doc_id,
                    source_no=ctx.doc_no,
                    items=items,
                    quantity=total_lbs,
                    unit="lbs",
                    vehicle_no=out["vehicle_no"],
                ),
                number=out["gatepass_no"],
            )

        return Built(
            out,
            post,
            party_id=party["id"],
            uses=[f"order:{order_id}"] if order_id else [],
            creates=[f"lot:{x['id']}" for x in lines],
        )

    def _lines(self, ctx: Context, raw: list[dict[str, Any]], owner: str) -> list[dict[str, Any]]:
        if not raw:
            raise ValidationError("lines", "add at least one line")
        taken: set[str] = set()
        out = []
        for line in raw:
            use = choice(line, "use", USES)
            bags = number(line, "bags", positive=True)
            per_bag = number(line, "lbs_per_bag", default=read(ctx.conn, "weight_per_bag_lbs"), positive=True)
            total = number(line, "total_lbs", default=formulas.bora_total_lbs(bags, per_bag), positive=True)
            rate = number(line, "rate_per_10", default="0")
            if owner == "own" and rate == 0:
                raise ValidationError("rate_per_10", "our own yarn needs a rate")
            if owner == "client" and rate != 0:
                raise ValidationError("rate_per_10", "job work yarn has no rate")
            lot_no = text(line, "lot_no") or next_lot_no(ctx.conn, use, taken)
            used = ctx.conn.execute("SELECT 1 FROM yarn_lot WHERE lower(lot_no)=lower(?)", (lot_no,)).fetchone()
            if used or lot_no.casefold() in {t.casefold() for t in taken}:
                raise ValidationError("lot_no", f"lot {lot_no} is already used")
            taken.add(lot_no)
            count = number(line, "count", positive=True)
            out.append(
                {
                    "id": line.get("id") or str(uuid.uuid4()),
                    "yarn_type": choice(line, "yarn_type", YARN_TYPES),
                    "count": s(count),
                    "use": use,
                    "lot_no": lot_no,
                    "bags": s(bags),
                    "lbs_per_bag": s(per_bag),
                    "total_lbs": s(total),
                    "rate_per_10": s(rate),
                    "rate_per_lb": s(rate / 10),
                    "amount": s(q6(formulas.bora_amount(total, rate))),
                }
            )
        return out


class Payment(DocType):
    name, title, menu, series = "payment", "Make Payment", "finance.make_payment", "payment"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"))
        amount = number(data, "amount", positive=True)
        account = need(conn, "account", data.get("account_id"), "account_id")
        mode = choice(data, "mode", MODES, "Cash" if account["type"] == "Cash" else "Bank transfer")
        cheque_no = text(data, "cheque_no", required=mode == "Cheque")
        cheque_date = as_date(data.get("cheque_date") or ctx.on, "cheque_date") if mode == "Cheque" else None
        allocations = self._allocations(ctx, party["id"], amount, data.get("allocations"))
        owed = -books.party_balance(conn, party["id"])
        if amount > owed:
            ctx.warnings.append(f"this is more than we owe ({display(max(owed, ZERO))}); the rest is an advance")
        if mode != "Cheque" and books.account_balance(conn, account["id"]) < amount:
            ctx.warnings.append(f"{account['name']} would go below zero")
        ctx.warnings += [
            f"looks like a repeat: {line}"
            for line in duplicates.find(conn, "payment", {"party_id": party["id"], "date": ctx.on, "amount": amount})
        ]
        allocated = sum((a for _, a in allocations), ZERO)
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "amount": s(amount),
            "account_id": account["id"],
            "mode": mode,
            "cheque_no": cheque_no,
            "cheque_date": cheque_date.isoformat() if cheque_date else None,
            "reference": text(data, "reference"),
            "notes": text(data, "notes"),
            "allocations": [{"bill_id": b, "amount": s(a)} for b, a in allocations],
            "allocated": s(allocated),
            "advance": s(amount - allocated),
        }

        def post(p: Posting) -> None:
            p.ledger("payment", party["id"], debit=s(amount) or "0")
            if mode != "Cheque":  # a cheque moves money when it clears (FIN-12)
                p.cash("payment", account["id"], money_out=s(amount) or "0", party_id=party["id"])
            for bill_id, value in allocations:
                p.allocate("payment", bill_id, value)

        return Built(out, post, party_id=party["id"])

    def _allocations(
        self, ctx: Context, party_id: str, amount: Decimal, given: list[dict[str, Any]] | None
    ) -> list[tuple[str, Decimal]]:
        conn = ctx.conn
        if given is None:  # oldest first (FIN-06)
            left, out = amount, []
            for bill in open_bills(conn, party_id, ctx.on):
                take = min(left, bill["balance"])
                if take > 0:
                    out.append((bill["id"], take))
                    left -= take
            return out
        balances = {b["id"]: b["balance"] for b in open_bills(conn, party_id, ctx.on)}
        out = []
        for row in given:
            value = number(row, "amount", default="0")
            if value == 0:
                continue
            bill_id = str(row.get("bill_id"))
            if value > balances.pop(bill_id, ZERO):
                raise ValidationError("allocations", "more than the bill still has to be paid")
            out.append((bill_id, value))
        if sum((a for _, a in out), ZERO) > amount:
            raise ValidationError("allocations", "allocated is more than the amount")
        return out


def open_bills(conn: sqlite3.Connection, party_id: str, today: date) -> list[dict[str, Any]]:
    """Unpaid and partly paid payable bills of a party, oldest first."""
    rows = conn.execute(
        "SELECT id, bill_no, bill_date, due_date FROM bill_live WHERE direction='payable' AND party_id=? "
        "ORDER BY bill_date, bill_no, id",
        (party_id,),
    ).fetchall()
    out = []
    for row in rows:
        state = books.bill_state(conn, row["id"], today)
        if state.balance > 0:
            out.append(dict(row) | {"total": state.total, "paid": state.paid, "balance": state.balance})
    return out
