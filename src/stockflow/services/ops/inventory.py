"""Waste Sale and Stock Adjustment (PRD Part 6 §3.5, §3.6). The server repeats every check (ADR-0003)."""

from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.gatepass import Gatepass
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    choice,
    need,
    need_party,
    number,
    q6,
    s,
    text,
)
from stockflow.services.posting import Posting

WASTE_ORDER = ("sizing", "bana", "beam_ends")  # a sale takes from the first source that has waste (§3.5)
ADJUST_PLACES = ("tana_store", "bana_store", "grey_cloth", "waste")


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
            raise ValidationError("weight", f"more than the waste in stock ({display(in_stock)} lbs)")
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
        place = choice(data, "place", ADJUST_PLACES)
        reason = text(data, "adjust_reason", required=True)
        counted = number(data, "counted")
        keys: dict[str, str] = {}
        owner, owner_party = "own", None
        if place in ("tana_store", "bana_store"):
            lot = need(conn, "yarn_lot", data.get("lot_id"), "lot_id")
            if lot["use"] != ("Tana" if place == "tana_store" else "Bana"):
                raise ValidationError("lot_id", "is not a lot of this store")
            keys, unit = {"lot_id": lot["id"]}, "lbs"
            owner, owner_party = lot["owner"], lot["owner_party_id"]
        elif place == "grey_cloth":
            than = need(conn, "than", data.get("than_id"), "than_id")
            keys = {"than_id": than["id"], "quality_id": than["quality_id"], "grade": than["grade"]}
            unit, owner, owner_party = "m", than["owner"], than["owner_party_id"]
        else:
            keys, unit = {"waste_source": choice(data, "waste_source", WASTE_ORDER)}, "lbs"
        if place == "waste":
            system = sum((g["lbs"] for g in waste_groups(conn, keys["waste_source"])), ZERO)
        else:
            system = books.stock_balance(conn, place, owner=owner, **{k: v for k, v in keys.items() if k != "grade"})
        difference = q6(counted - system)
        if difference == 0:
            raise ValidationError("counted", "is the same as the system quantity; nothing to adjust")
        out = {
            "date": ctx.on.isoformat(),
            "place": place,
            "lot_id": keys.get("lot_id"),
            "than_id": keys.get("than_id"),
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
