"""Waste Sale and Stock Adjustment (PRD Part 6 §3.5, §3.6). The server repeats every check (ADR-0003)."""

from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.feature_service import is_on
from stockflow.services.gatepass import Gatepass
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops import advances
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    choice,
    document_data,
    need,
    need_party,
    number,
    one,
    q6,
    s,
    text,
)
from stockflow.services.ops.receipt import issue_status
from stockflow.services.ops.sales import dispatch_status
from stockflow.services.ops.than_tools import used_as
from stockflow.services.ops.unpack import meters_per_unit
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

WASTE_ORDER = ("sizing", "bana", "beam_ends")  # a sale takes from the first source that has waste (§3.5)
ADJUST_PLACES = ("tana_store", "bana_store", "grey_cloth", "waste", "printed", "packed", "fents", "at_processor")
_LOT_PLACES = {"printed": ("printed_lot_id", "printed"), "packed": ("packed_lot_id", "packed"),
               "fents": ("fent_lot_id", "fent")}  # fmt: skip


def waste_groups(conn: sqlite3.Connection, source: str | None = None) -> list[dict[str, Any]]:
    """Our own waste in stock, one group per (source, lot, beam), first source and oldest first. A client's waste is
    not ours to sell (INV-04). A sale or a negative adjustment takes from the groups in this order, so no group goes
    below zero (INV-05); the server uses the same order."""
    rows = conn.execute(
        "SELECT waste_source, lot_id, beam_id, dsum(quantity) AS lbs, min(move_date) AS first "
        "FROM stock_movement_live WHERE place='waste' AND owner='own' GROUP BY waste_source, lot_id, beam_id"
    ).fetchall()
    groups = [
        {
            "source": r["waste_source"],
            "lot_id": r["lot_id"],
            "beam_id": r["beam_id"],
            "lbs": Decimal(r["lbs"]),
            "first": r["first"],
        }
        for r in rows
        if (source is None or r["waste_source"] == source) and Decimal(r["lbs"]) > 0
    ]
    rank = {k: n for n, k in enumerate(WASTE_ORDER)}
    return sorted(groups, key=lambda g: (rank[g["source"]], g["first"], g["lot_id"] or "", g["beam_id"] or ""))


def take_waste(groups: list[dict[str, Any]], weight: Decimal) -> list[dict[str, Any]]:
    """Split `weight` over the groups in order; what the groups cannot cover is left out (the caller checks)."""
    out, left = [], weight
    for g in groups:
        take = min(left, g["lbs"])
        if take > 0:
            out.append({"source": g["source"], "lot_id": g["lot_id"], "beam_id": g["beam_id"], "lbs": take})
            left -= take
    return out


def _waste_keys(g: dict[str, Any]) -> dict[str, str]:
    return {k: g[k] for k in ("lot_id", "beam_id") if g[k]} | {"waste_source": g["source"]}


class WasteSale(DocType):
    name, title, menu, series = "waste_sale", "Waste Sale", "inventory.waste", "waste_sale"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"))
        weight = number(data, "weight", positive=True)
        rate = number(data, "rate", positive=True)
        amount = q6(weight * rate)
        groups = waste_groups(conn)
        in_stock = sum((g["lbs"] for g in groups), ZERO)
        if weight > in_stock:
            raise ValidationError("weight", f"more than the waste in stock ({display(in_stock)} Pounds)")
        takes = take_waste(groups, weight)
        credit_days = int(number(data, "credit_days", default=party["credit_days"]))
        due = formulas.due_date(ctx.on, credit_days)
        received = number(data, "received_now", default="0")  # PD-24: Paid Now, optional
        if received > amount:
            raise ValidationError("received_now", f"cannot be more than the sale ({display(amount)})")
        account_id = data.get("received_into") or None
        if received > 0:
            need(conn, "account", account_id, "received_into")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "weight": s(weight),
            "rate": s(rate),
            "amount": s(amount),
            "sources": [
                {"source": g["source"], "lot_id": g["lot_id"], "beam_id": g["beam_id"], "lbs": s(g["lbs"])}
                for g in takes
            ],
            "credit_days": credit_days,
            "due_date": due.isoformat(),
            "received_now": s(received),
            "received_into": account_id if received > 0 else None,
            "vehicle_no": text(data, "vehicle_no"),
            "notes": text(data, "notes"),
            "gatepass_no": (ctx.old or {}).get("data", {}).get("gatepass_no")
            or LocalSeries().next(conn, "gatepass_out", ctx.on),
        }

        def post(p: Posting) -> None:
            for g in takes:
                p.movement("waste_sale", "waste", -g["lbs"], "lbs", **_waste_keys(g))
            bill_id = p.bill("waste_sale", "receivable", party["id"], bill_no=ctx.doc_no, due_date=due, total=amount)
            p.ledger("waste_sale", party["id"], debit=s(amount) or "0")
            if received > 0:
                p.cash("receipt", account_id or "", money_in=s(received) or "0", party_id=party["id"])
                p.ledger("receipt", party["id"], credit=s(received) or "0")
                p.allocate("receipt", bill_id, received)
            p.gatepass(
                Gatepass(
                    "outward",
                    ctx.on,
                    party_id=party["id"],
                    source_type="waste_sale",
                    source_id=ctx.doc_id,
                    source_no=ctx.doc_no,
                    items="Waste",
                    quantity=weight,
                    unit="lbs",
                    vehicle_no=out["vehicle_no"],
                    returnable=False,
                ),
                number=out["gatepass_no"],
            )

        return Built(out, post, party_id=party["id"])


