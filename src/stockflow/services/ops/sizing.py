"""Sizing Input and Sizing Output (PRD Part 5 §2.2, §2.3), and ready beams from a job work client."""

from __future__ import annotations

import sqlite3
import uuid
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books, masters
from stockflow.services.gatepass import Gatepass
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops import advances
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    document_data,
    need,
    need_party,
    number,
    q6,
    s,
    text,
)
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read


def _order(conn: sqlite3.Connection, order_id: str | None, owner: str, owner_party_id: str | None) -> str | None:
    if not order_id:
        return None
    order = need(conn, "job_order", order_id, "order_id")
    if owner != "client" or order["party_id"] != owner_party_id:
        raise ValidationError("order_id", "is not this client's order")
    return order_id


def _old(ctx: Context, key: str) -> Any:
    return (ctx.old or {}).get("data", {}).get(key)


class SizingInput(DocType):
    name, title, menu, series = "sizing_input", "Sizing Input", "operations.sizing_input", "sizing_input"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"), "Sizing Unit")
        lot = need(conn, "yarn_lot", data.get("lot_id"), "lot_id")
        if lot["use"] != "Tana":
            raise ValidationError("lot_id", "only tana yarn is sized")
        bags = number(data, "bags", default="0")
        weight = number(data, "weight", default=bags * Decimal(lot["lbs_per_bag"]), positive=True)
        balance = books.stock_balance(conn, "tana_store", lot_id=lot["id"])
        if weight > balance:
            raise ValidationError("weight", f"more than the lot balance ({display(balance)} lbs)")
        quality = need(conn, "quality", data.get("quality_id"), "quality_id")
        values = masters.quality_values(quality)
        ends = number(data, "ends", default=values["total_ends"], positive=True)
        length = number(data, "beam_length", positive=True)
        beams = number(data, "beams", positive=True)
        if beams != int(beams):
            raise ValidationError("beams", "a whole number")
        basis = choice(data, "rate_basis", ("beam", "lb"), "beam")
        rate = number(data, "rate", default=party["default_rate"] or "0")
        needed = q6(formulas.yarn_in_beam(ends, length, Decimal(lot["count"])) * beams)
        if weight < needed:
            ctx.warnings.append(f"the yarn sent is {display(needed - weight)} lbs short of what is needed")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "lot_id": lot["id"],
            "count": lot["count"],
            "owner": lot["owner"],
            "owner_party_id": lot["owner_party_id"],
            "order_id": _order(conn, data.get("order_id") or lot["order_id"], lot["owner"], lot["owner_party_id"]),
            "bags": s(bags),
            "weight": s(weight),
            "quality_id": quality["id"],
            "ends": s(ends),
            "beam_length": s(length),
            "beams": s(beams),
            "expected_cloth": s(formulas.cloth_from_beam(length, Decimal(quality["tana_crimp_pct"]) / 100)),
            "yarn_needed": s(needed),
            "spare": s(weight - needed),
            "rate": s(rate),
            "rate_basis": basis,
            "expected_bill": s(q6(formulas.expected_sizing_bill(rate, basis, beams=beams, total_lbs=weight))),
            "vehicle_no": text(data, "vehicle_no"),
            "driver_name": text(data, "driver_name"),
            "gatepass_no": _old(ctx, "gatepass_no") or LocalSeries().next(conn, "gatepass_out", ctx.on),
        }

        def post(p: Posting) -> None:
            who = {"owner": lot["owner"], "owner_party_id": lot["owner_party_id"]}
            p.movement("sizing_in", "tana_store", -weight, "lbs", lot_id=lot["id"], **who)
            p.movement(
                "sizing_in",
                "at_sizing",
                weight,
                "lbs",
                lot_id=lot["id"],
                sizing_party_id=party["id"],
                sizing_input_id=ctx.doc_id,
                **who,
            )
            p.gatepass(
                Gatepass(
                    "outward",
                    ctx.on,
                    party_id=party["id"],
                    source_type="sizing_input",
                    source_id=ctx.doc_id,
                    source_no=ctx.doc_no,
                    items=f"Tana yarn lot {lot['lot_no']}",
                    quantity=weight,
                    unit="lbs",
                    vehicle_no=out["vehicle_no"],
                    driver_name=out["driver_name"],
                    returnable=True,
                ),
                number=out["gatepass_no"],
            )

        uses = [f"lot:{lot['id']}"] + ([f"order:{out['order_id']}"] if out["order_id"] else [])
        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"si:{ctx.doc_id}"])


