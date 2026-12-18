"""Read-only views for the Phase 5 screens: payables, loom board, job work reconciliation."""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services import books, gatepass, masters
from stockflow.services.ops.base import ZERO, document_data, one
from stockflow.services.ops.purchase import open_bills
from stockflow.services.settings_service import read

__all__ = ["gatepass_status", "job_reconciliation", "limit_warning", "loom_board", "open_bills", "payables",
           "work_date"]  # fmt: skip


def work_date(conn: sqlite3.Connection, now: datetime) -> date:
    """The date a new production entry gets: a night shift belongs to the day it started (EQ-10)."""
    early = now.hour < read(conn, "day_start_hour")
    return now.date() - timedelta(days=1) if early else now.date()


def gatepass_status(conn: sqlite3.Connection, source_id: str) -> str:
    row = conn.execute(
        "SELECT id FROM gatepass_live WHERE source_id=? AND id NOT IN "
        "(SELECT gatepass_id FROM gatepass_event_live WHERE kind='voided')",
        (source_id,),
    ).fetchone()
    return gatepass.return_status(conn, row[0]) if row else ""


def limit_warning(conn: sqlite3.Connection, party_id: str) -> str:
    party = one(conn, "SELECT credit_limit, party_name FROM party WHERE id=?", party_id)
    if not party or not party["credit_limit"]:
        return ""
    limit = Decimal(party["credit_limit"])
    threshold = read(conn, "supplier_limit_warn_at_pct")
    warn_at = limit * Decimal(threshold) / 100 if threshold else limit
    owed = -books.party_balance(conn, party_id)
    if owed <= warn_at:
        return ""
    return f"we would owe {party['party_name']} {display(owed)}, against a limit of {display(limit)}"


def payables(
    conn: sqlite3.Connection,
    session: Session,
    *,
    today: date | None = None,
    party_id: str | None = None,
    status: str | None = None,
    due_from: date | None = None,
    due_to: date | None = None,
) -> tuple[list[dict[str, Any]], dict[str, Decimal]]:
    """Every bill to pay (§5.1) and the three totals. Status filter "Overdue" means unpaid and past due."""
    session.permissions.require("finance.payables", "view")
    today = today or date.today()
    found = conn.execute(
        "SELECT b.id, b.bill_no, b.party_id, p.party_name, b.bill_date, b.due_date FROM bill_live AS b "
        "LEFT JOIN party AS p ON p.id = b.party_id WHERE b.direction='payable' "
        "AND b.id NOT IN (SELECT bill_id FROM bill_void_live) ORDER BY b.due_date, b.bill_no"
    ).fetchall()
    rows: list[dict[str, Any]] = []
    totals = {"owed": ZERO, "due_7_days": ZERO, "overdue": ZERO}
    for bill in found:
        due = date.fromisoformat(bill["due_date"])
        if (party_id and bill["party_id"] != party_id) or (due_from and due < due_from) or (due_to and due > due_to):
            continue
        state = books.bill_state(conn, bill["id"], today)
        if state.status == "Refused":
            continue
        late = max((today - due).days, 0) if state.balance > 0 else 0
        if status and status != state.status and not (status == "Overdue" and state.overdue):
            continue
        totals["owed"] += state.balance
        if state.overdue:
            totals["overdue"] += state.balance
        elif due <= today + timedelta(days=7):
            totals["due_7_days"] += state.balance
        rows.append(
            dict(bill)
            | {
                "total": state.total,
                "paid": state.paid,
                "balance": state.balance,
                "days_overdue": late,
                "status": state.status,
                "overdue": state.overdue,
            }
        )
    return rows, totals


