"""Beam Loading, Beam Finished, Daily Production, Doffing, loom state and Job Work Orders (PRD Part 5 §2.4-2.8)."""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books, masters
from stockflow.services.ops import queries
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    choice,
    document_data,
    need,
    need_party,
    number,
    one,
    q6,
    s,
    text,
)
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read
from stockflow.sync.outbox import utc_now

STOP_REASONS = (
    "Warp break", "Weft break", "Beam change", "Power cut", "No weaver", "Mechanical", "Air pressure", "Other",
)  # fmt: skip
GRADES = ("A", "B", "Rag")
LOOM_STATES = ("Running", "Stopped", "Repair")


def current_load(conn: sqlite3.Connection, loom_id: str) -> dict[str, Any] | None:
    return one(conn, "SELECT * FROM beam_load WHERE loom_id=? AND finished_on IS NULL ORDER BY doc_date", loom_id)


def _running(ctx: Context, loom_id: Any) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """(loom, load, beam, quality) of a loom that has a beam on it."""
    loom = need(ctx.conn, "loom", loom_id, "loom_id")
    load = current_load(ctx.conn, loom["id"])
    if load is None:
        raise ValidationError("loom_id", "there is no beam on this loom")
    if ctx.on.isoformat() < load["doc_date"]:
        raise ValidationError("date", "is before the beam was loaded")
    beam = need(ctx.conn, "beam", load["beam_id"], "loom_id")
    quality = need(ctx.conn, "quality", beam["quality_id"], "quality_id")
    return loom, load, beam, quality


def _whose(beam: dict[str, Any]) -> dict[str, Any]:
    return {"owner": beam["owner"], "owner_party_id": beam["owner_party_id"]}


def bana_waste_due(conn: sqlite3.Connection, load_id: str) -> tuple[list[tuple[str, Decimal]], list[str]]:
    """(lot, lbs) still to be moved to waste for a beam, and the production entries that covers."""
    covered = {
        r[0]
        for r in conn.execute(
            "SELECT w.value FROM document_live AS d, json_each(d.data, '$.waste_rows') AS w"
        ).fetchall()
    }
    rows = conn.execute(
        "SELECT d.id, d.data FROM document_live AS d WHERE d.doc_type='production' AND d.data ->> 'load_id'=? "
        "ORDER BY d.id",
        (load_id,),
    ).fetchall()
    lots: dict[str, Decimal] = {}
    ids = []
    for row in rows:
        if row["id"] in covered:
            continue
        data = json.loads(row["data"])
        ids.append(row["id"])
        if data["bana_lot_id"]:
            lot = data["bana_lot_id"]
            lots[lot] = lots.get(lot, ZERO) + Decimal(data["bana_lbs"]) - Decimal(data["bana_expected"])
    return [(lot, lbs) for lot, lbs in sorted(lots.items()) if lbs > 0], ids


def _post_bana_waste(p: Posting, source: str, due: list[tuple[str, Decimal]], beam: dict[str, Any]) -> None:
    for lot_id, lbs in due:
        p.movement(source, "waste", lbs, "lbs", lot_id=lot_id, waste_source="bana", **_whose(beam))


class BeamLoading(DocType):
    name, title, menu, series = "beam_loading", "Beam Loading", "operations.beam_loading", "beam_loading"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom = need(conn, "loom", data.get("loom_id"), "loom_id")
        if current_load(conn, loom["id"]):
            raise ValidationError("loom_id", "this loom already has a beam")
        beam = need(conn, "beam", data.get("beam_id"), "beam_id")
        if beam["status"] != "Ready":
            raise ValidationError("beam_id", f"the beam is {beam['status'].lower()}, not ready")
        fitter = data.get("fitter_id") or None
        if fitter:
            need(conn, "employee", fitter, "fitter_id")
        quality = need(conn, "quality", beam["quality_id"], "quality_id")
        length = Decimal(beam["length"])
        cloth = formulas.cloth_from_beam(length, Decimal(quality["tana_crimp_pct"]) / 100)
        per_day = masters.loom_speed(conn, loom, quality["id"]).get("expected_m_day")
        finish = ctx.on + timedelta(days=math.ceil(cloth / per_day)) if per_day else None
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "beam_id": beam["id"],
            "fitter_id": fitter,
            "expected_finish": finish.isoformat() if finish else None,
        }

        def post(p: Posting) -> None:
            p.movement("beam_load", "beams_ready", -1, "beam", beam_id=beam["id"], **_whose(beam))
            p.movement("beam_load", "on_loom", length, "m", beam_id=beam["id"], loom_id=loom["id"], **_whose(beam))

        return Built(out, post, uses=[f"beam:{beam['id']}"], creates=[f"load:{ctx.doc_id}"])


