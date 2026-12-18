"""Stock Summary, Yarn, Beam, Grey Cloth, Waste and Movement History (PRD Part 6 §3.1 to §3.7).

Read only. A figure is a sum of live stock movements (refused entries are left out, as everywhere), so it can never
disagree with Movement History (INV-01, INV-09). Money columns are left out of a row for a role without
view_costs_profit (PERM-E3); the screens also hide them by tag.
"""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.session import Session
from stockflow.services.inventory.filters import StockFilter
from stockflow.services.settings_service import read

ZERO = Decimal(0)
NONE = StockFilter()

PLACES = {
    "tana_store": "Tana store",
    "bana_store": "Bana store",
    "at_sizing": "At sizing",
    "beams_ready": "Beams ready",
    "on_loom": "On loom",
    "grey_cloth": "Grey cloth",
    "waste": "Waste",
}
SOURCES = {
    "bora": "Bora",
    "sizing_in": "Sizing In",
    "sizing_out": "Sizing Out",
    "beam_load": "Beam Load",
    "beam_finished": "Beam Finished",
    "production": "Production",
    "doffing": "Doffing",
    "sale": "Sale",
    "return": "Return",
    "delivery": "Delivery",
    "waste_sale": "Waste Sale",
    "adjustment": "Adjustment",
}
WASTE_SOURCES = (("sizing", "Sizing"), ("bana", "Bana"), ("beam_ends", "Beam ends"))


def _dec(value: object) -> Decimal:
    return Decimal(str(value)) if value is not None else ZERO


def _sum(conn: sqlite3.Connection, sql: str, *args: object) -> Decimal:
    return _dec(conn.execute(sql, args).fetchone()[0])


def _costs(session: Session) -> bool:
    return session.permissions.has_flag("view_costs_profit")


def _names(conn: sqlite3.Connection, sql: str) -> dict[str, str]:
    return {r[0]: r[1] for r in conn.execute(sql)}


def _owner_name(owner: str, party_id: str | None, parties: dict[str, str]) -> str:
    return "Own" if owner == "own" else parties.get(party_id or "", "Client")


def _by_lot(conn: sqlite3.Connection, f: StockFilter, *places: str) -> dict[str, Decimal]:
    where, args = f.movement_sql()
    marks = ",".join("?" * len(places))
    sql = (
        "SELECT lot_id, dsum(quantity) FROM stock_movement_live AS m "  # noqa: S608
        f"WHERE lot_id IS NOT NULL AND place IN ({marks}) {where} GROUP BY lot_id"
    )
    return {r[0]: _dec(r[1]) for r in conn.execute(sql, [*places, *args])}


# -- 3.1 Stock Summary --------------------------------------------------------------------------------------------
def _card(key: str, title: str, unit: str, value: Decimal, *places: str, **extra: Any) -> dict[str, Any]:
    return {"key": key, "title": title, "unit": unit, "value": value, "places": places, **extra}


def summary(conn: sqlite3.Connection, session: Session, f: StockFilter = NONE) -> list[dict[str, Any]]:
    """One card per stock place (§3.1). A card's `places` and the filter open the movements behind it."""
    session.permissions.require("inventory.stock_summary", "view")
    where, args = f.movement_sql()

    def place_total(place: str) -> Decimal:
        sql = f"SELECT dsum(quantity) FROM stock_movement_live AS m WHERE place=? {where}"  # noqa: S608
        return _sum(conn, sql, place, *args)

    ready = _ready_beams(conn, f)
    lengths = _names(conn, "SELECT id, length FROM beam")
    cards = [
        _card("tana", "Tana Yarn Stock", "lbs", place_total("tana_store"), "tana_store"),
        _card("at_sizing", "Yarn at Sizing", "lbs", place_total("at_sizing"), "at_sizing"),
        _card("bana", "Bana Yarn Stock", "lbs", place_total("bana_store"), "bana_store"),
        _card(
            "ready_beams",
            "Ready Beams",
            "beams",
            Decimal(len(ready)),
            "beams_ready",
            second=sum((_dec(lengths.get(b)) for b in ready), ZERO),
            second_unit="m",
        ),  # fmt: skip
        _card("on_loom", "Beams on Looms", "m of tana left", place_total("on_loom"), "on_loom"),
        _card("grey_cloth", "Grey Cloth", "m", place_total("grey_cloth"), "grey_cloth"),
        _card("waste", "Waste", "lbs", place_total("waste"), "waste"),
    ]
    if _costs(session):
        cards.append(_stock_value(conn, f))
    return cards