def loom_board(conn: sqlite3.Connection, today: date) -> list[dict[str, Any]]:
    """One tile per loom (§2.7). Nothing here is typed or stored."""
    targets = read(conn, "efficiency_targets")
    tiles = []
    looms = conn.execute("SELECT * FROM loom WHERE active=1 ORDER BY loom_no, id").fetchall()
    for loom in map(dict, looms):
        load = one(
            conn, "SELECT * FROM beam_load WHERE loom_id=? AND finished_on IS NULL ORDER BY doc_date", loom["id"]
        )
        beam = one(conn, "SELECT * FROM beam WHERE id=?", load["beam_id"]) if load else None
        quality = one(conn, "SELECT * FROM quality WHERE id=?", beam["quality_id"]) if beam else None
        if load:
            status = "Running"
        else:
            used = conn.execute("SELECT 1 FROM beam_load WHERE loom_id=?", (loom["id"],)).fetchone()
            status = "Beam change" if used else "Idle"
        hand = one(
            conn,
            "SELECT data ->> 'state' AS state FROM document_live WHERE doc_type='loom_state' "
            "AND data ->> 'loom_id'=? ORDER BY doc_date DESC, created_at DESC",
            loom["id"],
        )
        if hand and hand["state"] != "Running":
            status = hand["state"]
        today_rows = conn.execute(
            "SELECT meters FROM production_row WHERE loom_id=? AND doc_date=?", (loom["id"], today.isoformat())
        ).fetchall()
        last = one(
            conn,
            "SELECT id FROM production_row WHERE loom_id=? ORDER BY doc_date DESC, doc_no DESC",
            loom["id"],
        )
        efficiency = Decimal(document_data(conn, last["id"])["efficiency"]) if last else None
        weaver_id = loom["default_weaver_id"]
        weaver = one(conn, "SELECT name FROM employee WHERE id=?", weaver_id) if weaver_id else None
        target = loom["efficiency_target"] or targets.get(loom["loom_type"])
        tiles.append(
            {
                "loom_id": loom["id"],
                "loom_no": loom["loom_no"],
                "loom_type": loom["loom_type"],
                "status": status,
                "weaver": weaver["name"] if weaver else "",
                "quality": quality["quality_name"] if quality else "",
                "beam_no": beam["beam_no"] if beam else "",
                "load_id": load["id"] if load else None,
                "meters_left": books.stock_balance(conn, "on_loom", beam_id=beam["id"]) if beam else None,
                "today_meters": sum((Decimal(r[0]) for r in today_rows), ZERO),
                "last_efficiency": efficiency,
                "expected_finish": document_data(conn, load["id"]).get("expected_finish") if load else None,
                "below_target": bool(target and efficiency is not None and efficiency < Decimal(target)),
            }
        )
    return tiles


def job_reconciliation(conn: sqlite3.Connection, order_id: str) -> dict[str, Any]:
    """Received = in cloth + returned + held + wastage (F-35, INV-R7)."""
    order = one(conn, "SELECT * FROM job_order WHERE id=?", order_id)
    if order is None:
        raise ValueError("no such order")
    quality = one(conn, "SELECT * FROM quality WHERE id=?", order["quality_id"]) or {}
    values = masters.quality_values(quality)
    received = held = ZERO
    for lot in conn.execute("SELECT id, total_lbs FROM yarn_lot WHERE order_id=?", (order_id,)).fetchall():
        received += Decimal(lot["total_lbs"])
        for place in ("tana_store", "bana_store", "at_sizing"):
            held += books.stock_balance(conn, place, lot_id=lot["id"])
    beams = conn.execute("SELECT * FROM beam WHERE order_id=?", (order_id,)).fetchall()
    woven = ZERO
    for beam in map(dict, beams):
        yarn = Decimal(beam["yarn_lbs"])
        if beam["lot_id"] is None:  # sent ready by the client: its yarn was never in our store
            received += yarn
        if beam["status"] == "Ready":
            held += yarn
        elif beam["status"] == "On loom":
            left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
            held += max(left, ZERO) * yarn / Decimal(beam["length"])
        for row in conn.execute("SELECT meters FROM production_row WHERE beam_id=?", (beam["id"],)).fetchall():
            woven += Decimal(row[0])  # §2.8: Meters Woven = Σ Production
    in_cloth = woven * (values.get("tana_lbs_m", ZERO) + values.get("bana_lbs_m", ZERO))
    wasted, pct = ZERO, ZERO
    if received != held:
        wasted, pct = formulas.jobwork_wastage(received, in_cloth, 0, held)
    delivered = ZERO
    for row in conn.execute(
        "SELECT d.data FROM document_live AS d, json_each(d.uses) AS u "
        "WHERE d.doc_type='job_work_delivery' AND u.value=?",
        (f"order:{order_id}",),
    ).fetchall():
        delivered += Decimal(json.loads(row[0])["meters"])
    return {
        "delivered_meters": delivered,
        "received": received,
        "woven_meters": woven,
        "in_cloth": in_cloth,
        "returned": ZERO,
        "held": held,
        "wastage": wasted,
        "wastage_pct": pct,
        "over_allowed": pct > Decimal(order["wastage_pct"]),
    }