def beam_rows(ctx: Context, raw: list[dict[str, Any]], default_ends: Any, count: Decimal) -> list[dict[str, Any]]:
    taken: set[str] = set()
    out = []
    for row in raw:
        beam_no = text(row, "beam_no", required=True)
        used = ctx.conn.execute("SELECT 1 FROM beam WHERE lower(beam_no)=lower(?)", (beam_no,)).fetchone()
        if used or beam_no.casefold() in taken:
            raise ValidationError("beam_no", f"beam {beam_no} is already used")
        taken.add(beam_no.casefold())
        ends = number(row, "ends", default=default_ends, positive=True)
        length = number(row, "length", positive=True)
        weight = number(row, "weight", default="0")
        yarn = q6(formulas.yarn_in_beam(ends, length, count))
        out.append(
            {
                "id": row.get("id") or str(uuid.uuid4()),
                "beam_no": beam_no,
                "ends": s(ends),
                "length": s(length),
                "weight": s(weight),
                "yarn_lbs": s(yarn),
                "pickup_pct": s(formulas.size_pickup_pct(weight, yarn)) if weight else None,
            }
        )
    return out


class SizingOutput(DocType):
    name, title, menu, series = "sizing_output", "Sizing Output", "operations.sizing_output", "sizing_output"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        order = need(conn, "sizing_order", data.get("input_id"), "input_id")
        if order["status"] == "Closed":
            raise ValidationError("input_id", f"{order['doc_no']} is closed: everything has been received")
        party = need_party(conn, order["party_id"])
        input_data = document_data(conn, order["id"])
        count = Decimal(input_data["count"])
        beams = beam_rows(ctx, data.get("beams_in") or [], order["ends"], count)
        close = bool(data.get("close", True))
        returned = number(data, "returned", default="0")
        if not beams and not close:
            raise ValidationError("beams_in", "add a beam, or close the order")
        earlier = conn.execute(
            "SELECT id, data FROM document_live WHERE doc_type='sizing_output' AND data ->> 'input_id'=? ORDER BY id",
            (order["id"],),
        ).fetchall()
        sent = Decimal(order["weight"])
        in_beams = sum((Decimal(b["yarn_lbs"]) for b in beams), ZERO)
        before = ZERO
        for row in earlier:
            old = document_data(conn, row["id"])
            before += sum((Decimal(b["yarn_lbs"]) for b in old["beams_in"]), ZERO) + Decimal(old["returned"])
        if before + in_beams + returned > sent:
            raise ValidationError("returned", "yarn in beams and returned is more than was sent")
        wastage = sent - before - in_beams - returned if close else ZERO
        wastage_pct = q6(wastage / sent * 100)
        if wastage_pct > Decimal(read(conn, "sizing_wastage_alert_pct")):
            ctx.warnings.append(f"sizing wastage is {display(wastage_pct)}%")
        basis = order["rate_basis"]
        charged = Decimal(len(beams)) if basis == "beam" else in_beams + returned + wastage
        if order["rate"] is None:
            # this PC was sent the order without its rate (PD-39): the server works out the bill when it receives this
            expected = None
            bill = number(data, "bill") if data.get("bill") not in (None, "") else None
        else:
            expected = q6(Decimal(order["rate"]) * charged)
            bill = number(data, "bill", default=expected)
            if bill != expected:
                ctx.warnings.append(f"the bill differs from the expected {display(expected)}")
        due = as_date(data.get("due_date"), "due_date") if data.get("due_date") else None
        due = due or formulas.due_date(ctx.on, party["credit_days"])
        owner, owner_party = order["owner"], order["owner_party_id"]
        out = {
            "date": ctx.on.isoformat(),
            "input_id": order["id"],
            "party_id": party["id"],
            "beams_in": beams,
            "returned": s(returned),
            "close": close,
            "wastage": s(wastage),
            "wastage_pct": s(wastage_pct),
            "expected_bill": s(expected),
            "bill": s(bill),
            "due_date": due.isoformat(),
            "lot_id": order["lot_id"],
            "quality_id": order["quality_id"],
            "count": input_data["count"],
            "owner": owner,
            "owner_party_id": owner_party,
            "order_id": order["order_id"],
            "vehicle_no": text(data, "vehicle_no"),
            "gatepass_no": _old(ctx, "gatepass_no") or LocalSeries().next(conn, "gatepass_in", ctx.on),
        }

        def post(p: Posting) -> None:
            who = {"owner": owner, "owner_party_id": owner_party}
            used = in_beams + returned + wastage
            if used:
                p.movement(
                    "sizing_out",
                    "at_sizing",
                    -used,
                    "lbs",
                    lot_id=order["lot_id"],
                    sizing_party_id=party["id"],
                    sizing_input_id=order["id"],
                    **who,
                )
            for beam in beams:
                p.movement("sizing_out", "beams_ready", 1, "beam", beam_id=beam["id"], **who)
            if returned:
                p.movement("sizing_out", "tana_store", returned, "lbs", lot_id=order["lot_id"], **who)
            if wastage:
                p.movement("sizing_out", "waste", wastage, "lbs", lot_id=order["lot_id"], waste_source="sizing", **who)
            if bill is not None and bill > 0:
                bill_id = p.bill("sizing_out", "payable", party["id"], bill_no=ctx.doc_no, due_date=due, total=bill)
                p.ledger("sizing_bill", party["id"], credit=s(bill) or "0")
                advances.apply(p, party["id"], bill_id)
            p.gatepass(
                Gatepass(
                    "inward",
                    ctx.on,
                    party_id=party["id"],
                    source_type="sizing_output",
                    source_id=ctx.doc_id,
                    source_no=ctx.doc_no,
                    items=", ".join(b["beam_no"] for b in beams) or "Returned yarn",
                    package_count=str(len(beams)),
                    vehicle_no=out["vehicle_no"],
                ),
                number=out["gatepass_no"],
            )

        uses = [f"si:{order['id']}", f"lot:{order['lot_id']}"]
        if close:  # the wastage counts the earlier receipts, so they cannot change under it
            uses += [f"so:{row['id']}" for row in earlier]
        if out["order_id"]:
            uses.append(f"order:{out['order_id']}")
        creates = [f"so:{ctx.doc_id}", *(f"beam:{b['id']}" for b in beams)]
        return Built(out, post, party_id=party["id"], uses=uses, creates=creates)


