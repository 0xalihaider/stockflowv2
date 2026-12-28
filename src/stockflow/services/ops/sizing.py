"""Sizing Input and Sizing Output (PRD Part 5 §2.2, §2.3), and ready beams from a job work client."""

from __future__ import annotations

import sqlite3
import uuid
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books, masters
from stockflow.services.field_service import hidden
from stockflow.services.gatepass import Gatepass
from stockflow.services.inventory.stock import lot_cost
from stockflow.services.ops import advances, weaving_checks
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    document_data,
    gatepass_no,
    need,
    need_open_order,
    need_party,
    number,
    q6,
    s,
    text,
)
from stockflow.services.ops.than_tools import used_as
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read


def _lots(ctx: Context, data: dict[str, Any]) -> list[tuple[dict[str, Any], Decimal, Decimal]]:
    """(lot, bags, lbs) per line. CC-04: several lots, all of one count, yarn type and owner.

    A version 2 entry has one lot in the header instead of lines.
    """
    raw = data.get("lines") or ([data] if data.get("lot_id") else [])
    if not raw:
        raise ValidationError("lot_id", "add a yarn lot")
    out: list[tuple[dict[str, Any], Decimal, Decimal]] = []
    for line in raw:
        lot = need(ctx.conn, "yarn_lot", line.get("lot_id"), "lot_id")
        if not used_as(ctx.conn, lot, "Tana"):
            raise ValidationError("lot_id", "only tana yarn is sized")
        if any(lot["id"] == other["id"] for other, _, _ in out):
            raise ValidationError("lot_id", f"lot {lot['lot_no']} is entered twice")
        first = out[0][0] if out else lot
        same = ("yarn_type", "owner", "owner_party_id")
        if Decimal(lot["count"]) != Decimal(first["count"]) or any(lot[k] != first[k] for k in same):
            raise ValidationError("lot_id", "the lots must have the same count, yarn type and owner")
        bags = number(line, "bags", default="0")
        weight = number(line, "weight", default=bags * Decimal(lot["lbs_per_bag"]), positive=True)
        balance = books.stock_balance(ctx.conn, "tana_store", lot_id=lot["id"])
        if weight > balance:
            raise ValidationError("weight", f"more than the lot balance ({display(balance)} Pounds)")
        out.append((lot, bags, weight))
    return out


def _take(left: dict[str, Decimal], amount: Decimal) -> list[tuple[str, Decimal]]:
    """Take `amount` from the lots at sizing, first line first (PRD gives no split; the last lot takes any rest)."""
    out = []
    for n, (lot_id, have) in enumerate(left.items(), 1):
        part = amount if n == len(left) else min(amount, have)
        if part:
            out.append((lot_id, part))
            left[lot_id] = have - part
            amount -= part
    return out


def _claim(
    conn: sqlite3.Connection, data: dict[str, Any], wasted: list[tuple[str, Decimal]]
) -> tuple[bool, Decimal | None, Decimal]:
    """(ticked, value of the unreturned yarn at its lot cost, amount claimed). CC-06, PD-75: optional.

    The value is None when this PC was not sent the yarn cost (PD-39); then the amount must be typed.
    """
    if not data.get("claim_unreturned"):
        return False, None, ZERO
    if not wasted:
        raise ValidationError("claim_unreturned", "there is no unreturned yarn to claim: close the order with wastage")
    costs = [lot_cost(need(conn, "yarn_lot", lot_id, "input_id")) for lot_id, _ in wasted]
    known = [lbs * cost for (_, lbs), cost in zip(wasted, costs, strict=True) if cost is not None]
    expected = q6(sum(known, ZERO)) if len(known) == len(wasted) else None
    if data.get("claim_amount") in (None, "", "0") and not expected:
        raise ValidationError("claim_amount", "type the amount to claim")
    return True, expected, number(data, "claim_amount", default=expected, positive=True)


def _order(conn: sqlite3.Connection, order_id: str | None, owner: str, owner_party_id: str | None) -> str | None:
    if not order_id:
        return None
    order = need_open_order(conn, order_id)
    if owner != "client" or order["party_id"] != owner_party_id:
        raise ValidationError("order_id", "is not this client's order")
    return order_id