def _ready_beams(conn: sqlite3.Connection, f: StockFilter) -> list[str]:
    where, args = f.movement_sql()
    sql = (
        "SELECT beam_id, dsum(quantity) FROM stock_movement_live AS m "  # noqa: S608
        f"WHERE place='beams_ready' AND unit='beam' {where} GROUP BY beam_id"
    )
    return [r[0] for r in conn.execute(sql, args) if _dec(r[1]) > 0]


def _stock_value(conn: sqlite3.Connection, f: StockFilter) -> dict[str, Any]:
    """Stock Value (Own): yarn at its lot rate. Beam cost and cloth cost come from the Cost Sheet (PD-04, PD-40)."""
    own = StockFilter(date_to=f.date_to, owner="own")
    rates = _names(conn, "SELECT id, rate_per_10 FROM yarn_lot")
    value = ZERO
    for lot, lbs in _by_lot(conn, own, "tana_store", "bana_store", "at_sizing").items():
        if rates.get(lot) is not None:
            value += lbs * _dec(rates[lot]) / 10
    note = "Yarn at its lot rate. Beam cost and cloth value are added when the Cost Sheet gives them (PD-40)."
    return _card("value", "Stock Value (Own)", "Rs", value, partial=True, note=note)


# -- 3.2 Yarn Stock -----------------------------------------------------------------------------------------------
def yarn_stock(
    conn: sqlite3.Connection, session: Session, f: StockFilter = NONE, *, today: date | None = None
) -> list[dict[str, Any]]:
    """One row per lot: Balance = Received - Sent + Returned - Issued +/- Adjusted (§3.2)."""
    session.permissions.require("inventory.yarn_stock", "view")
    today = today or date.today()
    where, args = f.movement_sql()
    sql = (
        "SELECT lot_id, source_type, dsum(quantity) FROM stock_movement_live AS m "  # noqa: S608
        f"WHERE lot_id IS NOT NULL AND place IN ('tana_store','bana_store') {where} GROUP BY lot_id, source_type"
    )
    moved: dict[str, dict[str, Decimal]] = {}
    for lot, source, total in conn.execute(sql, args):
        moved.setdefault(lot, {})[source] = _dec(total)
    parties = _names(conn, "SELECT id, party_name FROM party")
    costs = _costs(session)
    rows = []
    for lot in conn.execute("SELECT * FROM yarn_lot ORDER BY doc_date, lot_no"):
        if (f.lot_id and lot["id"] != f.lot_id) or (f.count and lot["count"] != f.count):
            continue
        if not f.owner_ok(lot["owner"], lot["owner_party_id"]):
            continue
        m = moved.get(lot["id"], {})
        row = {
            "lot_id": lot["id"],
            "lot_no": lot["lot_no"],
            "owner": _owner_name(lot["owner"], lot["owner_party_id"], parties),
            "yarn_type": lot["yarn_type"],
            "count": lot["count"],
            "use": lot["use"],
            "received": m.get("bora", ZERO),
            "sent": -m.get("sizing_in", ZERO),
            "returned": m.get("sizing_out", ZERO),
            "issued": -m.get("production", ZERO),
            "adjusted": m.get("adjustment", ZERO),
            "balance": sum(m.values(), ZERO),
            "days": (today - date.fromisoformat(lot["doc_date"])).days,
        }
        row["negative"] = row["balance"] < 0
        if costs:
            rate = _dec(lot["rate_per_10"]) / 10 if lot["rate_per_10"] is not None else None
            row["rate_per_lb"] = rate
            row["value"] = row["balance"] * rate if rate is not None else None
        rows.append(row)
    return rows


