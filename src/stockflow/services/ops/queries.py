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
from stockflow.services.field_service import hidden, without
from stockflow.services.letterhead import letterhead
from stockflow.services.ops import sales
from stockflow.services.ops.base import ZERO, document_data, one
from stockflow.services.ops.finance import cheque_state
from stockflow.services.ops.processing import stage_balance
from stockflow.services.ops.purchase import open_bills
from stockflow.services.ops.receipt import still_at_processor
from stockflow.services.settings_service import read

__all__ = ["gatepass_status", "job_reconciliation", "limit_warning", "loom_board", "open_bills", "payables",
           "sizing_alerts", "work_date", "downtime", "stoppages", "stop_minutes"]  # fmt: skip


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


def sizing_alerts(conn: sqlite3.Connection, today: date) -> list[dict[str, Any]]:
    """Sizing Inputs still not closed after the Settings days (CC-06), oldest first."""
    days = read(conn, "sizing_open_alert_days")
    rows = conn.execute(
        "SELECT s.id, s.doc_no, s.doc_date, p.party_name FROM sizing_order AS s "
        "LEFT JOIN party AS p ON p.id = s.party_id WHERE s.status <> 'Closed' ORDER BY s.doc_date, s.doc_no"
    ).fetchall()
    aged = [dict(r) | {"days": (today - date.fromisoformat(r["doc_date"])).days} for r in rows]
    return [r for r in aged if r["days"] > days]


def limit_warning(conn: sqlite3.Connection, party_id: str, session: Session) -> str:
    party = one(conn, "SELECT credit_limit, party_name FROM party WHERE id=?", party_id)
    if not party or not party["credit_limit"]:
        return ""
    limit = Decimal(party["credit_limit"])
    threshold = read(conn, "supplier_limit_warn_at_pct")
    warn_at = limit * Decimal(threshold) / 100 if threshold else limit
    owed = -books.party_balance(conn, party_id)
    if owed <= warn_at:
        return ""
    if "balance" in hidden(conn, session, "payables") or "credit_limit" in hidden(conn, session, "party"):
        return f"the payable to {party['party_name']} would be above the limit"  # no hidden figure (PERM-13)
    return f"the payable to {party['party_name']} would be {display(owed)}, against a limit of {display(limit)}"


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
    notes = _debit_notes(conn, party_id, due_from, due_to) if not status else []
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
    for note in notes:  # negative lines: they reduce what we owe (FIN-04, FIN-19)
        totals["owed"] += note["balance"]
    names = hidden(conn, session, "payables")
    if "balance" in names:  # the totals would give it away (PERM-15)
        totals = {}
    return [without(row, names) for row in rows + notes], totals


def _debit_notes(
    conn: sqlite3.Connection, party_id: str | None, due_from: date | None, due_to: date | None
) -> list[dict[str, Any]]:
    """Total is the claim, Balance only the part no bill has taken (the rest is already off that bill)."""
    found = conn.execute(
        "SELECT d.id, d.doc_no, d.doc_date, d.party_id, d.data ->> 'amount' AS amount, p.party_name "
        "FROM document_live AS d LEFT JOIN party AS p ON p.id = d.party_id "
        "WHERE d.doc_type='debit_note' AND d.data ->> 'amount' IS NOT NULL ORDER BY d.doc_date, d.doc_no"
    ).fetchall()
    rows: list[dict[str, Any]] = []
    for note in found:
        on = date.fromisoformat(note["doc_date"])
        if (party_id and note["party_id"] != party_id) or (due_from and on < due_from) or (due_to and on > due_to):
            continue
        used = conn.execute("SELECT dsum(amount) FROM bill_allocation_live WHERE source_id=?", (note["id"],))
        amount = Decimal(note["amount"])
        rows.append(
            {
                "id": note["id"],
                "bill_no": note["doc_no"],
                "party_id": note["party_id"],
                "party_name": note["party_name"],
                "bill_date": note["doc_date"],
                "due_date": note["doc_date"],
                "total": -amount,
                "paid": ZERO,
                "balance": Decimal(used.fetchone()[0] or 0) - amount,
                "days_overdue": 0,
                "status": "Debit note",
                "overdue": False,
            }
        )
    return rows


def open_loads(conn: sqlite3.Connection, loom_id: str) -> list[dict[str, Any]]:
    """The beams on a loom now, first loaded first: one, or two on a double-beam loom (BR-25)."""
    rows = conn.execute(
        "SELECT * FROM beam_load WHERE loom_id=? AND finished_on IS NULL ORDER BY doc_date, doc_no", (loom_id,)
    )
    return [dict(r) for r in rows.fetchall()]


