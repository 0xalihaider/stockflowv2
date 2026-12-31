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
from stockflow.domain.session import Session
from stockflow.domain.units import POUND, WEIGHT_UNITS, to_lbs
from stockflow.services import books, duplicates
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden, states, without
from stockflow.services.gatepass import Gatepass
from stockflow.services.masters import list_options, lot_no_required
from stockflow.services.ops import advances
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    gatepass_no,
    need,
    need_open_order,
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
            order = need_open_order(conn, order_id)
            if owner != "client" or order["party_id"] != party["id"]:
                raise ValidationError("order_id", "is not this client's order")
        lines = self._lines(ctx, data.get("lines") or [], owner)
        total_lbs = sum((Decimal(x["total_lbs"]) for x in lines), ZERO)
        short_lbs = sum((Decimal(x["short_excess_lbs"]) for x in lines), ZERO)
        bill = sum((Decimal(x["amount"]) for x in lines), ZERO)
        claim_supplier = bool(data.get("claim_supplier"))
        claim = sum(
            (q6(-Decimal(x["short_excess_lbs"]) * Decimal(x["rate_per_10"]) / 10) for x in lines
             if Decimal(x["short_excess_lbs"]) < 0),
            ZERO,
        )  # fmt: skip
        if claim_supplier and claim == 0:
            raise ValidationError("claim_supplier", "there is no short weight of our own yarn to claim")
        claim = claim if claim_supplier else ZERO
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
        invoice = text(data, "invoice_no")
        if invoice:  # BUG-01, SYNC-25: a warning, never a block
            ctx.warnings += [
                f"looks like a repeat: {r['doc_no']} already has invoice {invoice} from this party"
                for r in conn.execute(
                    "SELECT doc_no FROM document WHERE doc_type='bora_entry' AND status<>'cancelled' AND id<>? "
                    "AND json_extract(data, '$.party_id')=? AND lower(trim(json_extract(data, '$.invoice_no')))=?",
                    (ctx.doc_id, party["id"], invoice.strip().lower()),
                )
            ]
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "owner": owner,
            "owner_party_id": owner_party,
            "order_id": order_id,
            "invoice_no": text(data, "invoice_no"),
            "vehicle_no": text(data, "vehicle_no"),
            "driver_name": text(data, "driver_name"),
            "driver_phone": text(data, "driver_phone"),
            "notes": text(data, "notes"),
            "credit_days": credit_days,
            "due_date": due.isoformat(),
            "lines": lines,
            "total_bags": s(sum((Decimal(x["bags"]) for x in lines), ZERO)),
            "total_lbs": s(total_lbs),
            "short_excess_lbs": s(short_lbs),
            "bill_total": s(bill),
            "claim_supplier": claim_supplier,
            "claim_amount": s(claim),
            "paid_now": s(paid),
            "paid_from": account_id if paid > 0 else None,
            "gatepass_no": gatepass_no(ctx, "gatepass_in"),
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
                    advances.apply(p, party["id"], bill_id, keep=claim)
            items = "; ".join(f"{x['count']}s {x['yarn_type']} {x['use']} x {x['bags']} bags" for x in lines)
            if out["gatepass_no"]:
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
        before = {x["id"]: x for x in (ctx.old or {}).get("data", {}).get("lines", [])}
        tolerance = Decimal(read(ctx.conn, "weight_tolerance_pct"))
        for line in raw:
            use = choice(line, "use", USES)
            bags = number(line, "bags", positive=True)
            state = states(ctx.conn, ctx.session, "bora_entry")["lbs_per_bag"]
            unset = state.ruled and not state.editable  # who cannot type it gets the Settings weight
            default = read(ctx.conn, "weight_per_bag_lbs") if unset else None
            unit = choice(line, "weight_unit", tuple(dict(WEIGHT_UNITS)), POUND)
            typed_weights: dict[str, str | None] = {}
            if unit != POUND and line.get("unit_per_bag") not in (None, ""):
                entered = number(line, "unit_per_bag", positive=True)
                per_bag, typed_weights["unit_per_bag"] = to_lbs(entered, unit), s(entered)
            elif unit != POUND and line.get("lbs_per_bag") not in (None, ""):
                raise ValidationError("lbs_per_bag", "required")  # a Pounds figure is never read as another unit
            else:
                per_bag = number(line, "lbs_per_bag", default=default, positive=True)
            bill_lbs = q6(formulas.bora_bill_lbs(bags, per_bag))
            old = before.get(line.get("id"))
            if old and Decimal(old["bags"]) == bags and Decimal(old["lbs_per_bag"]) == per_bag:
                bill_lbs = Decimal(old.get("bill_lbs") or old["total_lbs"])  # a v2 line billed its typed weight
            given = "weighed_lbs" if "weighed_lbs" in line else "total_lbs"
            if unit == POUND:
                weighed = number(line, given, default=bill_lbs, positive=True)
            elif line.get("unit_weighed") in (None, ""):
                weighed = bill_lbs
            else:
                entered = number(line, "unit_weighed", positive=True)
                weighed, typed_weights["unit_weighed"] = to_lbs(entered, unit), s(entered)
            short = formulas.short_excess(weighed, bill_lbs)
            rate = _rate_per_10(line, bill_lbs, per_bag)
            if owner == "own" and rate == 0:
                raise ValidationError("rate_per_10", "our own yarn needs a rate")
            if owner == "client" and rate != 0:
                raise ValidationError("rate_per_10", "job work yarn has no rate")
            saved_type = old.get("yarn_type") if old else None  # an edit keeps a type deactivated since
            yarn_type = choice(line, "yarn_type", tuple(dict(list_options(ctx.conn, "yarn_type", saved_type))))
            typed = text(line, "lot_no")
            if not typed and lot_no_required(ctx.conn, yarn_type):
                raise ValidationError("lot_no", "Lot Number is required for the selected Yarn Type.")
            lot_no = typed or next_lot_no(ctx.conn, use, taken)
            used = ctx.conn.execute("SELECT 1 FROM yarn_lot WHERE lower(lot_no)=lower(?)", (lot_no,)).fetchone()
            if used or lot_no.casefold() in {t.casefold() for t in taken}:
                raise ValidationError("lot_no", f"lot {lot_no} is already used")
            taken.add(lot_no)
            count = number(line, "count", positive=True)
            if abs(short) * 100 > tolerance * bill_lbs:
                word = "short" if short < 0 else "excess"
                ctx.warnings.append(
                    f"lot {lot_no}: weighed {s(weighed)} Pounds against {s(bill_lbs)} billed, "
                    f"{word} {s(abs(short))} Pounds"
                )
            amount = q6(formulas.bora_amount(bill_lbs, rate))
            out.append(
                {
                    "id": line.get("id") or str(uuid.uuid4()),
                    "yarn_type": yarn_type,
                    "count": s(count),
                    "use": use,
                    "lot_no": lot_no,
                    "bags": s(bags),
                    "weight_unit": unit,
                    **typed_weights,
                    "lbs_per_bag": s(per_bag),
                    "bill_lbs": s(bill_lbs),
                    "weighed_lbs": s(weighed),
                    "total_lbs": s(weighed),  # the weight in stock
                    "short_excess_lbs": s(short),
                    "rate_per_10": s(rate),
                    "rate_per_lb": s(rate / 10),
                    "cost_per_lb": s(q6(amount / weighed)),
                    "amount": s(amount),
                    # whether the number was assigned. Always sent: where a type needs a typed number the server
                    # refuses a line without it, which is what a version of the app before this rule sends
                    "lot_no_auto": not typed,
                }
            )
        return out


