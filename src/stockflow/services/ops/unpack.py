"""Unpack / Repack (PRD Part 7 §3.4; BR-65, INV-15): packed goods opened back into meters, or packed again.

Meters and cost are preserved: what was spent on packing stays in the cost of the cloth. Re-processing needs no
entry of its own: a B-grade printed lot is sent again on Send for Processing. Keep in step with
private.doc_unpack.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.feature_service import is_on
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops import earnings
from stockflow.services.ops.base import ZERO, Built, Context, DocType, as_date, number, one, q6, s, text
from stockflow.services.ops.packing import InhousePacking, _taken
from stockflow.services.ops.receipt import unit_meters
from stockflow.services.posting import Posting


def meters_per_unit(conn: sqlite3.Connection, lot: dict[str, Any]) -> Decimal:
    """Meters of cloth in one unit of a packed lot, from the entry that made it."""
    row = conn.execute("SELECT data FROM document WHERE id=?", (lot["doc_id"],)).fetchone()
    made = json.loads(row[0]) if row else {}
    if made.get("piece_length_m"):
        return Decimal(made["piece_length_m"]) * Decimal(made.get("pieces_per_unit") or 1)
    spec = one(conn, "SELECT * FROM packing_spec WHERE id=?", made.get("packing_spec_id"))
    return unit_meters(lot["unit"], spec)


def _returned_to_thans(conn: sqlite3.Connection, lot_id: str, doc_id: str) -> dict[str, Decimal]:
    """Meters that earlier unpacking of this lot gave back to each than."""
    out: dict[str, Decimal] = {}
    for row in conn.execute(
        "SELECT data FROM document_live WHERE doc_type='unpack' AND id <> ? AND data ->> 'lot_id' = ?",
        (doc_id, lot_id),
    ):
        for line in json.loads(row[0]).get("returns") or []:
            out[line["than_id"]] = out.get(line["than_id"], ZERO) + Decimal(line["meters"])
    return out


class Unpack(DocType):
    name, title, menu = "unpack", "Unpack / Re-process", "processing.unpack"
    series = "repack"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        lot = one(conn, "SELECT * FROM processed_lot WHERE id=? AND kind='packed'", str(data.get("lot_id") or ""))
        if lot is None:
            raise ValidationError("lot_id", "choose a packed lot")
        if as_date(lot["doc_date"]) > ctx.on:
            raise ValidationError("date", f"is before {lot['lot_no']} was made")
        reason = text(data, "unpack_reason", required=True)
        units = number(data, "units", positive=True)
        if units != int(units):
            raise ValidationError("units", "whole numbers only")
        have = books.stock_balance(conn, "packed", owner=lot["owner"], packed_lot_id=lot["id"])
        if units > have:
            raise ValidationError("units", f"{lot['lot_no']} has only {display(have)} {lot['unit']}")
        per = meters_per_unit(conn, lot)
        meters = q6(units * per)
        unit_cost = None if lot["cost_per_unit"] is None else Decimal(lot["cost_per_unit"])
        cost = None if unit_cost is None else q6(unit_cost * units)
        repack = bool(data.get("repack"))

        length = pieces = fents = material = loss = ZERO
        packers: list[dict[str, Any]] = []
        returns: list[dict[str, Any]] = []
        lots: list[dict[str, Any]] = []
        per_m = None
        packing = InhousePacking()
        if repack:
            length = number(data, "piece_length_m", positive=True)
            pieces = number(data, "pieces", default="0")
            if pieces != int(pieces):
                raise ValidationError("pieces", "whole numbers only")
            fents = number(data, "fents", default="0")
            material = number(data, "material_cost", default="0")
            out_m = q6(pieces * length) + fents
            if out_m == 0:
                raise ValidationError("pieces", "enter the pieces packed or the fents")
            loss = meters - out_m
            if loss < 0:
                raise ValidationError("pieces", f"the pieces and fents need more than the {display(meters)} m opened")
            per_m = None if cost is None else q6((cost + material) / out_m)
            packers = packing._packers(ctx, data, pieces)
            made = (("packed", pieces, "pcs", "A"), ("fent", fents, "m", "Fent"))
            lots = self._lots(ctx, data, lot, made, "packed_lot", meters, per_m, length)
        else:
            per_m = None if cost is None else q6(cost / meters)
            sources = json.loads(lot["sources"] or "[]")
            row = conn.execute("SELECT doc_type FROM document WHERE id=?", (lot["doc_id"],)).fetchone()
            processed = lot["design_id"] or row[0] != "inhouse_packing" or any("than_id" not in x for x in sources)
            if processed:
                lots = self._lots(
                    ctx, data, lot, (("printed", meters, "m", lot["grade"]),), "printed_lot", meters, per_m, length
                )
            else:  # packed straight from grey: the meters go back to the thans they came from
                given_back = _returned_to_thans(conn, lot["id"], ctx.doc_id)
                left = meters
                for source in sources:
                    than_id = source["than_id"]
                    part = min(left, Decimal(source["meters"]) - given_back.get(than_id, ZERO))
                    if part > 0:
                        than = one(conn, "SELECT quality_id, grade FROM than WHERE id=?", than_id)
                        if than is None:
                            raise ValidationError("lot_id", "a than of this lot is no longer there")
                        returns.append({"than_id": than_id, "meters": s(part), **than})
                        left -= part
                if left > 0:
                    raise ValidationError("units", "more meters than the lot took from its thans")

        pays = repack and is_on(conn, "contract_pay") and earnings.sees_pay(conn, ctx.session)
        wanted = packing._earnings(ctx, packers, lot["quality_id"]) if pays else []
        out = {
            "date": ctx.on.isoformat(),
            "lot_id": lot["id"],
            "lot_no": lot["lot_no"],
            "units": s(units),
            "unit": lot["unit"],
            "meters": s(meters),
            "repack": repack,
            "unpack_reason": reason,
            "piece_length_m": s(length) if repack else None,
            "pieces": s(pieces),
            "fents": s(fents),
            "material_cost": s(material),
            "loss": s(loss),
            "cost_per_meter": s(per_m),
            "cost_per_unit": s(None if per_m is None or not repack else per_m * length),
            "packers": packers,
            "notes": text(data, "notes"),
            "quality_id": lot["quality_id"],
            "owner": lot["owner"],
            "owner_party_id": lot["owner_party_id"],
            "returns": returns,
            "lots": lots,
        }

        def post(p: Posting) -> None:
            who = {"owner": lot["owner"], "owner_party_id": lot["owner_party_id"]}
            design = {"design_id": lot["design_id"]} if lot["design_id"] else {}
            opened = {"packed_lot_id": lot["id"], "quality_id": lot["quality_id"], "grade": lot["grade"], **design}
            p.movement("unpack", "packed", -units, lot["unit"], **who, **opened)
            for line in returns:
                p.movement(
                    "unpack", "grey_cloth", line["meters"], "m", than_id=line["than_id"],
                    quality_id=line["quality_id"], grade=line["grade"], **who,
                )  # fmt: skip
            for made_lot in lots:
                place = {"printed": "printed", "packed": "packed", "fent": "fents"}[made_lot["kind"]]
                key = f"{made_lot['kind']}_lot_id"
                p.movement(
                    "unpack", place, made_lot["quantity"], made_lot["unit"], **who, **{key: made_lot["id"]},
                    quality_id=made_lot["quality_id"], grade=made_lot["grade"], **design,
                )  # fmt: skip
            if pays:
                earnings.settle(p, "unpack", wanted)

        tokens = {"printed": "plot", "packed": "klot", "fent": "flot"}
        uses = [f"klot:{lot['id']}", *(f"than:{x['than_id']}" for x in returns)]
        return Built(out, post, uses=uses, creates=[f"{tokens[x['kind']]}:{x['id']}" for x in lots])

    def _lots(
        self,
        ctx: Context,
        data: dict[str, Any],
        source: dict[str, Any],
        made: tuple[tuple[str, Decimal, str, str], ...],
        series: str,
        meters: Decimal,
        per_m: Decimal | None,
        length: Decimal,
    ) -> list[dict[str, Any]]:
        """The new lots. An entry sent again keeps the ids and numbers it had."""
        given = data.get("lots") or (ctx.old or {}).get("data", {}).get("lots") or []
        kept = {x["kind"]: x for x in given}
        base = next((x["lot_no"].removesuffix("-F") for x in kept.values()), "")
        out = []
        for kind, quantity, unit, grade in made:
            if not quantity:
                continue
            old = kept.get(kind) or {}
            if old:
                lot_no = old["lot_no"]
            else:
                base = base or LocalSeries().next(ctx.conn, series, ctx.on)
                lot_no = base + ("-F" if kind == "fent" else "")
            if _taken(ctx.conn, lot_no):
                raise ValidationError("units", f"lot {lot_no} is already used")
            cost = None if per_m is None else q6(per_m * length) if kind == "packed" else per_m
            out.append(
                {
                    "id": old.get("id") or str(uuid.uuid4()),
                    "lot_no": lot_no,
                    "kind": kind,
                    "quality_id": source["quality_id"],
                    "design_id": source["design_id"],
                    "colour_way": source["colour_way"] or "",
                    "grade": grade,
                    "owner": source["owner"],
                    "owner_party_id": source["owner_party_id"],
                    "order_id": source["order_id"],
                    "quantity": s(quantity),
                    "unit": unit,
                    "cost_per_unit": s(cost),
                    "sources": [{"packed_lot_id": source["id"], "meters": s(meters)}],
                }
            )  # fmt: skip
        return out