class StockAdjustment(DocType):
    """A counting difference (§3.6): Counted - System is posted as an Adjustment. The Owner only; a reason is needed."""

    name, title, menu, series = "stock_adjustment", "Stock Adjustment", "inventory.stock_adjustment", "stock_adjustment"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        place = choice(data, "place", ADJUST_PLACES, "tana_store")
        reason = text(data, "adjust_reason", required=True)
        counted = number(data, "counted")
        keys: dict[str, str] = {}
        owner, owner_party = "own", None
        if place in ("tana_store", "bana_store"):
            lot = need(conn, "yarn_lot", data.get("lot_id"), "lot_id")
            if not used_as(conn, lot, "Tana" if place == "tana_store" else "Bana"):
                raise ValidationError("lot_id", "is not a lot of this store")
            keys, unit = {"lot_id": lot["id"]}, "lbs"
            owner, owner_party = lot["owner"], lot["owner_party_id"]
        elif place == "grey_cloth":
            than = need(conn, "than", data.get("than_id"), "than_id")
            keys = {"than_id": than["id"], "quality_id": than["quality_id"], "grade": than["grade"]}
            unit, owner, owner_party = "m", than["owner"], than["owner_party_id"]
        elif place in _LOT_PLACES:
            key, kind = _LOT_PLACES[place]
            lot = need(conn, "processed_lot", data.get("processed_lot_id"), "processed_lot_id")
            if lot["kind"] != kind:
                raise ValidationError("processed_lot_id", f"is not a lot of {place}")
            keys = {key: lot["id"], "quality_id": lot["quality_id"], "grade": lot["grade"]}
            unit, owner, owner_party = lot["unit"], lot["owner"], lot["owner_party_id"]
        elif place == "at_processor":  # after agreeing a statement with the processor
            row = conn.execute(
                "SELECT * FROM stock_movement_live WHERE place='at_processor' AND issue_id=? "
                "AND coalesce(than_id, printed_lot_id)=? ORDER BY created_at, id LIMIT 1",
                (data.get("issue_id"), data.get("item_id")),
            ).fetchone()
            if row is None:
                raise ValidationError("item_id", "was not sent on that issue")
            if issue_status(conn, row["issue_id"]) == "Closed":  # INV-R10: a closed issue holds no cloth
                issue = one(conn, "SELECT doc_no FROM document_live WHERE id=?", row["issue_id"])
                raise ValidationError(
                    "issue_id", f"{(issue or {}).get('doc_no')} is closed; cancel the receipt that closed it first"
                )
            key = "than_id" if row["than_id"] else "printed_lot_id"
            keys = {key: row[key], "issue_id": row["issue_id"], "quality_id": row["quality_id"], "grade": row["grade"],
                    "processor_party_id": row["processor_party_id"], "input_stage": row["input_stage"]}  # fmt: skip
            unit, owner, owner_party = "m", row["owner"], row["owner_party_id"]
        else:
            keys, unit = {"waste_source": choice(data, "waste_source", WASTE_ORDER)}, "lbs"
        if place == "waste":
            system = sum((g["lbs"] for g in waste_groups(conn, keys["waste_source"])), ZERO)
        else:
            filters = ("lot_id", "than_id", "printed_lot_id", "packed_lot_id", "fent_lot_id", "issue_id")
            system = books.stock_balance(conn, place, owner=owner, **{k: v for k, v in keys.items() if k in filters})
        difference = q6(counted - system)
        if difference == 0:
            raise ValidationError("counted", "is the same as the system quantity; nothing to adjust")
        before = (ctx.old or {}).get("data", {})
        if before and counted == Decimal(before["counted"]) and difference != Decimal(before["difference"]):
            ctx.warnings.append(  # BUG-02: the counted figure is unchanged but the stock has moved since
                f"the stock has changed since this count: saving changes the difference from "
                f"{display(Decimal(before['difference']))} to {display(difference)}"
            )
        out = {
            "date": ctx.on.isoformat(),
            "place": place,
            "lot_id": keys.get("lot_id"),
            "than_id": keys.get("than_id"),
            "processed_lot_id": keys.get("printed_lot_id") or keys.get("packed_lot_id") or keys.get("fent_lot_id"),
            "issue_id": keys.get("issue_id"),
            "item_id": data.get("item_id") if place == "at_processor" else None,
            "waste_source": keys.get("waste_source"),
            "system": s(system),
            "counted": s(counted),
            "difference": s(difference),
            "adjust_reason": reason,
        }

        def post(p: Posting) -> None:
            if place == "waste" and difference < 0:  # out of the groups, in the order a sale uses
                for g in take_waste(waste_groups(conn, keys["waste_source"]), -difference):
                    p.movement("adjustment", place, -g["lbs"], unit, **_waste_keys(g))
            else:
                p.movement("adjustment", place, difference, unit, owner=owner, owner_party_id=owner_party, **keys)

        return Built(out, post)


