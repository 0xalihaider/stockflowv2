"""In-house Packing (PRD Part 7 §3.3; BR-64, FIN-63, INV-15): printed lots or grey thans packed inside the factory.

One entry takes the cloth, makes a PK- lot, fents and loss, and earns the packers their piece rate. Keep in step
with private.doc_inhouse_packing.
"""

from __future__ import annotations

import sqlite3
import uuid
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services.feature_service import is_on
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops import earnings
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    document_data,
    need,
    need_open_order,
    number,
    q6,
    s,
    text,
)
from stockflow.services.ops.processing import _TOKEN, STAGE_PLACE, _item, _order_of, stage_balance
from stockflow.services.posting import Posting
from stockflow.services.rates import worker_rate


class InhousePacking(DocType):
    name, title, menu = "inhouse_packing", "In-house Packing", "processing.inhouse_packing"
    series = "packing"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        spec_id = data.get("packing_spec_id") or None
        spec = need(conn, "packing_spec", spec_id, "packing_spec_id") if spec_id else None
        length = number(data, "piece_length_m", default=spec["piece_length_m"] if spec else None, positive=True)
        per_pack = number(data, "pieces_per_pack", default=spec["pieces_per_pack"] if spec else 1, positive=True)
        pieces = number(data, "pieces", default="0")
        if pieces != int(pieces) or per_pack != int(per_pack):
            raise ValidationError("pieces", "whole numbers only")
        fents = number(data, "fents", default="0")
        material = number(data, "material_cost", default="0")
        unit, per_unit = self._unit(ctx, data, spec, per_pack)
        units = pieces / per_unit
        if units != int(units):
            raise ValidationError("pieces", f"do not make whole {unit}: {s(per_unit)} pieces each")

        lines, uses, first = self._lines(ctx, data)
        consumed = sum((Decimal(x["meters"]) for x in lines), ZERO)
        packed_m = q6(pieces * length)
        out_m = packed_m + fents
        if out_m == 0:
            raise ValidationError("pieces", "enter the pieces packed or the fents")
        loss = consumed - out_m
        if loss < 0:
            raise ValidationError("pieces", f"the pieces and fents need more than the {display(consumed)} m taken")

        costs = [x["cost"] for x in lines]
        cloth = None if None in costs else sum((Decimal(c) for c in costs), ZERO)
        per_m = None if cloth is None else q6((cloth + material) / out_m)
        packers = self._packers(ctx, data, pieces)

        lots = self._lots(ctx, data, lines, first, (units, unit, per_unit), fents, length, per_m)
        event_pays = is_on(conn, "contract_pay") and earnings.sees_pay(conn, ctx.session)
        wanted = self._earnings(ctx, packers, lines[0]["quality_id"]) if event_pays else []
        out = {
            "date": ctx.on.isoformat(),
            "lines": lines,
            "packing_spec_id": spec_id,
            "piece_length_m": s(length),
            "pieces_per_pack": s(per_pack),
            "pieces": s(pieces),
            "output_unit": unit,
            "pieces_per_unit": s(per_unit),
            "fents": s(fents),
            "meters_used": s(packed_m),
            "meters": s(consumed),
            "loss": s(loss),
            "material_cost": s(material),
            "cloth_cost": s(cloth),
            "cost_per_meter": s(per_m),
            "cost_per_unit": s(None if per_m is None else per_m * length * per_unit),
            "packers": packers,
            "carton_nos": text(data, "carton_nos"),
            "notes": text(data, "notes"),
            "quality_id": lines[0]["quality_id"],
            "owner": first["owner"],
            "owner_party_id": first["owner_party_id"],
            "lots": lots,
        }

        def post(p: Posting) -> None:
            who = {"owner": first["owner"], "owner_party_id": first["owner_party_id"]}
            for line in lines:
                key = _TOKEN[line["stage"]][0]
                cloth_of = {key: line["item_id"], "quality_id": line["quality_id"], "grade": line["grade"]}
                p.movement("inhouse_packing", STAGE_PLACE[line["stage"]], -Decimal(line["meters"]), "m", **who,
                           **cloth_of)  # fmt: skip
            for lot in lots:
                place, key = ("fents", "fent_lot_id") if lot["kind"] == "fent" else ("packed", "packed_lot_id")
                made = {key: lot["id"], "quality_id": lot["quality_id"], "grade": lot["grade"]}
                if lot["design_id"]:
                    made["design_id"] = lot["design_id"]
                p.movement("inhouse_packing", place, lot["quantity"], lot["unit"], **who, **made)
            if event_pays:
                earnings.settle(p, "inhouse_packing", wanted)

        creates = [f"{'flot' if x['kind'] == 'fent' else 'klot'}:{x['id']}" for x in lots]
        return Built(out, post, uses=uses, creates=creates)

    def _unit(
        self, ctx: Context, data: dict[str, Any], spec: dict[str, Any] | None, per_pack: Decimal
    ) -> tuple[str, Decimal]:
        """(unit the lot is counted in, pieces in one). Only pieces while Multi-unit packed goods is off."""
        unit = str(data.get("output_unit") or "pcs")
        if unit == "pcs":
            return unit, Decimal(1)
        if unit not in ("pack", "carton", "bale"):
            raise ValidationError("output_unit", "choose pieces, packs, cartons or bales")
        if not is_on(ctx.conn, "multi_unit_packed"):
            raise ValidationError("output_unit", "Multi-unit packed goods is switched off")
        if unit == "pack":
            return unit, per_pack
        packs = spec["packs_per_carton"] if spec else None
        if not packs:
            raise ValidationError("packing_spec_id", "choose a packing spec that says how many packs a carton holds")
        return unit, per_pack * packs

    def _lines(self, ctx: Context, data: dict[str, Any]) -> tuple[list[dict[str, Any]], list[str], dict[str, Any]]:
        """The cloth taken. One entry packs one quality, owner, design and colour way, so the lot can say which."""
        conn = ctx.conn
        lines: list[dict[str, Any]] = []
        uses: list[str] = []
        kinds: set[tuple[Any, ...]] = set()
        first: dict[str, Any] = {}
        for row in data.get("lines") or []:
            item_id = str(row.get("item_id") or "")
            if not item_id:
                raise ValidationError("item_id", "choose a than or a printed lot")
            if any(x["item_id"] == item_id for x in lines):
                raise ValidationError("item_id", "is on the list twice")
            stage, item = _item(conn, item_id)
            no = item["than_no" if stage == "Grey" else "lot_no"]
            if as_date(item["doc_date"]) > ctx.on:
                raise ValidationError("date", f"is before {no} was made")
            have = stage_balance(conn, stage, item_id, item["owner"])
            if have <= 0:
                raise ValidationError("item_id", f"{no} is not in stock")
            meters = number(row, "meters", default=have, positive=True)
            if meters > have:
                raise ValidationError("meters", f"{no} has only {display(have)} m")
            if stage == "Grey" and meters != have:
                raise ValidationError("meters", f"{no} is packed whole: split the than first (Than Tools)")
            order_id = None
            if item["owner"] == "client":  # CC-31
                order_id = _order_of(conn, stage, item)
                if not order_id or not document_data(conn, order_id).get("processing_allowed"):
                    raise ValidationError("item_id", f"{no}: its Job Work Order does not allow processing")
                need_open_order(conn, order_id, "item_id")
                uses.append(f"order:{order_id}")
            design = item.get("design_id") if stage == "Printed" else None
            colour = (item.get("colour_way") or "") if stage == "Printed" else ""
            kinds.add((item["quality_id"], item["owner"], item["owner_party_id"], order_id, design, colour))
            cost = item.get("cost") if stage == "Grey" else None
            if stage == "Printed" and item["cost_per_unit"] is not None:
                cost = s(q6(Decimal(item["cost_per_unit"]) * meters))
            first = first or {
                "owner": item["owner"], "owner_party_id": item["owner_party_id"], "order_id": order_id,
                "design_id": design, "colour_way": colour,
            }  # fmt: skip
            lines.append(
                {"item_id": item_id, "item_no": no, "stage": stage, "quality_id": item["quality_id"],
                 "grade": item["grade"], "meters": s(meters), "cost": cost}
            )  # fmt: skip
            uses.append(f"{_TOKEN[stage][1]}:{item_id}")
        if not lines:
            raise ValidationError("lines", "choose the cloth to pack")
        if len(kinds) > 1:
            raise ValidationError("lines", "one entry packs one quality, owner, design and colour way")
        return lines, list(dict.fromkeys(uses)), first

    def _packers(self, ctx: Context, data: dict[str, Any], pieces: Decimal) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        for row in data.get("packers") or []:
            worker = need(ctx.conn, "employee", row.get("employee_id"), "packers")["id"]
            if any(x["employee_id"] == worker for x in out):
                raise ValidationError("packers", "a worker is listed twice")
            done = number(row, "pieces", positive=True)
            if done != int(done):
                raise ValidationError("packers", "whole numbers only")
            out.append({"employee_id": worker, "pieces": s(done)})
        total = sum((Decimal(x["pieces"]) for x in out), ZERO)
        if total > pieces:
            raise ValidationError("packers", f"the packers have {s(total)} pieces, only {s(pieces)} were packed")
        if out and total < pieces:
            ctx.warnings.append(f"{s(pieces - total)} pieces are not given to any packer")
        return out

    def _earnings(self, ctx: Context, packers: list[dict[str, Any]], quality_id: str) -> list[earnings.Earning]:
        """FIN-63: pieces x piece rate. A worker with no basis of their own is paid if the card has a piece rate."""
        out = []
        for row in packers:
            worker = earnings.contract_worker(ctx.conn, row["employee_id"], ctx.on)
            if worker is None or worker["basis"] not in (None, "piece"):
                continue
            rate = worker_rate(
                ctx.conn, worker["id"], job=worker["job"], basis="piece", on=ctx.on, quality_id=quality_id
            )
            if rate is None:
                if worker["basis"] == "piece":
                    raise ValidationError(
                        "packers",
                        f"no rate for {worker['name']} ({worker['job']}) on {ctx.on:%d-%m-%Y}: "
                        "add a rate in Contract Rate Card",
                    )
                continue
            done = Decimal(row["pieces"])
            out.append(earnings.Earning(worker["id"], q6(done * rate), done, rate))
        return out

    def _lots(
        self,
        ctx: Context,
        data: dict[str, Any],
        lines: list[dict[str, Any]],
        first: dict[str, Any],
        packed: tuple[Decimal, str, Decimal],
        fents: Decimal,
        length: Decimal,
        per_m: Decimal | None,
    ) -> list[dict[str, Any]]:
        """PK- lot for the pieces, "-F" for the fents. An entry sent again keeps the ids and numbers it had."""
        given = data.get("lots") or (ctx.old or {}).get("data", {}).get("lots") or []
        kept = {x["kind"]: x for x in given}
        base = next((x["lot_no"].removesuffix("-F") for x in kept.values()), "")
        sources = [{_TOKEN[x["stage"]][0]: x["item_id"], "meters": x["meters"]} for x in lines]
        units, unit, per_unit = packed
        out = []
        for kind, quantity, grade, suffix in (("packed", units, "A", ""), ("fent", fents, "Fent", "-F")):
            if not quantity:
                continue
            old = kept.get(kind) or {}
            if old:
                lot_no = old["lot_no"]
            else:
                base = base or LocalSeries().next(ctx.conn, "packed_lot", ctx.on)
                lot_no = base + suffix
            if _taken(ctx.conn, lot_no):
                raise ValidationError("pieces", f"lot {lot_no} is already used")
            cost = None if per_m is None else per_m if kind == "fent" else q6(per_m * length * per_unit)
            out.append(
                {
                    "id": old.get("id") or str(uuid.uuid4()),
                    "lot_no": lot_no,
                    "kind": kind,
                    "quality_id": lines[0]["quality_id"],
                    "design_id": first["design_id"],
                    "colour_way": first["colour_way"],
                    "grade": grade,
                    "owner": first["owner"],
                    "owner_party_id": first["owner_party_id"],
                    "order_id": first["order_id"],
                    "quantity": s(quantity),
                    "unit": "m" if kind == "fent" else unit,
                    "cost_per_unit": s(cost),
                    "sources": sources,
                }
            )  # fmt: skip
        return out


def _taken(conn: sqlite3.Connection, lot_no: str) -> bool:
    return conn.execute("SELECT 1 FROM processed_lot WHERE lower(lot_no)=lower(?)", (lot_no,)).fetchone() is not None