def load_weavers(conn: sqlite3.Connection, load_id: str, loom: dict[str, Any]) -> dict[str, list[str]]:
    """Weavers by shift recorded on the load; a load that records none (or saved before v3), or one moved to
    another loom by a Beam Transfer, has the loom's."""
    moved = conn.execute("SELECT 1 FROM beam_load WHERE id=? AND transfer_id IS NOT NULL", (load_id,)).fetchone()
    return (None if moved else document_data(conn, load_id).get("weavers")) or masters.loom_weavers(conn, loom)


def load_weaver(conn: sqlite3.Connection, load_id: str, loom: dict[str, Any], shift: str) -> str | None:
    """Who is put on a production row of this shift unless someone else is chosen."""
    return next(iter(load_weavers(conn, load_id, loom).get(shift, [])), None)


def _loom_events(conn: sqlite3.Connection, loom_id: str | None = None) -> list[dict[str, Any]]:
    """Loom Status records in the order things happened. One set by hand before the form (P5-36) has no time
    or reason: it takes the time it was typed."""
    out = []
    for row in conn.execute(
        "SELECT id, data, created_at FROM document_live WHERE doc_type='loom_state' "
        "AND (:loom IS NULL OR data ->> 'loom_id' = :loom)",
        {"loom": loom_id},
    ).fetchall():
        data = json.loads(row["data"])
        time = data.get("time") or f"{datetime.fromisoformat(row['created_at']).astimezone():%H:%M}"
        out.append(
            {
                "doc_id": row["id"],
                "loom_id": data["loom_id"],
                "state": data["state"],
                "reason": data.get("stop_reason"),
                "start": datetime.fromisoformat(f"{data['date']}T{time}"),
                "typed": row["created_at"],
            }
        )
    return sorted(out, key=lambda e: (e["loom_id"], e["start"], e["typed"]))


def loom_state_on(conn: sqlite3.Connection, loom_id: str, day: date) -> str | None:
    """The state the latest Loom Status record up to this day gives; None where there is none."""
    events = [e for e in _loom_events(conn, loom_id) if e["start"].date() <= day]
    return events[-1]["state"] if events else None


