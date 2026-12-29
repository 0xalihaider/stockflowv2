"""Cloth Stock (PRD Part 8 §4.4; BR-05, INV-R5, INV-R8): printed, packed and fent stock, and Where-Is.

Grey cloth keeps its two views in stock.py. Read only: every figure is a sum of live movements. An item is one row in
the one place its meters are, and client cloth is its own row, never part of an own total (CC-22).
"""

from __future__ import annotations

import sqlite3
from datetime import date
from typing import Any

from stockflow.domain.session import Session
from stockflow.services.inventory.filters import StockFilter
from stockflow.services.inventory.stock import NONE, ZERO, _dec, _names, _owner_name, _shown

SCREEN = "grey_cloth_stock"
# stage -> (place, movement column of the item)
STAGES = {"printed": ("printed", "printed_lot_id"), "packed": ("packed", "packed_lot_id"),
          "fents": ("fents", "fent_lot_id")}  # fmt: skip
_ITEM = "coalesce(m.than_id, m.printed_lot_id, m.packed_lot_id, m.fent_lot_id)"


def _require(session: Session) -> None:
    session.permissions.require("inventory.grey_cloth_stock", "view")


def _balances(conn: sqlite3.Connection, f: StockFilter) -> list[sqlite3.Row]:
    """One row per (item, place, input stage, quality, grade, owner, unit) with something in it."""
    where, args = f.movement_sql()
    sql = (
        f"SELECT {_ITEM} AS item, m.place, m.input_stage, m.quality_id, m.grade, m.owner, m.owner_party_id, "  # noqa: S608
        "m.unit, dsum(m.quantity) AS total FROM stock_movement_live AS m "
        "WHERE m.place IN ('grey_cloth', 'at_processor', 'printed', 'packed', 'fents', 'sold_awaiting_dispatch') "
        f"{where} GROUP BY item, m.place, m.input_stage, m.quality_id, m.grade, m.owner, m.owner_party_id, m.unit"
    )
    return [r for r in conn.execute(sql, args).fetchall() if _dec(r["total"]) != 0]


def _lots(conn: sqlite3.Connection) -> dict[str, sqlite3.Row]:
    return {r["id"]: r for r in conn.execute("SELECT * FROM processed_lot")}


def by_item(
    conn: sqlite3.Connection, session: Session, stage: str, f: StockFilter = NONE, *, today: date | None = None
) -> list[dict[str, Any]]:
    """One row per lot of the stage, in the place it is."""
    _require(session)
    today = today or date.today()
    place, column = STAGES[stage]
    lots = _lots(conn)
    qualities = _names(conn, "SELECT id, quality_name FROM quality")
    parties = _names(conn, "SELECT id, party_name FROM party")
    designs = _names(conn, "SELECT id, design_no FROM design")
    rows = []
    for r in _balances(conn, f):
        lot = lots.get(r["item"])
        if lot is None:  # a than marked as a fent keeps its than number
            than = conn.execute("SELECT than_no AS lot_no, doc_date FROM than WHERE id=?", (r["item"],)).fetchone()
            if than is None or r["place"] != "fents" or stage != "fents":
                continue
            lot_no, made, design, source = than["lot_no"], than["doc_date"], None, "Than"
        else:
            kind = {"printed": "printed", "packed": "packed", "fents": "fent"}[stage]
            if lot["kind"] != kind:
                continue
            lot_no, made, design, source = lot["lot_no"], lot["doc_date"], lot["design_id"], lot["doc_no"]
        status = {place: "In stock", "at_processor": "At processor",
                  "sold_awaiting_dispatch": "Sold, awaiting dispatch"}.get(r["place"])  # fmt: skip
        if status is None:
            continue
        rows.append(
            {
                "item_id": r["item"],
                "item_no": lot_no,
                "quality": qualities.get(r["quality_id"], ""),
                "design": designs.get(design or "", ""),
                "grade": r["grade"],
                "owner": _owner_name(r["owner"], r["owner_party_id"], parties),
                "quantity": _dec(r["total"]),
                "unit": r["unit"],
                "source": source,
                "made_on": made,
                "days": (today - date.fromisoformat(made)).days,
                "status": status,
            }
        )
    rows.sort(key=lambda x: (x["made_on"], x["item_no"]))
    return _shown(conn, session, SCREEN, rows)


def by_quality(conn: sqlite3.Connection, session: Session, stage: str, f: StockFilter = NONE) -> list[dict[str, Any]]:
    """Totals of the stage by quality, design, grade and owner; value where every lot has a cost."""
    _require(session)
    place, _column = STAGES[stage]
    lots = _lots(conn)
    qualities = _names(conn, "SELECT id, quality_name FROM quality")
    parties = _names(conn, "SELECT id, party_name FROM party")
    designs = _names(conn, "SELECT id, design_no FROM design")
    groups: dict[tuple[Any, ...], dict[str, Any]] = {}
    for r in _balances(conn, f):
        if r["place"] != place:
            continue
        lot = lots.get(r["item"])
        design = lot["design_id"] if lot else None
        key = (r["quality_id"], design, r["grade"], r["owner"], r["owner_party_id"], r["unit"])
        row = groups.setdefault(
            key,
            {
                "quality_id": r["quality_id"],
                "quality": qualities.get(r["quality_id"], ""),
                "design": designs.get(design or "", ""),
                "grade": r["grade"],
                "owner": _owner_name(r["owner"], r["owner_party_id"], parties),
                "lots": 0,
                "quantity": ZERO,
                "unit": r["unit"],
                "value": ZERO,
            },
        )
        total = _dec(r["total"])
        row["lots"] += 1
        row["quantity"] += total
        cost = lot["cost_per_unit"] if lot else None
        row["value"] = None if cost is None or row["value"] is None else row["value"] + total * _dec(cost)
    rows = sorted(groups.values(), key=lambda x: (x["quality"], x["design"], x["grade"], x["owner"]))
    return _shown(conn, session, SCREEN, rows)


def where_is(conn: sqlite3.Connection, session: Session, f: StockFilter = NONE) -> list[dict[str, Any]]:
    """One row per quality and owner, one column per stage (PD-43)."""
    _require(session)
    qualities = _names(conn, "SELECT id, quality_name FROM quality")
    parties = _names(conn, "SELECT id, party_name FROM party")
    groups: dict[tuple[Any, ...], dict[str, Any]] = {}
    for r in _balances(conn, f):
        if r["item"] is None and r["place"] == "sold_awaiting_dispatch":
            continue  # sold waste or yarn waiting for dispatch is not cloth
        row = groups.setdefault(
            (r["quality_id"], r["owner"], r["owner_party_id"]),
            {
                "quality_id": r["quality_id"],
                "quality": qualities.get(r["quality_id"], ""),
                "owner": _owner_name(r["owner"], r["owner_party_id"], parties),
                **{k: ZERO for k in ("grey", "grey_out", "printed", "printed_out", "packed", "fents", "sold")},
            },
        )
        if r["place"] == "at_processor":
            column = "printed_out" if r["input_stage"] == "printed" else "grey_out"
        else:
            column = {"grey_cloth": "grey", "sold_awaiting_dispatch": "sold"}.get(r["place"], r["place"])
        row[column] += _dec(r["total"])
    rows = sorted(groups.values(), key=lambda x: (x["quality"], x["owner"]))
    return _shown(conn, session, SCREEN, rows)
