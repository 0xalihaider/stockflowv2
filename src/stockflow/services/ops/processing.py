"""Processing (PRD Part 7): Send for Processing and the walk back from a processed lot to its thans.

The cloth stays our stock: it moves to the place "At processor". Keep in step with private.doc_process_issue.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, timedelta
from decimal import ROUND_FLOOR, Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.masters import CHARGE_BASES
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    document_data,
    need,
    need_open_order,
    need_party,
    number,
    one,
    q6,
    s,
    text,
)
from stockflow.services.party_service import PROCESSOR_ROLES
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

STAGE_PLACE = {"Grey": "grey_cloth", "Printed": "printed"}
_TOKEN = {"Grey": ("than_id", "than"), "Printed": ("printed_lot_id", "plot")}


def source_thans(conn: sqlite3.Connection, lot_id: str) -> list[str]:
    """The thans a printed, packed or fent lot was made from, through the lots in between (PRD Part 7 §7.0)."""
    found: set[str] = set()
    seen: set[str] = set()
    todo = [lot_id]
    while todo:
        current = todo.pop()
        if current in seen:
            continue
        seen.add(current)
        row = conn.execute("SELECT sources FROM processed_lot WHERE id=?", (current,)).fetchone()
        for source in json.loads(row[0] or "[]") if row else []:
            if source.get("than_id"):
                found.add(source["than_id"])
            todo += [source[k] for k in ("printed_lot_id", "packed_lot_id") if source.get(k)]
    return sorted(found)


def stage_balance(conn: sqlite3.Connection, stage: str, item_id: str, owner: str) -> Decimal:
    key = _TOKEN[stage][0]
    return books.stock_balance(conn, STAGE_PLACE[stage], owner=owner, **{key: item_id})


def _item(conn: sqlite3.Connection, item_id: str) -> tuple[str, dict[str, Any]]:
    """(stage, record) of a than or a printed lot."""
    than = one(conn, "SELECT * FROM than WHERE id=?", item_id)
    if than is not None:
        return "Grey", than
    lot = one(conn, "SELECT * FROM processed_lot WHERE id=? AND kind='printed'", item_id)
    if lot is None:
        raise ValidationError("item_id", "choose a than or a printed lot")
    return "Printed", lot


def _order_of(conn: sqlite3.Connection, stage: str, item: dict[str, Any]) -> str | None:
    """The Job Work Order of client cloth: the lot's own, or that of the beam the than was woven from."""
    if stage == "Printed":
        return item["order_id"]
    row = one(conn, "SELECT order_id FROM beam WHERE id=?", item["beam_id"])
    return row["order_id"] if row else None