class ClientBeams(DocType):
    """Ready beams sent by a job work client: their yarn, no sizing bill (PD-15)."""

    name, title, menu, series = "client_beams", "Client Beams", "operations.sizing_output", "sizing_output"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"), "Job Work Client")
        quality = need(conn, "quality", data.get("quality_id"), "quality_id")
        order_id = _order(conn, data.get("order_id"), "client", party["id"])
        beams = beam_rows(
            ctx,
            data.get("beams_in") or [],
            masters.quality_values(quality)["total_ends"],
            Decimal(quality["tana_count"]),
        )
        if not beams:
            raise ValidationError("beams_in", "add a beam")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "quality_id": quality["id"],
            "order_id": order_id,
            "beams_in": beams,
            "count": s(Decimal(quality["tana_count"])),
            "lot_id": None,
            "owner": "client",
            "owner_party_id": party["id"],
            "vehicle_no": text(data, "vehicle_no"),
            "gatepass_no": _old(ctx, "gatepass_no") or LocalSeries().next(conn, "gatepass_in", ctx.on),
        }

        def post(p: Posting) -> None:
            for beam in beams:
                p.movement(
                    "sizing_out", "beams_ready", 1, "beam", owner="client", owner_party_id=party["id"],
                    beam_id=beam["id"],
                )  # fmt: skip
            p.gatepass(
                Gatepass(
                    "inward",
                    ctx.on,
                    party_id=party["id"],
                    source_type="client_beams",
                    source_id=ctx.doc_id,
                    source_no=ctx.doc_no,
                    items=", ".join(b["beam_no"] for b in beams),
                    package_count=str(len(beams)),
                    vehicle_no=out["vehicle_no"],
                ),
                number=out["gatepass_no"],
            )

        uses = [f"order:{order_id}"] if order_id else []
        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"beam:{b['id']}" for b in beams])