class BeamFinish(DocType):
    name, title, menu = "beam_finish", "Beam Finished", "operations.beam_loading"

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        return need(ctx.conn, "beam_load", data.get("load_id"), "load_id")["doc_no"]

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        load = need(conn, "beam_load", data.get("load_id"), "load_id")
        if load["finished_on"]:
            raise ValidationError("load_id", "this beam is already finished")
        if ctx.on.isoformat() < load["doc_date"]:
            raise ValidationError("date", "is before the beam was loaded")
        beam = need(conn, "beam", load["beam_id"], "load_id")
        left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        waste = q6(max(left, ZERO) * Decimal(beam["yarn_lbs"]) / Decimal(beam["length"]))
        due, rows = bana_waste_due(conn, load["id"])
        out = {
            "date": ctx.on.isoformat(),
            "load_id": load["id"],
            "loom_id": load["loom_id"],
            "beam_id": beam["id"],
            "meters_left": s(left),
            "waste_lbs": s(waste),
            "waste_rows": rows,
        }

        def post(p: Posting) -> None:
            if left:
                p.movement(
                    "beam_finished", "on_loom", -left, "m", beam_id=beam["id"], loom_id=load["loom_id"], **_whose(beam)
                )
            if waste:
                p.movement(
                    "beam_finished", "waste", waste, "lbs", beam_id=beam["id"], waste_source="beam_ends",
                    **_whose(beam),
                )  # fmt: skip
            _post_bana_waste(p, "beam_finished", due, beam)

        uses = [f"load:{load['id']}", *(f"prod:{r}" for r in rows)]
        return Built(out, post, uses=uses, creates=[f"finish:{load['id']}"])