# -- 3.3 Beam Stock -----------------------------------------------------------------------------------------------
def beam_stock(conn: sqlite3.Connection, session: Session, f: StockFilter = NONE) -> list[dict[str, Any]]:
    """One row per beam (§3.3). Always as of now: a beam's status is where it is."""
    session.permissions.require("inventory.beam_stock", "view")
    parties = _names(conn, "SELECT id, party_name FROM party")
    qualities = {r["id"]: r for r in conn.execute("SELECT id, quality_name, tana_crimp_pct FROM quality")}
    lots = _names(conn, "SELECT id, lot_no FROM yarn_lot")
    looms = _names(conn, "SELECT id, loom_no FROM loom")
    on_loom = {
        r[0]: looms.get(r[1], "")
        for r in conn.execute("SELECT beam_id, loom_id FROM beam_load WHERE finished_on IS NULL")
    }
    left = {
        r[0]: _dec(r[1])
        for r in conn.execute(
            "SELECT beam_id, dsum(quantity) FROM stock_movement_live WHERE place='on_loom' GROUP BY beam_id"
        )
    }
    costs = _costs(session)
    rows = []
    for beam in conn.execute("SELECT * FROM beam ORDER BY doc_date, beam_no"):
        if not f.owner_ok(beam["owner"], beam["owner_party_id"]):
            continue
        if (
            (f.quality_id and beam["quality_id"] != f.quality_id)
            or (f.lot_id and beam["lot_id"] != f.lot_id)
            or (f.count and beam["count"] != f.count)
            or (f.beam_id and beam["id"] != f.beam_id)
        ):
            continue
        status = {"On loom": f"On loom {on_loom.get(beam['id'], '')}".strip()}.get(beam["status"], beam["status"])
        length = _dec(beam["length"])
        meters = length if beam["status"] == "Ready" else left.get(beam["id"], ZERO)
        quality = qualities.get(beam["quality_id"])
        crimp = (_dec(quality["tana_crimp_pct"]) if quality else _dec(read(conn, "tana_crimp_pct"))) / 100
        doc = conn.execute("SELECT doc_no FROM document WHERE id=?", (beam["doc_id"],)).fetchone()
        row = {
            "beam_id": beam["id"],
            "beam_no": beam["beam_no"],
            "owner": _owner_name(beam["owner"], beam["owner_party_id"], parties),
            "quality": quality["quality_name"] if quality else "",
            "lot_no": lots.get(beam["lot_id"], ""),
            "sizing_output": doc[0] if doc else "",
            "length": length,
            "status": status,
            "meters_left": meters,
            "expected_cloth": formulas.cloth_from_beam(meters, crimp),
        }
        if costs:
            row["beam_cost"] = None  # from the Cost Sheet (PD-40)
        rows.append(row)
    return rows


# -- 3.4 Grey Cloth Stock -----------------------------------------------------------------------------------------
def grey_cloth_by_quality(conn: sqlite3.Connection, session: Session, f: StockFilter = NONE) -> list[dict[str, Any]]:
    session.permissions.require("inventory.grey_cloth_stock", "view")
    where, args = f.movement_sql()
    sql = (
        "SELECT than_id, quality_id, grade, owner, owner_party_id, dsum(quantity) FROM stock_movement_live AS m "  # noqa: S608
        f"WHERE place='grey_cloth' {where} GROUP BY than_id, quality_id, grade, owner, owner_party_id"
    )
    parties = _names(conn, "SELECT id, party_name FROM party")
    qualities = _names(conn, "SELECT id, quality_name FROM quality")
    groups: dict[tuple[str, str, str, str | None], dict[str, Any]] = {}
    for _than, quality, grade, owner, party, total in conn.execute(sql, args):
        row = groups.setdefault(
            (quality, grade, owner, party),
            {
                "quality_id": quality,
                "quality": qualities.get(quality, ""),
                "grade": grade,
                "owner": _owner_name(owner, party, parties),
                "thans": 0,
                "meters": ZERO,
            },
        )
        row["meters"] += _dec(total)
        row["thans"] += 1 if _dec(total) > 0 else 0
    rows = [r for r in groups.values() if r["meters"] != 0 or r["thans"]]
    if _costs(session):
        for row in rows:
            row["value"] = None  # than cost comes from the Cost Sheet (PD-04)
    return sorted(rows, key=lambda r: (r["quality"], r["grade"], r["owner"]))


def than_status(conn: sqlite3.Connection, than_id: str) -> tuple[str, Decimal]:
    """(In stock / Returned / Sold / Delivered / Adjusted out, meters of it still in stock)."""
    moves = conn.execute(
        "SELECT source_type, quantity FROM stock_movement_live WHERE place='grey_cloth' AND than_id=? "
        "ORDER BY created_at, id",
        (than_id,),
    ).fetchall()
    balance = sum((_dec(m["quantity"]) for m in moves), ZERO)
    sources = [m["source_type"] for m in moves]
    if balance > 0:
        return ("Returned" if "return" in sources else "In stock"), balance
    last = next((s for s in reversed(sources) if s in ("sale", "delivery", "adjustment")), "")
    return {"sale": "Sold", "delivery": "Delivered"}.get(last, "Adjusted out"), balance


