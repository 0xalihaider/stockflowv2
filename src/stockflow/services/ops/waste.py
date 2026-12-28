"""Waste Disposal (PRD Part 8 §4.5; BR-43, BR-44, INV-13): reuse, give away, write off or return waste.

Sell makes an Other Sale and waits for IV-10. With Waste tracking off every new wastage is written off in the same
save (`write_off_new`). Keep in step with private.doc_waste_disposal and private.write_off_waste.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services.feature_service import is_on
from stockflow.services.ops.base import ZERO, Built, Context, DocType, choice, need, need_party, number, s, text
from stockflow.services.ops.than_tools import used_as
from stockflow.services.posting import Posting

WASTE_TYPES = ("sizing", "bana", "beam_ends", "loom_sweep", "processing_loss", "cloth_cut")
ACTIONS = ("sell", "reuse", "give_away", "write_off", "return_client")
_CLIENT_ACTIONS = ("return_client", "write_off")


def _groups(conn: sqlite3.Connection, source: str, owner: str, party: str | None) -> list[dict[str, Any]]:
    """One owner's waste of one type, a group per (lot, beam), oldest first."""
    rows = conn.execute(
        "SELECT lot_id, beam_id, dsum(quantity) AS lbs, min(move_date) AS first FROM stock_movement_live "
        "WHERE place='waste' AND waste_source=? AND owner=? AND owner_party_id IS ? GROUP BY lot_id, beam_id",
        (source, owner, party),
    ).fetchall()
    found = [dict(r) | {"lbs": Decimal(r["lbs"])} for r in rows if Decimal(r["lbs"]) > 0]
    return sorted(found, key=lambda g: (g["first"], g["lot_id"] or "", g["beam_id"] or ""))


class WasteDisposal(DocType):
    name, title, menu, series = "waste_disposal", "Waste Disposal", "inventory.waste", "waste_disposal"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        source = choice(data, "waste_source", WASTE_TYPES, "bana")
        action = choice(data, "action", ACTIONS, "write_off")
        chosen = str(data.get("owner") or "own")
        owner, owner_party = ("own", None) if chosen == "own" else ("client", chosen)
        if owner == "client" and action not in _CLIENT_ACTIONS:
            raise ValidationError("action", "a client's waste can only be returned or written off")
        if action == "return_client" and owner != "client":
            raise ValidationError("action", "choose whose waste goes back")
        lbs = number(data, "lbs", positive=True)
        reason = text(data, "disposal_reason", required=action in ("give_away", "write_off"))
        party_id = data.get("party_id") or None
        if action == "return_client":
            party_id = owner_party
        receives = action in ("sell", "give_away", "return_client")
        party_id = need_party(conn, party_id)["id"] if receives else None
        rate = number(data, "rate", positive=True) if action == "sell" else None
        lot = None
        if action == "reuse":
            lot = need(conn, "yarn_lot", data.get("reuse_lot_id"), "reuse_lot_id")
            if not used_as(conn, lot, "Bana") or lot["owner"] != "own":
                raise ValidationError("reuse_lot_id", "choose a bana lot of our own")
        groups = _groups(conn, source, owner, owner_party)
        have = sum((g["lbs"] for g in groups), ZERO)
        if lbs > have:
            raise ValidationError("lbs", f"only {display(have)} Pounds of this waste are in stock")
        taken, left = [], lbs
        for group in [] if action == "sell" else groups:  # a sale moves the stock itself
            part = min(left, group["lbs"])
            if part > 0:
                taken.append({"lot_id": group["lot_id"], "beam_id": group["beam_id"], "lbs": s(part)})
                left -= part
        out = {
            "date": ctx.on.isoformat(),
            "waste_source": source,
            "owner": chosen,
            "lbs": s(lbs),
            "action": action,
            "party_id": party_id,
            "reuse_lot_id": lot["id"] if lot else None,
            "disposal_reason": reason,
            "notes": text(data, "notes"),
            "taken": taken,
        }
        if rate is not None:
            out["rate"] = s(rate)

        def post(p: Posting) -> None:
            for group in taken:
                keys = {k: group[k] for k in ("lot_id", "beam_id") if group[k]}
                p.movement(
                    "waste_disposal", "waste", -Decimal(group["lbs"]), "lbs", owner=owner,
                    owner_party_id=owner_party, waste_source=source, **keys,
                )  # fmt: skip
            if lot:
                p.movement("waste_disposal", "bana_store", lbs, "lbs", lot_id=lot["id"])

        return Built(out, post, party_id=party_id)


_OPENINGS = ("opening_yarn", "opening_beams", "opening_than", "opening_lot", "opening_waste")
# the entries that make or take waste on purpose are not written off again
_NOT_AUTOMATIC = ("waste_disposal", "waste_sale", "stock_adjustment", *_OPENINGS, "other_sale", "sales_return")


def write_off_new(p: Posting, doc_type: str) -> None:
    """Waste tracking off (BR-44): what this save added to Waste is written off at once, by the same entry."""
    if doc_type in _NOT_AUTOMATIC or is_on(p.conn, "waste_tracking"):
        return
    keys = ("waste_source", "lot_id", "beam_id", "owner", "owner_party_id")
    rows = p.conn.execute(
        f"SELECT {', '.join(keys)}, dsum(quantity) AS lbs FROM stock_movement WHERE source_id=? "  # noqa: S608
        f"AND client_doc_id=? AND place='waste' "
        f"AND id NOT IN (SELECT id FROM superseded_line) GROUP BY {', '.join(keys)}",
        (p.source_id, p.doc or p.post_id),
    ).fetchall()
    number_ = 0
    for row in sorted(rows, key=lambda r: tuple(r[k] or "" for k in keys)):
        where = " AND ".join(f"{k} IS ?" for k in keys)
        total = p.conn.execute(
            f"SELECT dsum(quantity) FROM stock_movement_live WHERE place='waste' AND {where}",  # noqa: S608
            tuple(row[k] for k in keys),
        ).fetchone()[0]
        added, held = Decimal(row["lbs"]), Decimal(total or 0)
        # take out what was added, never below nothing; put back what a return took from written-off waste
        amount = min(added, held) if added > 0 else min(held, ZERO)
        if amount:
            number_ += 1
            p.write_off(number_, -amount, {k: row[k] for k in keys if row[k] is not None})