class ProcessIssue(DocType):
    name, title, menu = "process_issue", "Send for Processing", "processing.process_issue"
    series = "process_issue"

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        from stockflow.services.ops.receipt import issue_status  # receipt imports this module

        return issue_status(conn, row["id"])

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        kind = need(conn, "process_type", data.get("process_type_id"), "process_type_id")
        party = need_party(conn, data.get("party_id"), *PROCESSOR_ROLES)
        design_id = data.get("design_id") or None
        if design_id and need(conn, "design", design_id, "design_id")["process_type_id"] != kind["id"]:
            raise ValidationError("design_id", "is a design of another process")
        spec_id = data.get("packing_spec_id") or None
        spec = need(conn, "packing_spec", spec_id, "packing_spec_id") if spec_id else None
        lines, uses, owner = self._lines(ctx, data, json.loads(kind["input_stages"]))
        meters = sum((Decimal(x["meters"]) for x in lines), ZERO)
        costs = [x["cost"] for x in lines]
        cost_sent = None if None in costs else sum((Decimal(c) for c in costs), ZERO)
        basis = choice(data, "rate_basis", CHARGE_BASES, kind["charge_basis"])
        rate = self._rate(ctx, data, party["id"], kind["id"], design_id)
        low, high = _expected(rate, basis, meters, Decimal(kind["allowed_loss_pct"] or 0), spec)
        back = data.get("expected_back")
        if back:
            back = as_date(back, "expected_back")
        elif kind["normal_days"] is not None:
            back = ctx.on + timedelta(days=kind["normal_days"])
        if back and back < ctx.on:
            raise ValidationError("expected_back", "is before the date sent")
        self._warn_old(ctx, party["id"])
        out = {
            "date": ctx.on.isoformat(),
            "process_type_id": kind["id"],
            "party_id": party["id"],
            "design_id": design_id,
            "colour_way": text(data, "colour_way"),
            "packing_spec_id": spec_id,
            "owner": owner[0],
            "owner_party_id": owner[1],
            "lines": lines,
            "than_count": sum(x["stage"] == "Grey" for x in lines),
            "lot_count": sum(x["stage"] == "Printed" for x in lines),
            "meters": s(meters),
            "cost_sent": s(cost_sent),
            "rate": s(rate),
            "rate_basis": basis,
            "expected_low": s(low),
            "expected_bill": s(high),
            "expected_back": back.isoformat() if back else None,
            "vehicle_no": text(data, "vehicle_no"),
            "driver_name": text(data, "driver_name"),
            "notes": text(data, "notes"),
        }

        def post(p: Posting) -> None:
            printed = {"design_id": design_id} if design_id else {}
            for line in lines:
                stage = line["stage"]
                quantity = Decimal(line["meters"])
                cloth: dict[str, str] = {
                    _TOKEN[stage][0]: line["item_id"],
                    "quality_id": line["quality_id"],
                    "grade": line["grade"],
                }
                there = cloth | printed | {
                    "processor_party_id": party["id"], "issue_id": ctx.doc_id, "input_stage": stage.lower(),
                }  # fmt: skip
                p.movement(
                    "process_issue", STAGE_PLACE[stage], -quantity, "m", owner=owner[0], owner_party_id=owner[1],
                    **cloth,
                )  # fmt: skip
                p.movement(
                    "process_issue", "at_processor", quantity, "m", owner=owner[0], owner_party_id=owner[1], **there
                )

        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"issue:{ctx.doc_id}"])

    def _lines(
        self, ctx: Context, data: dict[str, Any], stages: list[str]
    ) -> tuple[list[dict[str, Any]], list[str], tuple[str, str | None]]:
        conn = ctx.conn
        lines: list[dict[str, Any]] = []
        uses: list[str] = []
        owners: set[tuple[str, str | None]] = set()
        for row in data.get("lines") or []:
            item_id = str(row.get("item_id") or "")
            if not item_id:
                raise ValidationError("item_id", "choose a than or a printed lot")
            if any(x["item_id"] == item_id for x in lines):
                raise ValidationError("item_id", "is on the list twice")
            stage, item = _item(conn, item_id)
            no = item["than_no" if stage == "Grey" else "lot_no"]
            if stage not in stages:
                raise ValidationError("item_id", f"{no}: this process does not take {stage.lower()} cloth")
            if as_date(item["doc_date"]) > ctx.on:
                raise ValidationError("date", f"is before {no} was made")
            have = stage_balance(conn, stage, item_id, item["owner"])
            if have <= 0:
                raise ValidationError("item_id", f"{no} is not in stock")
            meters = number(row, "meters", default=have, positive=True)
            if meters > have:
                raise ValidationError("meters", f"{no} has only {display(have)} m")
            if stage == "Grey" and meters != have:
                raise ValidationError("meters", f"{no} is sent whole: split the than first (Than Tools)")
            owners.add((item["owner"], item["owner_party_id"]))
            if item["owner"] == "client":  # CC-31
                order_id = _order_of(conn, stage, item)
                if not order_id or not document_data(conn, order_id).get("processing_allowed"):
                    raise ValidationError("item_id", f"{no}: its Job Work Order does not allow processing")
                need_open_order(conn, order_id, "item_id")
                uses.append(f"order:{order_id}")
            cost = item.get("cost") if stage == "Grey" else None
            if stage == "Printed" and item["cost_per_unit"] is not None:
                cost = s(q6(Decimal(item["cost_per_unit"]) * meters))
            lines.append(
                {"item_id": item_id, "item_no": no, "stage": stage, "quality_id": item["quality_id"],
                 "grade": item["grade"], "meters": s(meters), "cost": cost}
            )  # fmt: skip
            uses.append(f"{_TOKEN[stage][1]}:{item_id}")
        if not lines:
            raise ValidationError("lines", "choose the cloth to send")
        if len(owners) > 1:
            raise ValidationError("lines", "one entry sends the cloth of one owner")
        return lines, list(dict.fromkeys(uses)), owners.pop()

    def _rate(
        self, ctx: Context, data: dict[str, Any], party_id: str, kind_id: str, design_id: str | None
    ) -> Decimal | None:
        """Typed, or the party's last rate for this process, or the design's standard rate."""
        if data.get("rate") not in (None, ""):
            return number(data, "rate")
        row = ctx.conn.execute(
            "SELECT data ->> 'rate' FROM document_live WHERE doc_type='process_issue' AND party_id=? "
            "AND data ->> 'process_type_id'=? AND data ->> 'rate' IS NOT NULL AND id <> ? "
            "ORDER BY doc_date DESC, doc_no DESC LIMIT 1",
            (party_id, kind_id, ctx.doc_id),
        ).fetchone()
        if row is None and design_id:
            row = ctx.conn.execute("SELECT standard_rate FROM design WHERE id=?", (design_id,)).fetchone()
        return Decimal(row[0]) if row and row[0] is not None else None

    def _warn_old(self, ctx: Context, party_id: str) -> None:
        days = read(ctx.conn, "processing_alert_days")
        rows = ctx.conn.execute(
            "SELECT d.doc_no, d.doc_date, dsum(m.quantity) AS total FROM stock_movement_live AS m "
            "JOIN document AS d ON d.id = m.issue_id WHERE m.place='at_processor' AND m.processor_party_id=? "
            "AND m.issue_id <> ? GROUP BY m.issue_id ORDER BY d.doc_no",
            (party_id, ctx.doc_id),
        ).fetchall()
        old = [
            r["doc_no"]
            for r in rows
            if Decimal(r["total"]) > 0 and (ctx.on - date.fromisoformat(r["doc_date"])).days > days
        ]
        if old:
            ctx.warnings.append(f"this processor still holds cloth older than {days} days: {', '.join(old)}")


def _expected(
    rate: Decimal | None, basis: str, meters: Decimal, loss_pct: Decimal, spec: dict[str, Any] | None
) -> tuple[Decimal | None, Decimal | None]:
    """The charge to expect, from the allowed loss up to nothing lost. None where it cannot be worked out."""
    if rate is None:
        return None, None
    if basis == "Lump sum":
        return rate, rate
    least = meters * (1 - loss_pct / 100)
    if basis == "Per meter sent":
        return q6(rate * meters), q6(rate * meters)
    if basis == "Per meter received":
        return q6(rate * least), q6(rate * meters)
    if spec is None:  # Per piece
        return None, None
    length = Decimal(spec["piece_length_m"])
    low, high = ((m / length).to_integral_value(ROUND_FLOOR) for m in (least, meters))
    return q6(rate * low), q6(rate * high)
