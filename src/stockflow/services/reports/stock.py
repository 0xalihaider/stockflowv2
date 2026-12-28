"""Stock reports (PRD Part 13 §9.2) and the Gate reports. They read the Inventory queries, so they cannot disagree
with the stock screens (INV-09)."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.services.detail_service import Ref
from stockflow.services.inventory import stock
from stockflow.services.inventory.filters import StockFilter
from stockflow.services.ops import sales
from stockflow.services.ops.base import ZERO
from stockflow.services.ops.finance import latest_cost
from stockflow.services.reports.base import (
    AS_OF,
    MONEY,
    NO_DATE,
    Column,
    Report,
    Request,
    dec,
    dmy,
    doc_ref,
    documents,
    names,
)

_ALL = 1_000_000  # Movement History pages; a report takes the whole range


def _bucket(days: int) -> str:
    return "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+"


def _yarn(r: Request) -> list[dict[str, Any]]:
    found = stock.yarn_stock(r.conn, r.session, StockFilter(date_to=r.end), today=r.end)
    return [
        x | {"ageing": _bucket(x["days"]) if "days" in x else "", "ref": Ref("yarn_lot", x["lot_id"])}
        for x in found
        if x.get("balance", True)  # a hidden balance keeps every lot
    ]


def _beam(r: Request) -> list[dict[str, Any]]:
    made = dict(r.conn.execute("SELECT id, doc_date FROM beam").fetchall())
    rows = []
    for x in stock.beam_stock(r.conn, r.session):
        if x.get("meters_left", True) or x.get("status") == "Ready":
            days = (r.today - date.fromisoformat(made[x["beam_id"]])).days
            rows.append(x | {"days": days, "ref": Ref("beam", x["beam_id"])})
    return rows


def _cloth(r: Request) -> list[dict[str, Any]]:
    """Own and client cloth by stage and quality, from the movements up to the date."""
    qualities, parties = names(r.conn, "quality", "quality_name"), names(r.conn, "party", "party_name")
    costs = dict(r.conn.execute("SELECT id, cost_per_unit FROM processed_lot").fetchall())
    thans = {}
    for t in r.conn.execute("SELECT id, cost, meters, doc_date FROM than").fetchall():
        cost = t["cost"]
        if cost is None:  # provisional until the month is locked (§2.8)
            per_m = latest_cost(r.conn, t["doc_date"])
            cost = None if per_m is None else str(per_m * dec(t["meters"]))
        thans[t["id"]] = (cost, t["meters"])
    sql = (
        "SELECT place, unit, quality_id, grade, owner, owner_party_id, than_id, printed_lot_id, packed_lot_id, "
        "fent_lot_id, dsum(quantity) AS total FROM stock_movement_live "
        "WHERE place IN ('grey_cloth', 'at_processor', 'printed', 'packed', 'fents', 'sold_awaiting_dispatch') "
        "AND move_date <= ? GROUP BY place, unit, quality_id, grade, owner, owner_party_id, than_id, "
        "printed_lot_id, packed_lot_id, fent_lot_id"
    )
    groups: dict[tuple, dict[str, Any]] = {}
    for m in r.conn.execute(sql, (r.end.isoformat(),)):
        quantity = dec(m["total"])
        if not quantity:
            continue
        key = (m["place"], m["quality_id"], m["grade"], m["owner"], m["owner_party_id"], m["unit"])
        row = groups.setdefault(
            key,
            {
                "stage": stock.PLACES.get(m["place"], m["place"]),
                "quality": qualities.get(m["quality_id"], ""),
                "grade": m["grade"],
                "owner": "Own" if m["owner"] == "own" else parties.get(m["owner_party_id"], "Client"),
                "quantity": ZERO,
                "unit": m["unit"],
                "value": ZERO,
            },
        )
        row["quantity"] += quantity
        lot = m["printed_lot_id"] or m["packed_lot_id"] or m["fent_lot_id"]
        unit_cost: Decimal | None = None
        if lot:
            unit_cost = None if costs.get(lot) is None else dec(costs[lot])
        else:
            cost, meters = thans.get(m["than_id"], (None, None))
            unit_cost = dec(cost) / dec(meters) if cost is not None and meters else None
        if unit_cost is not None and m["owner"] == "own":
            row["value"] += quantity * unit_cost
    return sorted(
        (g for g in groups.values() if g["quantity"]), key=lambda x: (x["stage"], x["quality"], x["grade"], x["owner"])
    )


def _where_is(r: Request) -> list[dict[str, Any]]:
    """Meters and pieces by stage and holder (INV-R8)."""
    parties = names(r.conn, "party", "party_name")
    found = r.conn.execute(
        "SELECT place, unit, processor_party_id, dsum(quantity) AS total FROM stock_movement_live "
        "WHERE place IN ('grey_cloth', 'at_processor', 'printed', 'packed', 'fents', 'sold_awaiting_dispatch') "
        "AND move_date <= ? GROUP BY place, unit, processor_party_id",
        (r.end.isoformat(),),
    )
    return [
        {
            "stage": stock.PLACES.get(m["place"], m["place"]),
            "holder": parties.get(m["processor_party_id"], "Factory"),
            "quantity": dec(m["total"]),
            "unit": m["unit"],
        }
        for m in found
        if dec(m["total"])
    ]


def _value(r: Request) -> list[dict[str, Any]]:
    """Own stock at cost: yarn at its lot rate, cloth at its cost. What has no cost yet is left out (PD-40)."""
    rows: list[dict[str, Any]] = []
    yarn = stock.yarn_stock(r.conn, r.session, StockFilter(date_to=r.end, owner="own"), today=r.end)
    with_cost = [x["value"] for x in yarn if x.get("value") is not None]
    rows.append(
        {
            "stock": "Yarn",
            "value": sum(with_cost, ZERO),
            "uncosted": sum(1 for x in yarn if x.get("balance") and x.get("value") is None),
        }  # fmt: skip
    )
    cloth: dict[str, Decimal] = {}
    for row in _cloth(r):
        cloth[row["stage"]] = cloth.get(row["stage"], ZERO) + row["value"]
    rows += [{"stock": stage, "value": value, "uncosted": None} for stage, value in sorted(cloth.items())]
    return rows


def _movements(r: Request) -> list[dict[str, Any]]:
    found, _ = stock.movements(r.conn, r.session, StockFilter(date_from=r.start, date_to=r.end), offset=0, limit=_ALL)
    documents_ = {row[0] for row in r.conn.execute("SELECT id FROM document")}
    return [
        x | {"date": dmy(x.get("date")), "ref": doc_ref(x["source_id"]) if x.get("source_id") in documents_ else None}
        for x in found
    ]


# -- Gate ------------------------------------------------------------------------------------------------------------
def _gate_rows(r: Request, *, dated: bool) -> list[dict[str, Any]]:
    parties = names(r.conn, "party", "party_name")
    rows = []
    for d in documents(r, ("dispatch_gatepass",), dated=dated):
        data = json.loads(d["data"])
        items = data.get("lines") or []
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "doc_no": d["doc_no"],
                "party": parties.get(d["party_id"], ""),
                "vehicle": data.get("vehicle_no", ""),
                "driver": data.get("driver_name", ""),
                "packages": dec(data.get("packages")),
                "items": Decimal(len(items)),
                "left": sales.left_gate(r.conn, d["id"]) or "",
                "ref": doc_ref(d["id"]),
            }
        )
    return rows


def _dispatch_register(r: Request) -> list[dict[str, Any]]:
    return _gate_rows(r, dated=True)


def _pending_exits(r: Request) -> list[dict[str, Any]]:
    return [x for x in _gate_rows(r, dated=False) if not x["left"]]


_ITEMS = {"than_id": ("than", "than_no"), "lot_id": ("yarn_lot", "lot_no"), "beam_id": ("beam", "beam_no")}


def _item_name(r: Request, row: dict[str, Any]) -> str:
    if row.get("waste_source"):
        return dict(stock.WASTE_SOURCES).get(row["waste_source"], row["waste_source"])
    column, value = sales.key_of(row)
    table, name = _ITEMS.get(column, ("processed_lot", "lot_no"))
    found = r.conn.execute(f"SELECT {name} FROM {table} WHERE id=?", (value,)).fetchone()  # noqa: S608
    return found[0] if found else ""


def _awaiting(r: Request) -> list[dict[str, Any]]:
    parties = names(r.conn, "party", "party_name")
    rows = []
    for x in sales.awaiting(r.conn):
        sale = r.conn.execute("SELECT doc_no, doc_date, party_id FROM document WHERE id=?", (x["sale_id"],)).fetchone()
        if sale is None:
            continue
        rows.append(
            {
                "date": dmy(sale["doc_date"]),
                "doc_no": sale["doc_no"],
                "party": parties.get(sale["party_id"], ""),
                "item": _item_name(r, x),
                "quantity": dec(x["total"]),
                "unit": x.get("unit", ""),
                "ref": doc_ref(x["sale_id"]),
            }
        )
    return rows


_GATE = (
    Column("date", "Date"), Column("doc_no", "Gatepass"), Column("party", "Party"),
    Column("vehicle", "Vehicle", field="dispatch_gatepass.vehicle_no"),
    Column("driver", "Driver", field="dispatch_gatepass.driver_name"),
    Column("packages", "Packages", total=True, field="dispatch_gatepass.packages"),
    Column("items", "Items", total=True), Column("left", "Left gate at"),
)  # fmt: skip

REPORTS = (
    Report(
        "yarn_stock_ageing", "stock", "Yarn Stock and Ageing",
        (
            Column("lot_no", "Lot"), Column("owner", "Owner"), Column("yarn_type", "Yarn"), Column("count", "Count"),
            Column("use", "Use"), Column("balance", "Balance Pounds", total=True, field="yarn_stock.balance"),
            Column("days", "Age (days)", number=True, field="yarn_stock.days"), Column("ageing", "Ageing"),
            Column("value", "Value Rs", total=True, field="yarn_stock.value"),
        ),
        _yarn, dated=AS_OF, filters=("owner", "count", "use", "ageing"),
    ),
    Report(
        "beam_stock", "stock", "Beam Stock",
        (
            Column("beam_no", "Beam"), Column("owner", "Owner"), Column("quality", "Quality"),
            Column("lot_no", "Lot"), Column("length", "Length m", total=True, field="beam_stock.length"),
            Column("meters_left", "Meters left", total=True, field="beam_stock.meters_left"),
            Column("status", "Status"), Column("days", "Age (days)", number=True),
        ),
        _beam, dated=NO_DATE, filters=("quality", "status", "owner"),
    ),
    Report(
        "cloth_stock", "stock", "Cloth Stock by Stage",
        (
            Column("stage", "Stage"), Column("quality", "Quality"), Column("grade", "Grade"), Column("owner", "Owner"),
            Column("quantity", "Quantity", total=True), Column("unit", "Unit"),
            Column("value", "Value Rs", total=True, flag=MONEY, field="grey_cloth_stock.value"),
        ),
        _cloth, dated=AS_OF, filters=("stage", "quality", "grade", "owner", "unit"),
    ),
    Report(
        "where_is", "stock", "Where-Is",
        (
            Column("stage", "Stage"), Column("holder", "Held by"), Column("quantity", "Quantity", total=True),
            Column("unit", "Unit"),
        ),
        _where_is, dated=AS_OF, features=("processing",), filters=("stage", "holder", "unit"),
    ),
    Report(
        "stock_value", "stock", "Stock Value (Own)",
        (
            Column("stock", "Stock"), Column("value", "Value Rs", total=True, field="yarn_stock.value"),
            Column("uncosted", "Lots without a cost", number=True),
        ),
        _value, dated=AS_OF, flags=(MONEY,), note="Stock without a cost yet is not counted (PD-40).",
    ),
    Report(
        "movements", "stock", "Stock Movements",
        (
            Column("date", "Date"), Column("place", "Place"), Column("item", "Item"), Column("quality", "Quality"),
            Column("owner", "Owner"), Column("quantity", "Quantity", number=True), Column("unit", "Unit"),
            Column("source", "Source"), Column("reference", "Reference"),
            Column("user", "User", field="movement_history.user"),
        ),
        _movements, filters=("place", "unit", "source", "owner"),
    ),
    Report(
        "dispatch_register", "stock", "Gate: Daily Dispatch Register", _GATE, _dispatch_register,
        features=("dispatch_gatepass",), filters=("party",),
    ),
    Report(
        "pending_exits", "stock", "Gate: Pending Exits", _GATE, _pending_exits, dated=NO_DATE,
        features=("dispatch_gatepass",), filters=("party",),
    ),
    Report(
        "awaiting_dispatch", "stock", "Gate: Awaiting Dispatch",
        (
            Column("date", "Sale date"), Column("doc_no", "Invoice"), Column("party", "Party"), Column("item", "Item"),
            Column("quantity", "Quantity", total=True), Column("unit", "Unit"),
        ),
        _awaiting, dated=NO_DATE, features=("dispatch_gatepass",), filters=("party", "unit"),
    ),
)  # fmt: skip
