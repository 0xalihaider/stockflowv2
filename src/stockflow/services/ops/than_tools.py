"""Than Tools and Yarn Use Change (PRD Part 8 §4.6, §4.7; BR-45, BR-46, INV-16, FIN-64).

Regrade moves a than's meters to another grade, Split cuts it into new thans, Mark as Fent makes a fent lot; the
`than` and `processed_lot` views (0054) read these entries. Keep in step with private.doc_than_tool and
private.doc_use_change.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import replace
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.feature_service import is_on
from stockflow.services.ops import earnings
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    document_data,
    need,
    number,
    one,
    q6,
    s,
    text,
)
from stockflow.services.posting import Posting

TOOLS = ("regrade", "split", "fent")
STORE = {"Tana": "tana_store", "Bana": "bana_store"}
_KEPT = ("loom_id", "load_id", "beam_id", "quality_id", "owner", "owner_party_id", "tana_lot_id", "bana_lot_ids",
         "prev_beam_id")  # fmt: skip


def used_as(conn: sqlite3.Connection, lot: dict[str, Any], use: str) -> bool:
    """Whether a lot may be taken from that store: bought for it, or moved there by a use change."""
    if lot["use"] == use:
        return True
    sql = "SELECT 1 FROM document_live WHERE doc_type='use_change' AND data ->> 'lot_id'=? AND data ->> 'to_use'=?"
    return conn.execute(sql, (lot["id"], use)).fetchone() is not None


class ThanTool(DocType):
    name, title, menu, series = "than_tool", "Than Tools", "inventory.than_tools", "than_tool"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        tool = choice(data, "tool", TOOLS, "regrade")
        than = one(conn, "SELECT * FROM than WHERE id=?", str(data.get("than_id") or ""))
        if than is None:
            raise ValidationError("than_id", "choose a than")
        if as_date(than["doc_date"]) > ctx.on:
            raise ValidationError("date", f"is before {than['than_no']} was made")
        have = books.stock_balance(conn, "grey_cloth", than_id=than["id"], owner=than["owner"])
        if have <= 0:
            raise ValidationError("than_id", f"{than['than_no']} is not in stock")
        reason = text(data, "tool_reason", required=True)
        pieces: list[dict[str, Any]] = []
        lots: list[dict[str, Any]] = []
        new_grade, cut = than["grade"], ZERO
        cost = None if than.get("cost") is None else Decimal(than["cost"])
        per_m = None if cost is None else cost / Decimal(than["meters"])
        if tool == "regrade":
            new_grade = text(data, "new_grade", required=True)
            if new_grade == than["grade"]:
                raise ValidationError("new_grade", "is the grade it already has")
        elif tool == "split":
            cut = number(data, "cut_loss", default="0")
            sizes = [number(row, "meters", positive=True) for row in data.get("pieces") or []]
            if len(sizes) < 2:
                raise ValidationError("pieces", "a split makes two or more pieces")
            if sum(sizes, ZERO) + cut != have:
                raise ValidationError(
                    "pieces", f"pieces and cut loss must add up to {display(have)} m"
                )  # fmt: skip
            kept = data.get("pieces")
            old = (ctx.old or {}).get("data", {}).get("pieces") or []
            row = conn.execute("SELECT data FROM document WHERE id=?", (than["id"],)).fetchone()
            source = json.loads(row[0]) if row else than
            for index, size in enumerate(sizes):
                before = old[index] if index < len(old) else {}
                given = (kept or [])[index]
                piece = {k: source.get(k, than.get(k)) for k in _KEPT}
                pieces.append(
                    piece
                    | {
                        "id": given.get("id") or before.get("id") or str(uuid.uuid4()),
                        "than_no": f"{than['than_no']}-{index + 1}",
                        "doc_date": than["doc_date"],
                        "meters": s(size),
                        "grade": than["grade"],
                        "cost": s(None if per_m is None else q6(per_m * size)),
                    }
                )
        else:
            given = (data.get("lots") or (ctx.old or {}).get("data", {}).get("lots") or [{}])[0]
            lots = [
                {
                    "id": given.get("id") or str(uuid.uuid4()),
                    "lot_no": given.get("lot_no") or f"{than['than_no']}-F",
                    "kind": "fent",
                    "quality_id": than["quality_id"],
                    "design_id": None,
                    "colour_way": "",
                    "grade": "Fent",
                    "owner": than["owner"],
                    "owner_party_id": than["owner_party_id"],
                    "order_id": None,
                    "quantity": s(have),
                    "unit": "m",
                    "cost_per_unit": s(None if per_m is None else q6(per_m)),
                    "sources": [{"than_id": than["id"], "meters": s(have)}],
                }
            ]
        paying = tool == "regrade" and is_on(conn, "contract_pay") and earnings.sees_pay(conn, ctx.session)
        wanted = _regrade_pay(ctx, than, new_grade) if paying else []
        out = {
            "date": ctx.on.isoformat(),
            "tool": tool,
            "than_id": than["id"],
            "than_no": than["than_no"],
            "meters": s(have),
            "old_grade": than["grade"],
            "new_grade": new_grade if tool == "regrade" else None,
            "cut_loss": s(cut),
            "pieces": pieces,
            "lots": lots,
            "tool_reason": reason,
        }

        def post(p: Posting) -> None:
            who = {"owner": than["owner"], "owner_party_id": than["owner_party_id"]}
            source_type = {"regrade": "regrade", "split": "split", "fent": "regrade"}[tool]
            cloth = {"than_id": than["id"], "quality_id": than["quality_id"]}
            p.movement(source_type, "grey_cloth", -have, "m", grade=than["grade"], **cloth, **who)
            if tool == "regrade":
                p.movement(source_type, "grey_cloth", have, "m", grade=new_grade, **cloth, **who)
            for piece in pieces:
                p.movement(
                    source_type, "grey_cloth", piece["meters"], "m", than_id=piece["id"],
                    quality_id=than["quality_id"], grade=piece["grade"], **who,
                )  # fmt: skip
            for lot in lots:
                p.movement(
                    source_type, "fents", lot["quantity"], "m", fent_lot_id=lot["id"],
                    quality_id=lot["quality_id"], grade=lot["grade"], **who,
                )  # fmt: skip
            if paying:
                earnings.settle(p, "than_tool", wanted)

        creates = [*(f"than:{x['id']}" for x in pieces), *(f"flot:{x['id']}" for x in lots)]
        return Built(out, post, uses=[f"than:{than['id']}"], creates=creates)


def _regrade_pay(ctx: Context, than: dict[str, Any], new_grade: str) -> list[earnings.Earning]:
    """FIN-64: the difference the new grade's rate makes, per worker, worked at the doffing date's rates."""
    doffed = document_data(ctx.conn, than["id"])
    shares = {x["employee_id"]: Decimal(x["pct"]) for x in doffed.get("shares") or []}
    if not shares:  # a split piece has no shares of its own: nothing to adjust
        return []
    meters = Decimal(doffed.get("pay_meters") or doffed["meters"])
    loom = one(ctx.conn, "SELECT loom_type FROM loom WHERE id=?", than["loom_id"])
    on = replace(ctx, on=as_date(than["doc_date"]))
    totals: dict[str, Decimal] = {}
    for grade, sign in ((than["grade"], -1), (new_grade, 1)):
        found = earnings.doffing_earnings(
            on, shares, Decimal(100), meters, quality_id=than["quality_id"], grade=grade,
            loom_type=loom["loom_type"] if loom else None,
        )  # fmt: skip
        for line in found:
            totals[line.employee_id] = totals.get(line.employee_id, ZERO) + sign * line.amount
    return [earnings.Earning(w, v, ZERO, ZERO) for w, v in totals.items() if v]


class UseChange(DocType):
    name, title, menu, series = "use_change", "Yarn Use Change", "inventory.yarn_use_change", "yarn_use_change"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        lot = need(conn, "yarn_lot", data.get("lot_id"), "lot_id")
        to_use = choice(data, "to_use", tuple(STORE), "Tana")
        from_use = "Bana" if to_use == "Tana" else "Tana"
        reason = text(data, "change_reason", required=True)
        lbs = number(data, "lbs", positive=True)
        have = books.stock_balance(conn, STORE[from_use], lot_id=lot["id"], owner=lot["owner"])
        if lbs > have:
            raise ValidationError("lbs", f"only {display(have)} Pounds of this lot are in the {from_use} store")
        out = {
            "date": ctx.on.isoformat(),
            "lot_id": lot["id"],
            "from_use": from_use,
            "to_use": to_use,
            "lbs": s(lbs),
            "change_reason": reason,
        }

        def post(p: Posting) -> None:
            who = {"owner": lot["owner"], "owner_party_id": lot["owner_party_id"]}
            p.movement("use_change", STORE[from_use], -lbs, "lbs", lot_id=lot["id"], **who)
            p.movement("use_change", STORE[to_use], lbs, "lbs", lot_id=lot["id"], **who)

        return Built(out, post, creates=[f"use:{ctx.doc_id}"])