class Production(DocType):
    name, title, menu, series = "production", "Daily Production", "operations.daily_production", "production"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom, load, beam, quality = _running(ctx, data.get("loom_id"))
        shifts = {x["name"]: Decimal(x["hours"]) for x in read(conn, "shifts")}
        shift = choice(data, "shift", tuple(shifts))
        hours = shifts[shift]
        if conn.execute(
            "SELECT 1 FROM production_row WHERE loom_id=? AND doc_date=? AND shift=?",
            (loom["id"], ctx.on.isoformat(), shift),
        ).fetchone():
            raise ValidationError("shift", f"{loom['loom_no']} already has an entry for this date and shift")
        weaver = data.get("weaver_id") or loom["default_weaver_id"]
        if weaver:
            need(conn, "employee", weaver, "weaver_id")
        meters = number(data, "meters")
        rpm, ppi = Decimal(loom["rpm"]), Decimal(quality["ppi"])
        max_m = q6(formulas.max_meters_per_hour(rpm, ppi) * hours)
        if meters > max_m:
            raise ValidationError("meters", f"the loom cannot make more than {display(max_m)} meters in this shift")
        stop = number(data, "stop_min", default="0")
        if stop > hours * 60:
            raise ValidationError("stop_min", "is longer than the shift")
        reason = choice(data, "stop_reason", STOP_REASONS) if stop else None
        counter = number(data, "pick_counter", default="0")
        values = masters.quality_values(quality)
        crimp = Decimal(quality["tana_crimp_pct"]) / 100
        tana_used = q6(meters * (1 + crimp))
        expected = q6(meters * values["bana_lbs_m"])
        bana = number(data, "bana_lbs", default="0")
        lot = None
        if bana or data.get("bana_lot_id"):
            lot = need(conn, "yarn_lot", data.get("bana_lot_id"), "bana_lot_id")
            if lot["use"] != "Bana":
                raise ValidationError("bana_lot_id", "is not bana yarn")
            if Decimal(lot["count"]) != Decimal(quality["bana_count"]):
                raise ValidationError("bana_lot_id", f"the count is not the beam's bana count {quality['bana_count']}")
            if (lot["owner"], lot["owner_party_id"]) != (beam["owner"], beam["owner_party_id"]):
                raise ValidationError("bana_lot_id", "the yarn has a different owner from the beam")
            balance = books.stock_balance(conn, "bana_store", lot_id=lot["id"])
            if bana > balance:
                raise ValidationError("bana_lbs", f"more than the lot balance ({display(balance)} lbs)")
        alert = Decimal(read(conn, "bana_wastage_alert_pct")) / 100
        issued, needed = bana, expected  # PRD §2.5: "for this beam", not this shift alone (PD-01)
        for row in conn.execute(
            "SELECT data FROM document_live WHERE doc_type='production' AND data ->> 'load_id'=? AND id<>?",
            (load["id"], ctx.doc_id),
        ):
            other = json.loads(row["data"])
            issued, needed = issued + Decimal(other["bana_lbs"]), needed + Decimal(other["bana_expected"])
        if bana and issued > needed * (1 + alert):
            ctx.warnings.append(
                f"bana issued for this beam is {display(issued)} lbs, more than the {display(needed)} lbs "
                "expected (bana over-use)"
            )
        left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        if tana_used > left:
            ctx.warnings.append("these meters are more than the beam has left")
        at_entry = read(conn, "bana_wastage_posting") == "entry"
        running = None
        if stop < hours * 60:
            running = formulas.running_efficiency_pct(meters, rpm, ppi, hours * 60, stop)
        out = {
            "date": ctx.on.isoformat(),
            "shift": shift,
            "hours": s(hours),
            "loom_id": loom["id"],
            "load_id": load["id"],
            "beam_id": beam["id"],
            "quality_id": quality["id"],
            "weaver_id": weaver,
            "pick_counter": s(counter),
            "meters": s(meters),
            "bana_lot_id": lot["id"] if lot else None,
            "bana_lbs": s(bana),
            "bana_expected": s(expected),
            "stop_min": s(stop),
            "stop_reason": reason,
            "max_meters": s(max_m),
            "efficiency": s(formulas.efficiency_pct(meters, rpm, ppi, hours)),
            "running_efficiency": s(running),
            "picks": s(formulas.picks_for_pay(meters, ppi, read(conn, "pick_rate_unit"))),
            "tana_used": s(tana_used),
            "waste_rows": [ctx.doc_id] if at_entry else [],
        }

        def post(p: Posting) -> None:
            if bana and lot:
                p.movement("production", "bana_store", -bana, "lbs", lot_id=lot["id"], **_whose(beam))
            if tana_used:
                p.movement(
                    "production", "on_loom", -tana_used, "m", beam_id=beam["id"], loom_id=loom["id"], **_whose(beam)
                )
            if at_entry and lot and bana > expected:
                _post_bana_waste(p, "production", [(lot["id"], bana - expected)], beam)

        uses = [f"load:{load['id']}"] + ([f"lot:{lot['id']}"] if lot else [])
        return Built(out, post, uses=uses, creates=[f"prod:{ctx.doc_id}"])