def _client_lot(conn: sqlite3.Connection, lot: dict[str, Any], party_id: str, order_id: str) -> dict[str, Any]:
    """One processed lot of the client's cloth, taken whole."""
    if lot["owner"] != "client" or lot["owner_party_id"] != party_id or lot["order_id"] != order_id:
        raise ValidationError("lines", f"{lot['lot_no']} is not cloth of this order")
    place, column, unit = {
        "printed": ("printed", "printed_lot_id", "m"),
        "packed": ("packed", "packed_lot_id", lot["unit"]),
        "fent": ("fents", "fent_lot_id", "m"),
    }[lot["kind"]]
    quantity = books.stock_balance(conn, place, owner="client", **{column: lot["id"]})
    if quantity <= 0:
        raise ValidationError("lines", f"{lot['lot_no']} has no cloth in stock")
    meters = quantity if unit == "m" else q6(quantity * meters_per_unit(conn, lot))
    token = {"printed": "plot", "packed": "klot", "fent": "flot"}[lot["kind"]]
    keys = {column: lot["id"], "quality_id": lot["quality_id"], "grade": lot["grade"]}
    return {"id": lot["id"], "meters": meters, "quantity": quantity, "unit": unit, "place": place,
            "keys": keys, "uses": f"{token}:{lot['id']}"}  # fmt: skip


def _processor_bills(conn: sqlite3.Connection, order_id: str) -> Decimal:
    rows = conn.execute(
        "SELECT data ->> 'bill' FROM document_live AS d WHERE doc_type='process_receipt' AND EXISTS "
        "(SELECT 1 FROM json_each(d.data, '$.lots') AS l WHERE l.value ->> 'order_id' = ?)",
        (order_id,),
    ).fetchall()
    return sum((Decimal(r[0]) for r in rows if r[0]), ZERO)


def _charged(conn: sqlite3.Connection, order_id: str, doc_id: str) -> Decimal:
    rows = conn.execute(
        "SELECT data ->> 'processing_charges' FROM document_live WHERE doc_type='job_work_delivery' "
        "AND data ->> 'order_id' = ? AND id <> ?",
        (order_id, doc_id),
    ).fetchall()
    return sum((Decimal(r[0]) for r in rows if r[0]), ZERO)