# -- dropdown lists ----------------------------------------------------------
def choices(conn: sqlite3.Connection, key: str, keep: str | None = None) -> list[tuple[str, str]]:
    """(id, label) pairs for a document's dropdown. `keep` = the saved value of an entry being edited."""
    if key == "tana_lots" or key == "bana_lots":
        place = "tana_store" if key == "tana_lots" else "bana_store"
        out = []
        lots = conn.execute("SELECT id, lot_no FROM yarn_lot WHERE use=? ORDER BY lot_no", (place[:4].title(),))
        for lot in lots.fetchall():
            balance = books.stock_balance(conn, place, lot_id=lot["id"])
            if balance > 0 or lot["id"] == keep:
                out.append((lot["id"], f"{lot['lot_no']} ({display(balance)} lbs)"))
        return out
    if key in ("free_looms", "running_looms"):
        busy = {r[0] for r in conn.execute("SELECT loom_id FROM beam_load WHERE finished_on IS NULL")}
        looms = conn.execute("SELECT id, loom_no, active FROM loom ORDER BY loom_no").fetchall()
        wanted = key == "running_looms"
        return [(r["id"], r["loom_no"]) for r in looms if (r["active"] and (r["id"] in busy) == wanted) or r[0] == keep]
    if key == "all_lots":  # Stock Adjustment: any lot, even one that is empty, may be counted
        every = conn.execute("SELECT id, lot_no, use FROM yarn_lot ORDER BY lot_no").fetchall()
        return [(r["id"], f"{r['lot_no']} ({r['use']})") for r in every]
    if key == "all_thans":
        cloth = conn.execute("SELECT id, than_no, meters, grade FROM than ORDER BY doc_date, than_no").fetchall()
        return [(r["id"], f"{r['than_no']} ({display(Decimal(r['meters']))} m, grade {r['grade']})") for r in cloth]
    sql, label = _LISTS[key]
    return [(r[0], label(r)) for r in conn.execute(sql, {"keep": keep}).fetchall()]


def _party(role: str) -> tuple[str, Any]:  # both builders take constants only, never input
    return (
        "SELECT id, party_name FROM party WHERE (active=1 AND EXISTS (SELECT 1 FROM json_each(roles) "  # noqa: S608
        f"WHERE value IN ({role}))) OR id=:keep ORDER BY party_name",
        lambda r: r[1],
    )


def _named(table: str, name: str, where: str = "") -> tuple[str, Any]:
    sql = f"SELECT id, {name} FROM {table} WHERE (active=1 {where}) OR id=:keep ORDER BY {name}"  # noqa: S608
    return (sql, lambda r: r[1])


_LISTS: dict[str, tuple[str, Any]] = {
    "suppliers": _party("'Supplier', 'Job Work Client'"),
    "sizers": _party("'Sizing Unit'"),
    "clients": _party("'Job Work Client'"),
    "parties": ("SELECT id, party_name FROM party WHERE active=1 OR id=:keep ORDER BY party_name", lambda r: r[1]),
    "accounts": _named("account", "name"),
    "qualities": _named("quality", "quality_name"),
    "employees": _named("employee", "name"),
    "weavers": _named("employee", "name", "AND job='Weaver'"),
    "open_sizing": (
        "SELECT s.id, s.doc_no || ' - ' || coalesce(p.party_name, '') FROM sizing_order AS s "
        "LEFT JOIN party AS p ON p.id = s.party_id WHERE s.status <> 'Closed' OR s.id=:keep ORDER BY s.doc_no",
        lambda r: r[1],
    ),
    "ready_beams": (
        "SELECT id, beam_no, length, owner FROM beam WHERE status='Ready' OR id=:keep ORDER BY beam_no",
        lambda r: f"{r['beam_no']} ({r['length']} m, {r['owner']})",
    ),
    "job_orders": (
        "SELECT o.id, o.doc_no || ' - ' || coalesce(p.party_name, '') FROM job_order AS o "
        "LEFT JOIN party AS p ON p.id = o.party_id ORDER BY o.doc_no",
        lambda r: r[1],
    ),
}