class SizingInput(DocType):
    name, title, menu, series = "sizing_input", "Sizing Input", "operations.sizing_input", "sizing_input"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"), "Sizing Unit")
        lots = _lots(ctx, data)
        lot = lots[0][0]  # count, yarn type and owner are the same on every line
        bags = sum((b for _, b, _ in lots), ZERO)
        weight = sum((w for _, _, w in lots), ZERO)
        orders = {x["order_id"] for x, _, _ in lots if x["order_id"]}
        lot_order = orders.pop() if len(orders) == 1 else None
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
            ctx.warnings.append(f"the yarn sent is {display(needed - weight)} Pounds short of what is needed")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "lot_id": lot["id"],
            "lines": [{"lot_id": x["id"], "bags": s(b), "weight": s(w)} for x, b, w in lots],
            "yarn_type": lot["yarn_type"],
            "count": lot["count"],
            "owner": lot["owner"],
            "owner_party_id": lot["owner_party_id"],
            "order_id": _order(conn, data.get("order_id") or lot_order, lot["owner"], lot["owner_party_id"]),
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
            "gatepass_no": gatepass_no(ctx, "gatepass_out"),
        }

        def post(p: Posting) -> None:
            who = {"owner": lot["owner"], "owner_party_id": lot["owner_party_id"]}
            for x, _, lbs in lots:
                p.movement("sizing_in", "tana_store", -lbs, "lbs", lot_id=x["id"], **who)
                p.movement(
                    "sizing_in",
                    "at_sizing",
                    lbs,
                    "lbs",
                    lot_id=x["id"],
                    sizing_party_id=party["id"],
                    sizing_input_id=ctx.doc_id,
                    **who,
                )
            if out["gatepass_no"]:
                p.gatepass(
                    Gatepass(
                        "outward",
                        ctx.on,
                        party_id=party["id"],
                        source_type="sizing_input",
                        source_id=ctx.doc_id,
                        source_no=ctx.doc_no,
                        items="Tana yarn lot " + ", ".join(x["lot_no"] for x, _, _ in lots),
                        quantity=weight,
                        unit="lbs",
                        vehicle_no=out["vehicle_no"],
                        driver_name=out["driver_name"],
                        returnable=True,
                    ),
                    number=out["gatepass_no"],
                )

        uses = [f"lot:{x['id']}" for x, _, _ in lots] + ([f"order:{out['order_id']}"] if out["order_id"] else [])
        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"si:{ctx.doc_id}"])

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        found = conn.execute("SELECT status FROM sizing_order WHERE id=?", (row["id"],)).fetchone()
        return str(found[0])


def _with_suffix(conn: sqlite3.Connection, beam_no: str, taken: set[str]) -> str:
    """The first number-suffix nobody has (CC-08): two sizing units may send the same beam number."""
    n = 2
    while True:
        name = f"{beam_no}-{n}"
        used = conn.execute("SELECT 1 FROM beam WHERE lower(beam_no)=lower(?)", (name,)).fetchone()
        if not used and name.casefold() not in taken:
            return name
        n += 1