class JobWorkDelivery(DocType):
    """Finished cloth goes back to the client and the conversion bill is raised (PRD Part 7 §4.3, F-19, F-21).
    Only the client's own cloth, of the order's quality, whole thans. The order's basis decides the
    amount (PD-70); an order without one uses the pick_rate_unit setting (OQ-02)."""

    name, title, menu, series = "job_work_delivery", "Job Work Delivery", "sales.job_work_delivery", "job_work_delivery"

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        return dispatch_status(conn, row["id"])

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        order = need(conn, "job_order", data.get("order_id"), "order_id")
        if document_data(conn, order["id"])["closed"]:
            raise ValidationError("order_id", "is closed")
        party = need_party(conn, order["party_id"], "Job Work Client")
        quality = need(conn, "quality", order["quality_id"], "order_id")
        rate = Decimal(order["rate"] or 0)
        if rate <= 0:
            raise ValidationError("order_id", "has no conversion rate")
        ppi = Decimal(quality["ppi"])
        basis = document_data(conn, order["id"]).get("rate_basis") or f"pick_{read(conn, 'pick_rate_unit')}"
        lines: list[dict[str, Any]] = []
        seen: set[str] = set()
        meters_total = ZERO
        for raw in data.get("lines") or []:
            lot = one(conn, "SELECT * FROM processed_lot WHERE id=?", str(raw.get("than_id") or ""))
            if lot is not None:  # their cloth we printed or packed for them (CC-35)
                if lot["id"] in seen:
                    raise ValidationError("lines", "the same lot twice")
                seen.add(lot["id"])
                lines.append(_client_lot(conn, lot, party["id"], order["id"]))
                meters_total += lines[-1]["meters"]
                continue
            than = need(conn, "than", raw.get("than_id"), "lines")
            if than["id"] in seen:
                raise ValidationError("lines", "the same than twice")
            seen.add(than["id"])
            if than["owner"] != "client" or than["owner_party_id"] != party["id"]:
                raise ValidationError("lines", f"{than['than_no']} is not this client's cloth")
            if than["quality_id"] != quality["id"]:
                raise ValidationError("lines", f"{than['than_no']} is a different quality from the order")
            meters = books.stock_balance(conn, "grey_cloth", than_id=than["id"], owner="client")
            if meters <= 0:
                raise ValidationError("lines", f"{than['than_no']} has no cloth in stock")
            meters_total += meters
            keys = {"than_id": than["id"], "quality_id": than["quality_id"], "grade": than["grade"]}
            lines.append(
                {"id": than["id"], "meters": meters, "quantity": meters, "unit": "m", "place": "grey_cloth",
                 "keys": keys, "uses": f"than:{than['id']}"}
            )  # fmt: skip
        if not lines:
            raise ValidationError("lines", "add at least one than")
        picks = None
        if basis != "meter":
            picks = formulas.picks(meters_total, ppi, "yard" if basis == "pick_yard" else "meter")
        # printing or packing we did for them (BR-54): blank = the processor bills not yet charged; type the agreed
        # amount (with any margin) to change it
        typed = data.get("processing_charges") not in (None, "")
        unbilled = max(ZERO, _processor_bills(conn, order["id"]) - _charged(conn, order["id"], ctx.doc_id))
        extra = number(data, "processing_charges", default=unbilled)
        amount = q6(formulas.conversion_amount(meters_total, ppi, rate, basis)) + extra
        old = (ctx.old or {}).get("data", {})
        tax_pct = Decimal(old.get("tax_pct") or read(conn, "sales_tax_pct") or 0)  # frozen on the document (P7-21)
        tax = q6(amount * tax_pct / 100)
        amount += tax
        legacy = old.get("gatepass_no")  # a version 2 entry keeps its gatepass
        waits = is_on(conn, "dispatch_gatepass") and not legacy
        credit_days = int(number(data, "credit_days", default=party["credit_days"]))
        due = formulas.due_date(ctx.on, credit_days)
        out = {
            "date": ctx.on.isoformat(),
            "order_id": order["id"],
            "party_id": party["id"],
            "quality_id": quality["id"],
            "lines": [{"than_id": ln["id"], "meters": s(ln["meters"])} for ln in lines],
            "meters": s(meters_total),
            "ppi": s(ppi),
            "picks": s(picks),
            "rate": s(rate),
            "rate_basis": basis,
            "processing_charges": s(extra) if extra or typed else None,
            "amount": s(amount),
            "tax_pct": s(tax_pct) if tax_pct else None,
            "tax": s(tax) if tax else None,
            "credit_days": credit_days,
            "due_date": due.isoformat(),
            "vehicle_no": "" if waits else text(data, "vehicle_no"),
            "notes": text(data, "notes"),
            "gatepass_no": None if waits else legacy or LocalSeries().next(conn, "gatepass_out", ctx.on),
        }

        def post(p: Posting) -> None:
            who = {"owner": "client", "owner_party_id": party["id"]}
            for ln in lines:
                p.movement("delivery", ln["place"], -ln["quantity"], ln["unit"], **who, **ln["keys"])
                if waits:
                    p.movement(
                        "delivery", "sold_awaiting_dispatch", ln["quantity"], ln["unit"], sale_id=ctx.doc_id,
                        **who, **ln["keys"],
                    )  # fmt: skip
            bill_id = p.bill(
                "job_work_delivery", "receivable", party["id"], bill_no=ctx.doc_no, due_date=due, total=amount
            )
            p.ledger("conversion_bill", party["id"], debit=s(amount) or "0")
            advances.apply(p, party["id"], bill_id)
            if not waits:
                p.gatepass(
                    Gatepass(
                        "outward",
                        ctx.on,
                        party_id=party["id"],
                        source_type="job_work_delivery",
                        source_id=ctx.doc_id,
                        source_no=ctx.doc_no,
                        items="Grey cloth",
                        quantity=meters_total,
                        unit="m",
                        vehicle_no=out["vehicle_no"],
                        returnable=False,
                    ),
                    number=out["gatepass_no"],
                )

        uses = [f"order:{order['id']}", *(ln["uses"] for ln in lines)]
        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"sale:{ctx.doc_id}"])