def _rate_per_10(line: dict[str, Any], bill_lbs: Decimal, per_bag: Decimal) -> Decimal:
    """The price as typed ("rate_from"): per 10 lbs, per bag, or the line amount. Stored per 10 lbs (F-12)."""
    lbs = {"rate_per_10": Decimal(10), "rate_per_bag": per_bag, "amount": bill_lbs}  # what each price buys
    source = line.get("rate_from")
    if source not in lbs:
        source = next((k for k in lbs if line.get(k) not in (None, "")), "rate_per_10")
    return q6(number(line, source, default="0") * 10 / lbs[source])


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
        if mode == "Cheque" and not is_on(conn, "cheques"):
            raise ValidationError("mode", "Cheques are switched off in Feature Control")
        allocations = self._allocations(ctx, party["id"], amount, data.get("allocations"))
        owed = -books.party_balance(conn, party["id"])
        if amount > owed:
            figure = "" if "balance" in hidden(conn, ctx.session, "payables") else f" ({display(max(owed, ZERO))})"
            ctx.warnings.append(f"this is more than the payable{figure}; the rest is an advance")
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

        return Built(out, post, party_id=party["id"], creates=[f"cheque:{ctx.doc_id}"] if mode == "Cheque" else [])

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


def open_bills(
    conn: sqlite3.Connection,
    party_id: str,
    today: date,
    session: Session | None = None,
    *,
    direction: str = "payable",
) -> list[dict[str, Any]]:
    """Unpaid and partly paid bills of a party, oldest first."""
    rows = conn.execute(
        "SELECT id, bill_no, bill_date, due_date FROM bill_live WHERE direction=? AND party_id=? "
        "ORDER BY bill_date, bill_no, id",
        (direction, party_id),
    ).fetchall()
    out = []
    for row in rows:
        state = books.bill_state(conn, row["id"], today)
        if state.balance > 0:
            out.append(dict(row) | {"total": state.total, "paid": state.paid, "balance": state.balance})
    if session is None:  # the posting's own checks need every figure
        return out
    names = hidden(conn, session, "payables" if direction == "payable" else "receivables")
    return [without(row, names) for row in out]