def grey_cloth_by_than(
    conn: sqlite3.Connection, session: Session, f: StockFilter = NONE, *, today: date | None = None
) -> list[dict[str, Any]]:
    session.permissions.require("inventory.grey_cloth_stock", "view")
    today = today or date.today()
    parties = _names(conn, "SELECT id, party_name FROM party")
    qualities = _names(conn, "SELECT id, quality_name FROM quality")
    looms = _names(conn, "SELECT id, loom_no FROM loom")
    beams = _names(conn, "SELECT id, beam_no FROM beam")
    rows = []
    for than in conn.execute("SELECT * FROM than ORDER BY doc_date, than_no"):
        if not f.owner_ok(than["owner"], than["owner_party_id"]):
            continue
        if (f.quality_id and than["quality_id"] != f.quality_id) or (f.than_id and than["id"] != f.than_id):
            continue
        if f.date_to and than["doc_date"] > f.date_to.isoformat():
            continue
        status, in_stock = than_status(conn, than["id"])
        rows.append(
            {
                "than_id": than["id"],
                "than_no": than["than_no"],
                "quality": qualities.get(than["quality_id"], ""),
                "grade": than["grade"],
                "owner": _owner_name(than["owner"], than["owner_party_id"], parties),
                "meters": _dec(than["meters"]),
                "in_stock": in_stock,
                "loom_no": looms.get(than["loom_id"], ""),
                "beam_no": beams.get(than["beam_id"], ""),
                "doffed_on": than["doc_date"],
                "days": (today - date.fromisoformat(than["doc_date"])).days,
                "status": status,
            }
        )
    return rows


# -- 3.5 Waste Stock ----------------------------------------------------------------------------------------------
def waste_by_source(conn: sqlite3.Connection, session: Session, f: StockFilter = NONE) -> list[dict[str, Any]]:
    """Waste lbs by where it came from: received, sold, adjusted and what is left (§3.5)."""
    session.permissions.require("inventory.waste", "view")
    where, args = f.movement_sql()
    sql = (
        "SELECT waste_source, source_type, dsum(quantity) FROM stock_movement_live AS m "  # noqa: S608
        f"WHERE place='waste' {where} GROUP BY waste_source, source_type"
    )
    moved: dict[str, dict[str, Decimal]] = {}
    for source, kind, total in conn.execute(sql, args):
        moved.setdefault(source, {})[kind] = _dec(total)
    rows = []
    for key, label in WASTE_SOURCES:
        m = moved.get(key, {})
        sold = -m.get("waste_sale", ZERO)
        adjusted = m.get("adjustment", ZERO)
        balance = sum(m.values(), ZERO)
        rows.append(
            {
                "source": key,
                "label": label,
                "in_lbs": balance + sold - adjusted,
                "sold": sold,
                "adjusted": adjusted,
                "balance": balance,
            }
        )
    return rows


# -- 3.7 Stock Movement History -----------------------------------------------------------------------------------
def movements(
    conn: sqlite3.Connection, session: Session, f: StockFilter = NONE, offset: int = 0, limit: int = 200
) -> tuple[list[dict[str, Any]], int]:
    """Every + and - with its source, newest first, and how many there are (§3.7)."""
    session.permissions.require("inventory.movement_history", "view")
    where, args = f.movement_sql(history=True)
    total = conn.execute(f"SELECT count(*) FROM stock_movement_live AS m WHERE 1=1 {where}", args).fetchone()[0]  # noqa: S608
    found = conn.execute(
        f"SELECT * FROM stock_movement_live AS m WHERE 1=1 {where} "  # noqa: S608
        "ORDER BY m.move_date DESC, m.created_at DESC, m.id DESC LIMIT ? OFFSET ?",
        [*args, limit, offset],
    ).fetchall()
    lots = _names(conn, "SELECT id, lot_no FROM yarn_lot")
    beams = _names(conn, "SELECT id, beam_no FROM beam")
    thans = _names(conn, "SELECT id, than_no FROM than")
    qualities = _names(conn, "SELECT id, quality_name FROM quality")
    parties = _names(conn, "SELECT id, party_name FROM party")
    people = _names(conn, "SELECT user_id, full_name FROM session_profile")
    kinds = _names(conn, "SELECT id, doc_type FROM document WHERE doc_type = 'opening_stock'")
    rows = []
    for m in found:
        item = lots.get(m["lot_id"]) or beams.get(m["beam_id"]) or thans.get(m["than_id"]) or ""
        source = "Opening" if m["source_id"] in kinds else SOURCES.get(m["source_type"], m["source_type"])
        rows.append(
            {
                "id": m["id"],
                "date": m["move_date"],
                "place": PLACES.get(m["place"], m["place"]),
                "item": item,
                "quality": qualities.get(m["quality_id"], ""),
                "owner": _owner_name(m["owner"], m["owner_party_id"], parties),
                "quantity": _dec(m["quantity"]),
                "unit": m["unit"],
                "source": source + (" (reversal)" if m["reverses_id"] else ""),
                "reference": m["source_no"],
                "source_id": m["source_id"],
                "user": people.get(m["created_by"], m["created_by"] or ""),
            }
        )
    return rows, total