def beam_rows(
    ctx: Context, raw: list[dict[str, Any]], default_ends: Any, count: Decimal, *, per_row_count: bool = False
) -> list[dict[str, Any]]:
    """`per_row_count`: every beam states its own count (Direct Beam Receipt, Part 6 §2.5)."""
    taken: set[str] = set()
    out = []
    for row in raw:
        beam_no = text(row, "beam_no", required=True)
        used = ctx.conn.execute("SELECT 1 FROM beam WHERE lower(beam_no)=lower(?)", (beam_no,)).fetchone()
        if used or beam_no.casefold() in taken:
            free = _with_suffix(ctx.conn, beam_no, taken)
            raise ValidationError("beam_no", f"beam {beam_no} is already used: add a suffix, such as {free}")
        taken.add(beam_no.casefold())
        ends = number(row, "ends", default=default_ends, positive=True)
        length = number(row, "length", positive=True)
        weight = number(row, "weight", default="0")
        own = number(row, "count", default=count, positive=True) if per_row_count else count
        yarn = q6(formulas.yarn_in_beam(ends, length, own))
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
            | ({"count": s(own)} if per_row_count else {})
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
        weaving_checks.sized_beams(ctx, beams, need(conn, "quality", input_data["quality_id"], "input_id"))
        returned = number(data, "returned", default="0")
        earlier = conn.execute(
            "SELECT id, data FROM document_live WHERE doc_type='sizing_output' AND data ->> 'input_id'=? ORDER BY id",
            (order["id"],),
        ).fetchall()
        received = len(beams) + sum(len(document_data(conn, row["id"])["beams_in"]) for row in earlier)
        close = data.get("close")  # not said: closed when every ordered beam is in (BR-24)
        close = received >= Decimal(order["beams"]) if close is None else bool(close)
        if not beams and not close:
            raise ValidationError("beams_in", "add a beam, or close the order")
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
                secret = {"bill", "expected_bill"} & hidden(ctx.conn, ctx.session, "sizing_output")
                said = "amount" if secret else display(expected)
                ctx.warnings.append(f"the bill differs from the expected {said}")
        due = as_date(data.get("due_date"), "due_date") if data.get("due_date") else None
        due = due or formulas.due_date(ctx.on, party["credit_days"])
        lot_ids = [x["lot_id"] for x in input_data.get("lines") or [input_data]]
        owner, owner_party = order["owner"], order["owner_party_id"]
        left = {x: books.stock_balance(conn, "at_sizing", lot_id=x, sizing_input_id=order["id"]) for x in lot_ids}
        used, back, waste = (_take(left, n) for n in (in_beams, returned, wastage))
        claimed, claim_expected, claim = _claim(conn, data, waste)
        age = (ctx.on - date.fromisoformat(order["doc_date"])).days
        if age > read(conn, "sizing_open_alert_days"):
            ctx.warnings.append(f"{order['doc_no']} has been open {age} days")
        out = {
            "date": ctx.on.isoformat(),
            "input_id": order["id"],
            "party_id": party["id"],
            "beams_in": beams,
            "returned": s(returned),
            "close": close,
            "wastage": s(wastage),
            "wastage_pct": s(wastage_pct),
            "claim_unreturned": claimed,
            "claim_expected": s(claim_expected),
            "claim_amount": s(claim),
            "expected_bill": s(expected),
            "bill": s(bill),
            "due_date": due.isoformat(),
            "lot_id": order["lot_id"],
            "lot_ids": lot_ids,
            "quality_id": order["quality_id"],
            "count": input_data["count"],
            "owner": owner,
            "owner_party_id": owner_party,
            "order_id": order["order_id"],
            "vehicle_no": text(data, "vehicle_no"),
            "gatepass_no": gatepass_no(ctx, "gatepass_in"),
        }

        def post(p: Posting) -> None:
            who = {"owner": owner, "owner_party_id": owner_party}
            gone = {x: sum((q for lot_id, q in used + back + waste if lot_id == x), ZERO) for x in lot_ids}
            for lot_id, lbs in gone.items():
                if lbs:
                    p.movement(
                        "sizing_out",
                        "at_sizing",
                        -lbs,
                        "lbs",
                        lot_id=lot_id,
                        sizing_party_id=party["id"],
                        sizing_input_id=order["id"],
                        **who,
                    )
            for beam in beams:
                p.movement("sizing_out", "beams_ready", 1, "beam", beam_id=beam["id"], **who)
            for lot_id, lbs in back:
                p.movement("sizing_out", "tana_store", lbs, "lbs", lot_id=lot_id, **who)
            for lot_id, lbs in waste:
                p.movement("sizing_out", "waste", lbs, "lbs", lot_id=lot_id, waste_source="sizing", **who)
            if bill is not None and bill > 0:
                bill_id = p.bill("sizing_out", "payable", party["id"], bill_no=ctx.doc_no, due_date=due, total=bill)
                p.ledger("sizing_bill", party["id"], credit=s(bill) or "0")
                advances.apply(p, party["id"], bill_id, keep=claim)  # the claim comes off its own bill
            if out["gatepass_no"]:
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

        uses = [f"si:{order['id']}", *(f"lot:{x}" for x in lot_ids)]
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
        weaving_checks.sized_beams(ctx, beams, quality)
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
            "gatepass_no": gatepass_no(ctx, "gatepass_in"),
        }

        def post(p: Posting) -> None:
            for beam in beams:
                p.movement(
                    "sizing_out", "beams_ready", 1, "beam", owner="client", owner_party_id=party["id"],
                    beam_id=beam["id"],
                )  # fmt: skip
            if out["gatepass_no"]:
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