def _minutes(start: datetime, end: datetime) -> int:
    return max(int((end - start).total_seconds() // 60), 0)


def downtime(conn: sqlite3.Connection, now: datetime, loom_id: str | None = None) -> list[dict[str, Any]]:
    """Every Stopped or Repair spell (CC-21). It ends at the loom's next record; `end` is None while it is open.
    A new state or reason starts a new spell, so minutes stay with their reason."""
    events = _loom_events(conn, loom_id)
    out = []
    for event, after in zip(events, [*events[1:], None], strict=False):
        if event["state"] == "Running":
            continue
        end = after["start"] if after and after["loom_id"] == event["loom_id"] else None
        out.append(event | {"end": end, "minutes": _minutes(event["start"], min(end or now, now))})
    return out


def stoppages(conn: sqlite3.Connection, now: datetime) -> dict[str, dict[str, Any]]:
    """The looms down now, by loom: state and reason of the latest record, start of the whole stoppage (the last
    Stopped or Repair after Running) and its minutes so far. Read by the Loom Status Board."""
    out: dict[str, dict[str, Any]] = {}
    spells = downtime(conn, now)
    since = now
    for number, spell in enumerate(spells):
        before = spells[number - 1] if number else None
        joined = before and before["loom_id"] == spell["loom_id"] and before["end"] == spell["start"]
        since = since if joined else spell["start"]
        if spell["end"] is None:
            out[spell["loom_id"]] = {
                "state": spell["state"],
                "reason": spell["reason"],
                "since": since,
                "minutes": _minutes(since, now),
            }
    return out


def stop_minutes(
    conn: sqlite3.Connection, date_from: date, date_to: date, now: datetime
) -> dict[tuple[str, str | None], int]:
    """Downtime minutes by (loom, reason) from date_from to date_to, for the stop report (Part 13 §9.1)."""
    first = datetime.combine(date_from, datetime.min.time())
    last = min(datetime.combine(date_to, datetime.min.time()) + timedelta(days=1), now)
    out: dict[tuple[str, str | None], int] = {}
    for spell in downtime(conn, now):
        minutes = _minutes(max(spell["start"], first), min(spell["end"] or now, last))
        if minutes:
            key = (spell["loom_id"], spell["reason"])
            out[key] = out.get(key, 0) + minutes
    return out


def loom_board(conn: sqlite3.Connection, today: date) -> list[dict[str, Any]]:
    """One tile per loom (§2.7). Nothing here is typed or stored."""
    targets = read(conn, "efficiency_targets")
    tiles = []
    looms = conn.execute("SELECT * FROM loom WHERE active=1 ORDER BY loom_no, id").fetchall()
    for loom in map(dict, looms):
        beams, weavers = [], []
        for load in open_loads(conn, loom["id"]):
            beam = one(conn, "SELECT * FROM beam WHERE id=?", load["beam_id"])
            if beam is None:
                continue
            quality = one(conn, "SELECT * FROM quality WHERE id=?", beam["quality_id"])
            weavers.append(masters.weaver_names(conn, load_weavers(conn, load["id"], loom)))
            beams.append(
                {
                    "load_id": load["id"],
                    "beam_id": beam["id"],
                    "beam_no": beam["beam_no"],
                    "quality": quality["quality_name"] if quality else "",
                    "meters_left": books.stock_balance(conn, "on_loom", beam_id=beam["id"]),
                    "expected_finish": document_data(conn, load["id"]).get("expected_finish"),
                }
            )
        if not beams:
            weavers = [masters.weaver_names(conn, masters.loom_weavers(conn, loom))]
        if beams:
            status = "Running"
        else:
            used = conn.execute(
                "SELECT 1 FROM beam_load WHERE loom_id=:loom UNION ALL SELECT 1 FROM document_live "
                "WHERE doc_type='beam_transfer' AND data ->> 'loom_id'=:loom",
                {"loom": loom["id"]},
            ).fetchone()
            status = "Beam change" if used else "Idle"
        hand = _loom_events(conn, loom["id"])
        if hand and hand[-1]["state"] != "Running":
            status = hand[-1]["state"]
        today_rows = conn.execute(
            "SELECT meters FROM production_row WHERE loom_id=? AND doc_date=?", (loom["id"], today.isoformat())
        ).fetchall()
        last = one(
            conn,
            "SELECT id FROM production_row WHERE loom_id=? ORDER BY doc_date DESC, doc_no DESC",
            loom["id"],
        )
        efficiency = Decimal(document_data(conn, last["id"])["efficiency"]) if last else None
        target = loom["efficiency_target"] or targets.get(loom["loom_type"])
        tiles.append(
            {
                "loom_id": loom["id"],
                "loom_no": loom["loom_no"],
                "loom_type": loom["loom_type"],
                "status": status,
                "weaver": " / ".join(dict.fromkeys(w for w in weavers if w)),
                "beams": beams,  # one, or two on a double-beam loom
                "quality": ", ".join(dict.fromkeys(x["quality"] for x in beams)),
                "beam_no": ", ".join(x["beam_no"] for x in beams),
                "load_id": beams[0]["load_id"] if beams else None,  # the first loaded
                "meters_left": sum((x["meters_left"] for x in beams), ZERO) if beams else None,
                "today_meters": sum((Decimal(r[0]) for r in today_rows), ZERO),
                "last_efficiency": efficiency,
                "expected_finish": min((x["expected_finish"] for x in beams if x["expected_finish"]), default=None),
                "below_target": bool(target and efficiency is not None and efficiency < Decimal(target)),
            }
        )
    return tiles


def _unlogged_meters(conn: sqlite3.Connection, beam: dict[str, Any]) -> Decimal:
    """Cloth meters whose tana only Doffing recorded (Daily Production off)."""
    rows = conn.execute(
        "SELECT p.value ->> 'tana_posted' FROM document_live AS d, json_each(d.data, '$.beams') AS p "
        "WHERE d.doc_type='doffing' AND p.value ->> 'beam_id'=?",
        (beam["id"],),
    ).fetchall()
    tana = sum((Decimal(r[0]) for r in rows), ZERO)
    if not tana:
        return ZERO
    quality = one(conn, "SELECT tana_crimp_pct FROM quality WHERE id=?", beam["quality_id"]) or {}
    return (tana / (1 + Decimal(quality["tana_crimp_pct"]) / 100)).quantize(Decimal("0.000001"))


def _job_yarn(conn: sqlite3.Connection, order_id: str) -> tuple[Decimal, Decimal, Decimal]:
    """(yarn received, yarn not yet woven, meters woven) of an order."""
    received = held = ZERO
    for lot in conn.execute("SELECT id, total_lbs, doc_id FROM yarn_lot WHERE order_id=?", (order_id,)).fetchall():
        if lot["id"] != lot["doc_id"]:  # a BE-yarn lot (Beam Finished) is yarn already counted as received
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
        woven += _unlogged_meters(conn, beam)
    return received, held, woven


def job_held(conn: sqlite3.Connection, order_id: str) -> tuple[Decimal, Decimal]:
    """(yarn lbs, woven cloth m) of the client still with us; the order cannot close while any is left (BR-30)."""
    held = _job_yarn(conn, order_id)[1]
    cloth = ZERO
    for beam in conn.execute("SELECT id FROM beam WHERE order_id=?", (order_id,)).fetchall():
        held += books.stock_balance(conn, "on_loom_bana", beam_id=beam["id"])
    thans = conn.execute(  # each than once, also one woven on two of the order's beams (CC-14)
        "SELECT t.id FROM than AS t WHERE EXISTS (SELECT 1 FROM beam AS b WHERE b.order_id=? "
        "AND b.id IN (t.beam_id, t.prev_beam_id))",
        (order_id,),
    )
    for than in thans.fetchall():
        cloth += books.stock_balance(conn, "grey_cloth", than_id=than["id"], owner="client")
    return held.quantize(Decimal("0.000001")), cloth


def job_reconciliation(conn: sqlite3.Connection, order_id: str) -> dict[str, Any]:
    """Received = in cloth + returned + held + wastage (F-35, INV-R7)."""
    order = one(conn, "SELECT * FROM job_order WHERE id=?", order_id)
    if order is None:
        raise ValueError("no such order")
    quality = one(conn, "SELECT * FROM quality WHERE id=?", order["quality_id"]) or {}
    values = masters.quality_values(quality)
    received, held, woven = _job_yarn(conn, order_id)
    in_cloth = woven * (values.get("tana_lbs_m", ZERO) + values.get("bana_lbs_m", ZERO))
    returned = sum(
        (
            Decimal(r[0])
            for r in conn.execute(
                "SELECT data ->> 'lbs' FROM document_live WHERE doc_type='client_yarn_return' "
                "AND data ->> 'order_id'=?",
                (order_id,),
            )
        ),
        ZERO,
    )
    wasted, pct = ZERO, ZERO
    if received != held:
        wasted, pct = formulas.jobwork_wastage(received, in_cloth, returned, held)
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
        "returned": returned,
        "held": held,
        "wastage": wasted,
        "wastage_pct": pct,
        "over_allowed": pct > Decimal(order["wastage_pct"]),
    }


def _printed(conn: sqlite3.Connection, session: Session, screen: str, slip: dict[str, Any]) -> dict[str, Any]:
    """A field the Owner hid is blank on paper (PERM-13). Defaults leave a print as it was."""
    names = hidden(conn, session, screen, ruled_only=True)
    keys = {"party": "party_id", "quality": "quality_id", "process": "process_type_id", "design": "design_id"}
    return {k: "" if keys.get(k, k) in names else v for k, v in slip.items()} | (
        {"lots": [without(lot, names) for lot in slip["lots"]]} if "lots" in slip else {}
    )


def sizing_challan(conn: sqlite3.Connection, session: Session, doc_id: str) -> dict[str, Any] | None:
    """What goes on the paper with the yarn (§2.3): no rate or bill. None for a cancelled entry."""
    doc = one(conn, "SELECT doc_no, doc_date, party_id, data FROM document_live WHERE id=?", doc_id)
    if doc is None:
        return None
    data = json.loads(doc["data"])
    party = one(conn, "SELECT party_name FROM party WHERE id=?", doc["party_id"])
    quality = one(conn, "SELECT quality_name FROM quality WHERE id=?", data["quality_id"])
    lots = []
    for line in data.get("lines") or [data]:  # a version 2 entry has its one lot in the header
        lot = one(conn, "SELECT lot_no, yarn_type, count FROM yarn_lot WHERE id=?", line["lot_id"]) or {}
        lots.append(lot | {"bags": line.get("bags") or "0", "weight": line["weight"]})
    keys = ("bags", "weight", "ends", "beam_length", "beams", "vehicle_no", "driver_name")
    slip = {k: data.get(k) or "" for k in keys} | {
        **letterhead(conn),
        "doc_no": doc["doc_no"],
        "date": f"{date.fromisoformat(doc['doc_date']):%d-%m-%Y}",
        "party": party["party_name"] if party else "",
        "quality": quality["quality_name"] if quality else "",
        "lots": lots,
    }
    return _printed(conn, session, "sizing_input", slip)


def waste_slip(conn: sqlite3.Connection, session: Session, doc_id: str) -> dict[str, Any] | None:
    """What goes on the paper of a saved Waste Sale. None for a cancelled entry."""
    doc = one(conn, "SELECT doc_no, doc_date, party_id, data FROM document_live WHERE id=?", doc_id)
    if doc is None:
        return None
    data = json.loads(doc["data"])
    party = one(conn, "SELECT party_name FROM party WHERE id=?", doc["party_id"])
    keys = ("weight", "rate", "amount", "vehicle_no", "gatepass_no")
    slip = {k: data.get(k) or "" for k in keys} | {
        **letterhead(conn),
        "doc_no": doc["doc_no"],
        "date": f"{date.fromisoformat(doc['doc_date']):%d-%m-%Y}",
        "party": party["party_name"] if party else "",
    }
    return _printed(conn, session, "waste_sale", slip)


def return_challan(conn: sqlite3.Connection, session: Session, doc_id: str) -> dict[str, Any] | None:
    """What goes on the paper with yarn sent back (§2.2): no rate or amount. None for a cancelled entry."""
    doc = one(conn, "SELECT doc_no, doc_date, party_id, data FROM document_live WHERE id=?", doc_id)
    if doc is None:
        return None
    data = json.loads(doc["data"])
    party = one(conn, "SELECT party_name FROM party WHERE id=?", doc["party_id"])
    entry = one(conn, "SELECT doc_no FROM document WHERE id=?", data["entry_id"])
    keys = ("lot_no", "bags", "lbs", "return_reason", "vehicle_no", "driver_name")
    slip = {k: data.get(k) or "" for k in keys} | {
        **letterhead(conn),
        "doc_no": doc["doc_no"],
        "date": f"{date.fromisoformat(doc['doc_date']):%d-%m-%Y}",
        "party": party["party_name"] if party else "",
        "entry_no": entry["doc_no"] if entry else "",
    }
    return _printed(conn, session, "yarn_return", slip)


def cloth_to_send(
    conn: sqlite3.Connection, stages: list[str] | None = None, keep: list[str] | None = None
) -> list[tuple[str, str]]:
    """(id, label) of the thans and printed lots in stock; `keep` = the items of the entry being edited."""
    names = dict(conn.execute("SELECT id, quality_name FROM quality").fetchall())
    out = []
    for stage, sql in (
        ("Grey", "SELECT id, than_no AS no, grade, quality_id, owner FROM than ORDER BY doc_date, than_no"),
        (
            "Printed",
            "SELECT id, lot_no AS no, grade, quality_id, owner FROM processed_lot WHERE kind='printed' "
            "ORDER BY doc_date, lot_no",
        ),
    ):
        for row in conn.execute(sql).fetchall():
            kept = row["id"] in (keep or [])
            have = stage_balance(conn, stage, row["id"], row["owner"])
            if kept or (have > 0 and (stages is None or stage in stages)):
                left = "" if have <= 0 else f" · {display(have)} m"
                owner = " · client" if row["owner"] == "client" else ""
                grade = f" {row['grade'] or ''}".rstrip()
                out.append((row["id"], f"{row['no']}{left}{grade} · {names.get(row['quality_id'], '')}{owner}"))
    return out


def issue_qualities(conn: sqlite3.Connection, issue_id: str | None, keep: str | None = None) -> list[tuple[str, str]]:
    """The qualities of an issue's cloth that are still at the processor."""
    lines = document_data(conn, issue_id).get("lines") if issue_id else None
    ids = [
        x["quality_id"]
        for x in lines or []
        if x["quality_id"] == keep or still_at_processor(conn, issue_id or "", x, _item_owner(conn, x)) > 0
    ]
    names = dict(conn.execute("SELECT id, quality_name FROM quality").fetchall())
    return [(x, names.get(x, "")) for x in dict.fromkeys(ids)]


def _item_owner(conn: sqlite3.Connection, line: dict[str, Any]) -> str:
    table = "than" if line["stage"] == "Grey" else "processed_lot"
    row = one(conn, f"SELECT owner FROM {table} WHERE id=?", line["item_id"])  # noqa: S608
    return str(row["owner"]) if row else "own"


def grey_thans_in_stock(conn: sqlite3.Connection) -> int:
    rows = conn.execute(
        "SELECT dsum(quantity) AS total FROM stock_movement_live WHERE place='grey_cloth' GROUP BY than_id"
    )
    return sum(Decimal(r["total"]) > 0 for r in rows.fetchall())


def processing_challan(conn: sqlite3.Connection, session: Session, doc_id: str) -> dict[str, Any] | None:
    """What goes with the cloth to the processor (Part 7 §3.1): no rate or cost. None for a cancelled entry."""
    doc = one(conn, "SELECT doc_no, doc_date, party_id, data FROM document_live WHERE id=?", doc_id)
    if doc is None:
        return None
    data = json.loads(doc["data"])

    def name(table: str, column: str, record_id: Any) -> str:
        row = one(conn, f"SELECT {column} AS v FROM {table} WHERE id=?", record_id)  # noqa: S608
        return str(row["v"]) if row else ""

    back = data.get("expected_back")
    slip = {
        **letterhead(conn),
        "doc_no": doc["doc_no"],
        "date": f"{date.fromisoformat(doc['doc_date']):%d-%m-%Y}",
        "party": name("party", "party_name", doc["party_id"]),
        "process": name("process_type", "name", data["process_type_id"]),
        "design": name("design", "design_no", data.get("design_id")),
        "colour_way": data.get("colour_way") or "",
        "expected_back": f"{date.fromisoformat(back):%d-%m-%Y}" if back else "",
        "meters": data["meters"],
        "vehicle_no": data.get("vehicle_no") or "",
        "driver_name": data.get("driver_name") or "",
        "lots": [
            {"item_no": x["item_no"], "quality_id": name("quality", "quality_name", x["quality_id"]),
             "grade": x["grade"] or "", "meters": x["meters"]}
            for x in data["lines"]
        ],
    }  # fmt: skip
    return _printed(conn, session, "process_issue", slip)


def client_lots(conn: sqlite3.Connection, order_id: str | None, keep: str | None = None) -> list[tuple[str, str]]:
    """The order's lots with yarn of the client still in our stores."""
    out = []
    for lot in conn.execute(
        "SELECT id, lot_no, use FROM yarn_lot WHERE order_id=? ORDER BY lot_no", (order_id,)
    ).fetchall():
        have = sum(
            (books.stock_balance(conn, p, lot_id=lot["id"], owner="client") for p in ("tana_store", "bana_store")), ZERO
        )
        if have > 0 or lot["id"] == keep:
            out.append((lot["id"], f"{lot['lot_no']} ({lot['use']}, {display(have)} Pounds)"))
    return out


# -- dropdown lists ----------------------------------------------------------
def return_entries(conn: sqlite3.Connection, party_id: str | None, keep: str | None = None) -> list[tuple[str, str]]:
    """This supplier's Bora Entries of our own yarn that still have some in store (§2.2). `keep` = the saved one."""
    found = conn.execute(
        "SELECT id, doc_no, doc_date FROM document WHERE id=:keep OR (doc_type='bora_entry' AND party_id=:party "
        "AND id IN (SELECT id FROM document_live) AND data ->> 'owner' = 'own') ORDER BY doc_date, doc_no",
        {"keep": keep, "party": party_id},
    ).fetchall()
    return [
        (r["id"], f"{r['doc_no']} {date.fromisoformat(r['doc_date']):%d-%m-%Y}")
        for r in found
        if r["id"] == keep or return_lots(conn, r["id"])
    ]


def return_lots(conn: sqlite3.Connection, entry_id: str | None, keep: str | None = None) -> list[tuple[str, str]]:
    """The lots of a Bora Entry with a balance in store."""
    out = []
    lots = conn.execute(
        "SELECT id, lot_no, use, yarn_type, count FROM yarn_lot WHERE doc_id=? AND owner='own' ORDER BY lot_no",
        (entry_id,),
    )
    for lot in lots.fetchall():
        place = "tana_store" if lot["use"] == "Tana" else "bana_store"
        balance = books.stock_balance(conn, place, lot_id=lot["id"], owner="own")
        if balance > 0 or lot["id"] == keep:
            label = f"{lot['lot_no']} {lot['yarn_type']} {lot['count']}s ({display(balance)} Pounds)"
            out.append((lot["id"], label))
    return out


def beams_on(conn: sqlite3.Connection, loom_id: str | None, keep: str | None = None) -> list[tuple[str, str]]:
    """The beams on this loom, for Production and Doffing to say which. `keep` = the beam of a saved entry."""
    rows = conn.execute(
        "SELECT b.id, b.beam_no FROM beam AS b WHERE b.id=? OR b.id IN "
        "(SELECT beam_id FROM beam_load WHERE loom_id=? AND finished_on IS NULL) ORDER BY b.beam_no",
        (keep, loom_id),
    )
    return [(r[0], r[1]) for r in rows.fetchall()]


def beams_before(conn: sqlite3.Connection, loom_id: str | None, keep: str | None = None) -> list[tuple[str, str]]:
    """The beam(s) this loom ran just before what is on it now, for a than that crosses the change (CC-14)."""
    rows = conn.execute(
        "SELECT b.id, b.beam_no FROM beam AS b WHERE b.id=:keep OR b.id IN (SELECT o.beam_id FROM beam_load AS o "
        "WHERE o.loom_id=:loom AND o.finished_on = (SELECT max(f.finished_on) FROM beam_load AS f, beam_load AS n "
        "WHERE f.loom_id=:loom AND n.loom_id=:loom AND n.finished_on IS NULL AND f.finished_on <= n.since)) "
        "ORDER BY b.beam_no",
        {"keep": keep, "loom": loom_id},
    )
    return [(r[0], r[1]) for r in rows.fetchall()]


def bana_lots_for(
    conn: sqlite3.Connection, loom_id: str | None, keep: str | None = None, beam_id: str | None = None
) -> list[tuple[str, str]]:
    """Bana lots of the count and owner of the beam(s) on this loom (BR-27, CC-12); `beam_id` narrows to one."""
    beams = conn.execute(
        "SELECT q.bana_count, b.owner, b.owner_party_id, b.id FROM beam_load AS l JOIN beam AS b ON b.id = l.beam_id "
        "JOIN quality AS q ON q.id = b.quality_id WHERE l.loom_id=? AND l.finished_on IS NULL",
        (loom_id,),
    ).fetchall()
    fits = set()
    for beam in [x for x in beams if x["id"] == beam_id] or beams:
        for lot in conn.execute(
            "SELECT id, count FROM yarn_lot WHERE use='Bana' AND owner=? AND owner_party_id IS ?",
            (beam["owner"], beam["owner_party_id"]),
        ):
            if Decimal(lot["count"]) == Decimal(beam["bana_count"]):
                fits.add(lot["id"])
    return [(key, label) for key, label in choices(conn, "bana_lots", keep=keep) if key in fits or key == keep]


def choices(
    conn: sqlite3.Connection, key: str, keep: str | None = None, on: date | None = None
) -> list[tuple[str, str]]:
    """(id, label) pairs for a document's dropdown. `keep` = the saved value of an entry being edited, `on` = the
    entry's date where a choice depends on it."""
    if key == "tana_lots" or key == "bana_lots":
        place = "tana_store" if key == "tana_lots" else "bana_store"
        out = []
        use = place[:4].title()
        lots = conn.execute(
            "SELECT id, lot_no FROM yarn_lot WHERE use=? OR id IN (SELECT data ->> 'lot_id' FROM document_live "
            "WHERE doc_type='use_change' AND data ->> 'to_use'=?) ORDER BY lot_no",
            (use, use),
        )
        for lot in lots.fetchall():
            balance = books.stock_balance(conn, place, lot_id=lot["id"])
            if balance > 0 or lot["id"] == keep:
                out.append((lot["id"], f"{lot['lot_no']} ({display(balance)} Pounds)"))
        return out
    if key == "cheques":  # cheques whose status may still change
        rows = conn.execute(
            "SELECT id, doc_no, data ->> 'cheque_no', data ->> 'amount' FROM document_live "
            "WHERE doc_type IN ('payment', 'receipt') AND data ->> 'mode'='Cheque' ORDER BY doc_date, doc_no"
        ).fetchall()
        return [
            (r[0], f"{r[1]} cheque {r[2]} ({display(Decimal(r[3] or 0))})")
            for r in rows
            if r[0] == keep or cheque_state(conn, r[0])[0] in ("Pending", "Deposited", "Cleared")
        ]
    if key in sales.CHOICES:
        return sales.choices(conn, key, keep)
    if key.startswith("list:"):  # the Lists master (BR-88)
        return masters.list_options(conn, key.removeprefix("list:"), keep)
    if key in ("free_looms", "running_looms"):
        busy = dict(conn.execute("SELECT loom_id, count(*) FROM beam_load WHERE finished_on IS NULL GROUP BY loom_id"))
        looms = conn.execute("SELECT id, loom_no, active, double_beam FROM loom ORDER BY loom_no").fetchall()

        def fits(loom: sqlite3.Row) -> bool:
            on = busy.get(loom["id"], 0)
            return on > 0 if key == "running_looms" else on < (2 if loom["double_beam"] else 1)

        if key == "free_looms":  # a loom in Repair takes no beam (§2.6)
            day = on or date.today()  # the save checks the same day
            looms = [r for r in looms if r["id"] == keep or loom_state_on(conn, r["id"], day) != "Repair"]
        return [(r["id"], r["loom_no"]) for r in looms if (r["active"] and fits(r)) or r["id"] == keep]
    if key == "all_lots":  # Stock Adjustment: any lot, even one that is empty, may be counted
        every = conn.execute("SELECT id, lot_no, use FROM yarn_lot ORDER BY lot_no").fetchall()
        return [(r["id"], f"{r['lot_no']} ({r['use']})") for r in every]
    if key == "cloth_to_send":
        return cloth_to_send(conn)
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
    "looms": _named("loom", "loom_no"),
    "process_types": _named("process_type", "name"),
    "open_issues": (
        "SELECT d.id, d.doc_no || ' - ' || coalesce(p.party_name, '') FROM document_live AS d "
        "LEFT JOIN party AS p ON p.id = d.party_id WHERE d.doc_type='process_issue' AND (d.id=:keep OR NOT EXISTS "
        "(SELECT 1 FROM document_live AS r WHERE r.doc_type='process_receipt' AND r.data ->> 'issue_id' = d.id "
        "AND r.data ->> 'close' = 1)) ORDER BY d.doc_no",
        lambda r: r[1],
    ),
    "processors": _party("'Printer', 'Packer', 'Other Processor'"),
    "designs": (
        "SELECT id, design_no || ' ' || name FROM design WHERE active=1 OR id=:keep ORDER BY design_no",
        lambda r: r[1],
    ),
    "packing_specs": _named("packing_spec", "name"),
    "open_job_orders": (
        "SELECT o.id, o.doc_no FROM job_order AS o WHERE o.id=:keep OR NOT EXISTS (SELECT 1 FROM document AS d "
        "WHERE d.id=o.id AND d.data ->> 'closed' = 1) ORDER BY o.doc_no",
        lambda r: r[1],
    ),
    "client_thans": (
        "SELECT t.id, t.than_no FROM than AS t WHERE t.id=:keep OR (t.owner='client' AND EXISTS "
        "(SELECT 1 FROM stock_movement_live AS m WHERE m.than_id=t.id AND m.place='grey_cloth' "
        "GROUP BY m.than_id HAVING CAST(dsum(m.quantity) AS REAL) > 0)) "
        "UNION ALL SELECT p.id, p.lot_no FROM processed_lot AS p WHERE p.id=:keep OR (p.owner='client' AND EXISTS "
        "(SELECT 1 FROM stock_movement_live AS m WHERE coalesce(m.printed_lot_id, m.packed_lot_id, m.fent_lot_id)=p.id "
        "AND m.place IN ('printed', 'packed', 'fents') "
        "GROUP BY coalesce(m.printed_lot_id, m.packed_lot_id, m.fent_lot_id) "
        "HAVING CAST(dsum(m.quantity) AS REAL) > 0)) ORDER BY 2",
        lambda r: r[1],
    ),
    "processed_lots": ("SELECT id, lot_no FROM processed_lot ORDER BY doc_date, lot_no", lambda r: r[1]),
    "issue_items": (
        "SELECT DISTINCT i.value ->> 'item_id', d.doc_no || ' - ' || (i.value ->> 'item_no') FROM document_live AS d, "
        "json_each(d.data, '$.lines') AS i WHERE d.doc_type='process_issue' ORDER BY 2",
        lambda r: r[1],
    ),
    "all_lots": ("SELECT id, lot_no FROM yarn_lot ORDER BY doc_date, lot_no", lambda r: r[1]),
    "stock_thans": (
        "SELECT t.id, t.than_no || ' ' || coalesce(t.grade, '') FROM than AS t WHERE t.id=:keep OR EXISTS "
        "(SELECT 1 FROM stock_movement_live AS m WHERE m.than_id=t.id AND m.place='grey_cloth' "
        "GROUP BY m.than_id HAVING CAST(dsum(m.quantity) AS REAL) > 0) ORDER BY t.doc_date, t.than_no",
        lambda r: r[1],
    ),
    "waste_owners": (
        "SELECT 'own', 'Own' UNION ALL SELECT id, party_name FROM party "
        "WHERE (active=1 AND roles LIKE '%Job Work Client%') OR id=:keep",
        lambda r: r[1],
    ),
    "own_bana_lots": (
        "SELECT id, lot_no FROM yarn_lot WHERE (use='Bana' AND owner='own') OR id=:keep ORDER BY doc_date, lot_no",
        lambda r: r[1],
    ),
    "packed_lots": (
        "SELECT l.id, l.lot_no FROM processed_lot AS l WHERE l.kind='packed' AND (l.id=:keep OR EXISTS "
        "(SELECT 1 FROM stock_movement_live AS m WHERE m.packed_lot_id=l.id GROUP BY m.packed_lot_id "
        "HAVING CAST(dsum(m.quantity) AS REAL) > 0)) ORDER BY l.doc_date, l.lot_no",
        lambda r: r[1],
    ),
    "suppliers": _party("'Supplier', 'Job Work Client'"),
    "sizers": _party("'Sizing Unit'"),
    "clients": _party("'Job Work Client'"),
    "beam_senders": _party("'Supplier', 'Sizing Unit', 'Job Work Client'"),
    "parties": ("SELECT id, party_name FROM party WHERE active=1 OR id=:keep ORDER BY party_name", lambda r: r[1]),
    "accounts": _named("account", "name"),
    "expense_heads": _named("expense_head", "name"),
    "qualities": _named("quality", "quality_name"),
    "employees": _named("employee", "name"),
    "advances": (
        "SELECT d.id, d.doc_no || ' - ' || coalesce(e.name, '') FROM document AS d "
        "LEFT JOIN employee AS e ON e.id = d.data ->> 'employee_id' "
        "WHERE (d.status='active' AND d.doc_type='advance') OR d.id=:keep ORDER BY d.doc_date, d.doc_no",
        lambda r: r[1],
    ),
    "earning_entries": (
        "SELECT id, doc_no FROM document WHERE (status='active' AND doc_type IN ('doffing', 'beam_loading', "
        "'production', 'inhouse_packing', 'unpack')) OR id=:keep ORDER BY doc_date DESC, doc_no DESC",
        lambda r: r[1],
    ),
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
        "JOIN document AS d ON d.id = o.id LEFT JOIN party AS p ON p.id = o.party_id "
        "WHERE coalesce(d.data ->> 'closed', 0) = 0 OR o.id=:keep ORDER BY o.doc_no",
        lambda r: r[1],
    ),
}