class Doffing(DocType):
    name, title, menu, series = "doffing", "Doffing", "operations.doffing", "than"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom, load, beam, quality = _running(ctx, data.get("loom_id"))
        meters = number(data, "meters", positive=True)
        grade = choice(data, "grade", GRADES, "A")
        weight = number(data, "weight_kg", default="0")
        measured = None
        if weight:
            measured = q6(weight * 1000 / (meters * Decimal(quality["width_in"]) * formulas.METERS_PER_INCH))
            target = masters.quality_values(quality)["gsm"]
            if abs(measured - target) / target * 100 > Decimal(read(conn, "gsm_alert_pct")):
                ctx.warnings.append(f"measured GSM {display(measured, 0)} is off the quality GSM {display(target, 0)}")
        last = conn.execute(
            "SELECT max(doc_date) FROM than WHERE load_id=? AND doc_date <= ?", (load["id"], ctx.on.isoformat())
        ).fetchone()[0]
        lots = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT bana_lot_id FROM production_row WHERE load_id=? AND bana_lot_id IS NOT NULL "
                "AND doc_date >= ? AND doc_date <= ? ORDER BY bana_lot_id",
                (load["id"], last or "", ctx.on.isoformat()),
            )
        ]
        due: list[tuple[str, Decimal]] = []
        rows: list[str] = []
        if read(conn, "bana_wastage_posting") == "doffing":
            due, rows = bana_waste_due(conn, load["id"])
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "load_id": load["id"],
            "beam_id": beam["id"],
            "quality_id": quality["id"],
            "owner": beam["owner"],
            "owner_party_id": beam["owner_party_id"],
            "tana_lot_id": beam["lot_id"],
            "bana_lot_ids": lots,
            "meters": s(meters),
            "grade": grade,
            "fault_notes": text(data, "fault_notes"),
            "weight_kg": s(weight),
            "measured_gsm": s(measured),
            "cost": None,  # from the latest Cost Sheet (PD-04)
            "waste_rows": rows,
        }

        def post(p: Posting) -> None:
            p.movement(
                "doffing", "grey_cloth", meters, "m", than_id=ctx.doc_id, quality_id=quality["id"], grade=grade,
                **_whose(beam),
            )  # fmt: skip
            _post_bana_waste(p, "doffing", due, beam)

        uses = [f"load:{load['id']}", *(f"prod:{r}" for r in rows)]
        return Built(out, post, uses=uses, creates=[f"than:{ctx.doc_id}"])


class LoomState(DocType):
    """Set a loom Stopped or Repair by hand, and Running again (BR-29, PD-16)."""

    name, title, menu = "loom_state", "Loom State", "operations.beam_loading"

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        loom = need(ctx.conn, "loom", data.get("loom_id"), "loom_id")
        return f"{loom['loom_no']} {utc_now()}"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        loom = need(ctx.conn, "loom", data.get("loom_id"), "loom_id")
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "state": choice(data, "state", LOOM_STATES),
            "notes": text(data, "notes"),
        }
        return Built(out, lambda p: None)


class JobOrder(DocType):
    name, title, menu, series = "job_order", "Job Work Order", "operations.job_work_orders", "job_work_order"
    editable_when_used = True

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"), "Job Work Client")
        quality = need(conn, "quality", data.get("quality_id"), "quality_id")
        if ctx.old and self._used(conn, ctx.doc_id):
            before = document_data(conn, ctx.doc_id)
            if (before["party_id"], before["quality_id"]) != (party["id"], quality["id"]):
                raise ValidationError("party_id", "yarn or cloth is already recorded on this order")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "quality_id": quality["id"],
            "meters": s(number(data, "meters", positive=True)),
            "rate": s(number(data, "rate")),
            "wastage_pct": s(number(data, "wastage_pct", default=read(conn, "wastage_pct"))),
            "closed": bool(data.get("closed")),
            "notes": text(data, "notes"),
        }
        return Built(out, lambda p: None, party_id=party["id"], creates=[f"order:{ctx.doc_id}"])

    def _used(self, conn: sqlite3.Connection, doc_id: str) -> bool:
        return bool(
            conn.execute(
                "SELECT 1 FROM document_live AS d, json_each(d.uses) AS u WHERE u.value=?", (f"order:{doc_id}",)
            ).fetchone()
        )

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        if row["data"]["closed"]:
            return "Closed"
        delivered = queries.job_reconciliation(conn, row["id"])["delivered_meters"]  # P5-43
        if delivered <= 0:
            return "Open"
        return "Delivered" if delivered >= Decimal(row["data"]["meters"]) else "Partly delivered"
