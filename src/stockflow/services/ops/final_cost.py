"""Processed-lot cost once the grey months are locked (FIN-55, PRD Part 10 §6.9; F-46).

"Recalculated from final grey cost" is worked out when read, so posted entries are never rewritten (BR-06): a lot has a
final cost when every than it came from is in a locked month (or is opening stock). Until then it keeps the cost
stored by the entry that made it. The server does the same (private.lot_per_m).
"""

from __future__ import annotations

import json
import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.services.ops.base import ZERO, one, q6
from stockflow.services.ops.finance import locked_cost
from stockflow.services.ops.unpack import meters_per_unit


def _data(conn: sqlite3.Connection, doc_id: Any) -> tuple[str, dict[str, Any]]:
    row = conn.execute("SELECT doc_type, data FROM document_live WHERE id=?", (doc_id,)).fetchone()
    return (row[0], json.loads(row[1])) if row else ("", {})


def than_per_m(conn: sqlite3.Connection, than_id: str) -> Decimal | None:
    """The final cost per meter of one than, or None while it is not final."""
    than = one(conn, "SELECT doc_date, meters, cost FROM than WHERE id=?", than_id)
    if than is None:
        return None
    found = locked_cost(conn, str(than["doc_date"]))
    if found is not None:
        return found
    opening = conn.execute(
        "SELECT 1 FROM document_live AS d WHERE d.doc_type='opening_than' AND (d.id=? OR instr(d.data, ?) > 0)",
        (than_id, f'"{than_id}"'),
    ).fetchone()
    return Decimal(than["cost"]) / Decimal(than["meters"]) if opening and than["cost"] else None


def _value(conn: sqlite3.Connection, lines: list[dict[str, Any]], seen: frozenset[str]) -> Decimal | None:
    """Σ final cost of the cloth on these lines ({item_id, meters}); None if any part is not final."""
    total = ZERO
    for line in lines:
        per = item_per_m(conn, str(line["item_id"]), seen)
        if per is None:
            return None
        total += per * Decimal(line["meters"])
    return total


def item_per_m(conn: sqlite3.Connection, item_id: str, seen: frozenset[str] = frozenset()) -> Decimal | None:
    if conn.execute("SELECT 1 FROM than WHERE id=?", (item_id,)).fetchone():
        return than_per_m(conn, item_id)
    lot = one(conn, "SELECT * FROM processed_lot WHERE id=?", item_id)
    if lot is None or item_id in seen:
        return None
    seen = seen | {item_id}
    doc_type, data = _data(conn, lot["doc_id"])
    if doc_type == "process_receipt":
        return _receipt_per_m(conn, data, seen)
    if doc_type == "inhouse_packing":
        cloth = _value(conn, data["lines"], seen)
        out_m = Decimal(data["meters_used"]) + Decimal(data["fents"])
        return None if cloth is None or not out_m else (cloth + Decimal(data.get("material_cost") or 0)) / out_m
    if doc_type == "unpack":
        per = item_per_m(conn, str(data["lot_id"]), seen)
        if per is None or not data.get("repack"):
            return per
        out_m = Decimal(data["pieces"]) * Decimal(data["piece_length_m"]) + Decimal(data["fents"])
        if not out_m:
            return None
        return (per * Decimal(data["meters"]) + Decimal(data.get("material_cost") or 0)) / out_m
    if doc_type == "than_tool":
        sources = json.loads(lot["sources"] or "[]")
        return than_per_m(conn, sources[0]["than_id"]) if sources else None
    if doc_type == "opening_lot" and lot["cost_per_unit"] is not None:
        try:
            return Decimal(lot["cost_per_unit"]) / _unit_meters(conn, lot)
        except ValidationError:  # packed opening stock with no piece length: its cost is known per piece only
            return None
    return None


def _receipt_per_m(conn: sqlite3.Connection, data: dict[str, Any], seen: frozenset[str]) -> Decimal | None:
    """F-46 as the receipt worked it, with the final cost of the cloth sent."""
    _, issue = _data(conn, data["issue_id"])
    cloth = _value(conn, issue.get("lines") or [], seen)
    if cloth is None or not issue.get("meters"):
        return None
    per_sent = cloth / Decimal(issue["meters"])
    receipts = [
        json.loads(r[0])
        for r in conn.execute(
            "SELECT data FROM document_live WHERE doc_type='process_receipt' AND data ->> 'issue_id'=?",
            (data["issue_id"],),
        )
    ]
    closing = [r for r in receipts if r.get("close")]
    mine = receipts if closing else [data]  # a closed issue has one cost for all its lots
    charge_key = "bill" if closing else "charge"
    if any(r.get(charge_key) is None for r in mine):
        return None
    out_m = sum((Decimal(r["good_m"]) + Decimal(r["rejected_m"]) + Decimal(r["fents"]) for r in mine), ZERO)
    used = out_m + sum((Decimal(r.get("loss") or 0) for r in mine), ZERO)
    charges = sum((Decimal(r[charge_key]) for r in mine), ZERO)
    claim = sum((Decimal(r.get("claim_amount") or 0) for r in mine), ZERO)
    return (per_sent * used + charges - claim) / out_m if out_m else None


def _unit_meters(conn: sqlite3.Connection, lot: dict[str, Any]) -> Decimal:
    return Decimal(1) if lot["kind"] == "fent" or lot["unit"] == "m" else meters_per_unit(conn, lot)


def lot_cost(conn: sqlite3.Connection, lot: dict[str, Any]) -> tuple[Decimal | None, bool]:
    """(cost per unit, is it final) of a processed lot."""
    if _data(conn, lot.get("doc_id"))[0] == "opening_lot" and lot.get("cost_per_unit") not in (None, ""):
        return Decimal(lot["cost_per_unit"]), True  # typed per unit
    per = item_per_m(conn, lot["id"])
    if per is not None:
        return q6(per * _unit_meters(conn, lot)), True
    stored = lot.get("cost_per_unit")
    return (None if stored in (None, "") else Decimal(stored)), False
