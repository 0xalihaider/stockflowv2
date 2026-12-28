"""Beam Loading, Transfer and Finished, Daily Production, Bana Issue, Doffing, loom state and Job Work Orders
(PRD v3 Part 6 §2.6-2.8)."""

from __future__ import annotations

import json
import math
import sqlite3
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books, feature_service, masters
from stockflow.services.inventory.stock import lot_cost
from stockflow.services.ops import earnings, queries, weaving_checks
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
from stockflow.services.ops.than_tools import used_as
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

LOOM_STATES = ("Running", "Stopped", "Repair")
RATE_BASES = ("pick_meter", "pick_yard", "meter")
BEAM_END_CHOICES = ("waste", "reuse")  # PRD Part 6 §2.6: the user's choice


def _running(
    ctx: Context, data: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any], dict[str, Any], dict[str, Any]]:
    """(loom, load, beam, quality) the entry is for. With two beams on a double-beam loom it must say which."""
    loom = need(ctx.conn, "loom", data.get("loom_id"), "loom_id")
    loads = queries.open_loads(ctx.conn, loom["id"])
    if not loads:
        raise ValidationError("loom_id", "there is no beam on this loom")
    load = next((x for x in loads if x["beam_id"] == data.get("beam_id")), None)
    if load is None:
        if len(loads) > 1:
            raise ValidationError("beam_id", "this loom has two beams; choose one")
        load = loads[0]  # one beam: a choice left over from another loom does not matter
    if ctx.on.isoformat() < load["since"]:
        raise ValidationError("date", "is before the beam was on this loom")
    beam = need(ctx.conn, "beam", load["beam_id"], "loom_id")
    quality = need(ctx.conn, "quality", beam["quality_id"], "quality_id")
    return loom, load, beam, quality


def _not_in_repair(ctx: Context, loom: dict[str, Any], name: str) -> None:
    """§2.6: a beam goes on a loom that is Idle or in Beam change, not one in Repair."""
    if queries.loom_state_on(ctx.conn, loom["id"], ctx.on) == "Repair":
        raise ValidationError(name, f"{loom['loom_no']} is in Repair: mark it Running on Loom Status first")


def _saved(ctx: Context, key: str) -> str | None:
    """What the entry being edited holds: a list value deactivated since stays allowed for it (BR-88)."""
    return (ctx.old or {}).get("data", {}).get(key)


def _listed(ctx: Context, data: dict[str, Any], key: str, kind: str, default: str = "") -> str:
    codes = tuple(code for code, _ in masters.list_options(ctx.conn, kind, _saved(ctx, key)))
    return choice(data, key, codes, default)


def moves(conn: sqlite3.Connection, uses: list[str]) -> list[str]:
    """An entry on a moved beam also uses its Beam Transfer, so the transfer cannot be undone under it."""
    found = []
    for token in uses:
        if token.startswith("load:"):
            load = one(conn, "SELECT transfer_id FROM beam_load WHERE id=?", token.removeprefix("load:"))
            if load and load["transfer_id"]:
                found.append(f"move:{load['transfer_id']}")
    return found


def check_room(conn: sqlite3.Connection, loom_id: str) -> None:
    """Cancelling a Beam Transfer puts the beam back: the first loom must still have room for it (BR-25)."""
    loom = need(conn, "loom", loom_id, "loom_id")
    if len(queries.open_loads(conn, loom_id)) > (2 if loom["double_beam"] else 1):
        raise ValidationError("entry", f"cannot cancel: {loom['loom_no']} has another beam on it now")


def _load_entries(conn: sqlite3.Connection, load_id: str) -> list[str]:
    """Use tokens of the entries made on a load: what was counted on the loom cannot change under them."""
    found = conn.execute(
        "SELECT id, doc_type FROM document_live WHERE doc_type IN ('production', 'bana_issue', 'doffing') "
        "AND data ->> 'load_id'=? ORDER BY id",
        (load_id,),
    ).fetchall()
    prefix = {"production": "prod", "bana_issue": "bana", "doffing": "than"}
    return [f"{prefix[r['doc_type']]}:{r['id']}" for r in found]


def _bana_lot(
    ctx: Context, data: dict[str, Any], beam: dict[str, Any], quality: dict[str, Any], lbs: Decimal
) -> dict[str, Any]:
    """A bana lot of the beam's count and owner holding at least `lbs` (CC-12)."""
    lot = need(ctx.conn, "yarn_lot", data.get("bana_lot_id"), "bana_lot_id")
    if not used_as(ctx.conn, lot, "Bana"):
        raise ValidationError("bana_lot_id", "is not bana yarn")
    if Decimal(lot["count"]) != Decimal(quality["bana_count"]):
        raise ValidationError("bana_lot_id", f"the count is not the beam's bana count {quality['bana_count']}")
    if (lot["owner"], lot["owner_party_id"]) != (beam["owner"], beam["owner_party_id"]):
        raise ValidationError("bana_lot_id", "the yarn has a different owner from the beam")
    balance = books.stock_balance(ctx.conn, "bana_store", lot_id=lot["id"])
    if lbs > balance:
        raise ValidationError("bana_lbs", f"more than the lot balance ({display(balance)} Pounds)")
    weaving_checks.weft_type(ctx, lot, quality)
    return lot


def _whose(beam: dict[str, Any]) -> dict[str, Any]:
    return {"owner": beam["owner"], "owner_party_id": beam["owner_party_id"]}


def bana_waste_timing(conn: sqlite3.Connection) -> str:
    """When the excess bana becomes waste. The entry and doffing timings are legacy (ADR-0004; PD-06)."""
    if feature_service.is_on(conn, "legacy_bana_posting"):
        return str(read(conn, "bana_wastage_posting"))
    return "beam_finished"


def bana_waste_due(
    conn: sqlite3.Connection, load_id: str
) -> tuple[list[tuple[str, Decimal]], list[str], dict[str, Decimal]]:
    """(lot, lbs) still to be moved to waste for a beam, the production entries that covers, and per lot how much
    of it those entries left on the loom (an entry saved before v3 left nothing there)."""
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
    held: dict[str, Decimal] = {}
    ids = []
    for row in rows:
        if row["id"] in covered:
            continue
        data = json.loads(row["data"])
        ids.append(row["id"])
        if data["bana_lot_id"]:
            lot = data["bana_lot_id"]
            excess = Decimal(data["bana_lbs"]) - Decimal(data["bana_expected"])
            lots[lot] = lots.get(lot, ZERO) + excess
            if data.get("bana_held"):
                held[lot] = held.get(lot, ZERO) + excess
    return [(lot, lbs) for lot, lbs in sorted(lots.items()) if lbs > 0], ids, held


def _post_bana_waste(p: Posting, source: str, due: list[tuple[str, Decimal]], beam: dict[str, Any]) -> None:
    for lot_id, lbs in due:
        p.movement(source, "waste", lbs, "lbs", lot_id=lot_id, waste_source="bana", **_whose(beam))


def _bana_to_waste(
    conn: sqlite3.Connection, load: dict[str, Any], beam: dict[str, Any], cloth_m: Decimal, per_m: Decimal
) -> tuple[dict[tuple[str, str], Decimal], list[tuple[str, Decimal]], list[str], Decimal, Decimal]:
    """F-18 per beam, on doffed meters: ({(lot, loom): lbs} of On loom that is waste, waste posted from Daily
    Production's own figures, production entries covered, bana issued, bana wasted). The second is for the legacy
    timings (PD-06) and for a beam with entries of version 2, whose bana never sat on the loom."""
    due, rows, _ = bana_waste_due(conn, load["id"])
    entries = [
        json.loads(r[0])
        for r in conn.execute(
            "SELECT data FROM document_live WHERE doc_type IN ('production', 'bana_issue') AND data ->> 'load_id'=?",
            (load["id"],),
        ).fetchall()
    ]
    issued = sum((Decimal(x["bana_lbs"]) for x in entries), ZERO)
    if bana_waste_timing(conn) != "beam_finished" or not all(x.get("bana_held") for x in entries):
        return {}, due, rows, issued, sum((lbs for _, lbs in due), ZERO)
    spare = q6(max(issued - cloth_m * per_m, ZERO))
    waste: dict[tuple[str, str], Decimal] = {}
    for lot_id, loom_id, lbs in _bana_on_loom(conn, beam["id"]):
        take = min(max(lbs, ZERO), spare)
        if take:
            waste[lot_id, loom_id] = take
            spare -= take
    return waste, [], rows, issued, sum(waste.values(), ZERO)


def _be_lot_no(conn: sqlite3.Connection, beam_no: str) -> str:
    name, n = f"BE-yarn {beam_no}", 1
    while conn.execute("SELECT 1 FROM yarn_lot WHERE lower(lot_no)=lower(?)", (name,)).fetchone():
        n += 1
        name = f"BE-yarn {beam_no} ({n})"
    return name


def _be_lot(ctx: Context, beam: dict[str, Any], lbs: Decimal) -> dict[str, Any]:
    """The reusable beam-end yarn as a Tana lot, at the source lot's cost per lb (PD-74)."""
    source = None
    if beam["lot_id"]:
        source = need(ctx.conn, "yarn_lot", beam["lot_id"], "load_id")
    cost = lot_cost(source) if source else None
    if read(ctx.conn, "reused_yarn_cost") == "zero":
        cost = ZERO
    return {
        "id": ctx.doc_id,
        "lot_no": _be_lot_no(ctx.conn, beam["beam_no"]),
        "yarn_type": source["yarn_type"] if source else None,
        "count": beam["count"],
        "use": "Tana",
        "bags": "0",
        "lbs_per_bag": "0",
        "total_lbs": s(lbs),
        "rate_per_10": None,
        "cost_per_lb": s(None if cost is None else q6(cost)),
    }


def previous_loads(conn: sqlite3.Connection, loom_id: str, loaded_on: str) -> list[dict[str, Any]]:
    """The load(s) finished last before the beam on the loom was knotted on: what a than can cross from (CC-14)."""
    rows = conn.execute(
        "SELECT * FROM beam_load WHERE loom_id=:loom AND finished_on = (SELECT max(finished_on) FROM beam_load "
        "WHERE loom_id=:loom AND finished_on <= :day)",
        {"loom": loom_id, "day": loaded_on},
    )
    return [dict(r) for r in rows.fetchall()]


def _doffed(conn: sqlite3.Connection, load_id: str, skip: str, crimp: Decimal) -> tuple[Decimal, Decimal]:
    """Of the other thans woven on a load: (cloth meters, tana meters they took from what Daily Production had
    posted)."""
    rows = conn.execute(
        "SELECT data FROM document_live WHERE doc_type='doffing' AND id <> ? "
        "AND (data ->> 'load_id' = ? OR data ->> 'prev_load_id' = ?)",
        (skip, load_id, load_id),
    ).fetchall()
    meters = covered = ZERO
    for row in rows:
        data = json.loads(row[0])
        for part in data.get("beams") or [data]:  # a than saved before v3 has one beam and posted no tana
            if part["load_id"] != load_id:
                continue
            took = Decimal(part.get("tana_posted") or 0)
            used = Decimal(part.get("tana_used") or q6(Decimal(part["meters"]) * (1 + crimp)))
            meters += Decimal(part["meters"])
            covered += max(used - took, ZERO)
    return meters, covered


def cloth_on_loom(conn: sqlite3.Connection, loom_id: str) -> Decimal:
    """Meters woven (Daily Production) and not yet doffed (§2.9). A finished beam's cloth stays on the loom until
    the beam after it has its first than, which may cross onto it (CC-14)."""
    loads = queries.open_loads(conn, loom_id)
    if not any(conn.execute("SELECT 1 FROM than WHERE load_id=?", (x["id"],)).fetchone() for x in loads):
        loads += previous_loads(conn, loom_id, date.max.isoformat())
    total = ZERO
    for load in loads:
        rows = conn.execute("SELECT meters FROM production_row WHERE load_id=?", (load["id"],)).fetchall()
        woven = sum((Decimal(r[0]) for r in rows), ZERO)
        total += max(woven - _doffed(conn, load["id"], "", ZERO)[0], ZERO)
    return total


def _crossed_from(
    ctx: Context, data: dict[str, Any], loom: dict[str, Any], load: dict[str, Any], beam: dict[str, Any]
) -> tuple[dict[str, Any], dict[str, Any]] | None:
    """(load, beam) of the finished beam this than started on, or None for a than of one beam."""
    if not data.get("prev_beam_id"):
        return None
    conn = ctx.conn
    before = next(
        (x for x in previous_loads(conn, loom["id"], load["since"]) if x["beam_id"] == data["prev_beam_id"]), None
    )
    if before is None:
        raise ValidationError("prev_beam_id", "is not the beam this loom ran just before")
    old_beam = need(conn, "beam", before["beam_id"], "prev_beam_id")
    keys = ("quality_id", "owner", "owner_party_id", "order_id")
    if any(old_beam[k] != beam[k] for k in keys):
        raise ValidationError("prev_beam_id", "has a different quality, owner or order: doff it as its own than")
    if (
        _saved(ctx, "prev_beam_id") != old_beam["id"]
        and conn.execute("SELECT 1 FROM than WHERE load_id=? AND id <> ?", (load["id"], ctx.doc_id)).fetchone()
    ):
        raise ValidationError("prev_beam_id", "the new beam already has a than, so this one does not cross")
    return before, old_beam


def _bana_on_loom(conn: sqlite3.Connection, beam_id: str) -> list[tuple[str, str, Decimal]]:
    """(lot, loom, lbs) of bana still on the loom for a beam (INV-11)."""
    rows = conn.execute(
        "SELECT lot_id, loom_id, dsum(quantity) FROM stock_movement_live "
        "WHERE place='on_loom_bana' AND beam_id=? GROUP BY lot_id, loom_id ORDER BY lot_id, loom_id",
        (beam_id,),
    ).fetchall()
    return [(r[0], r[1], Decimal(r[2])) for r in rows if Decimal(r[2])]


class BeamLoading(DocType):
    name, title, menu, series = "beam_loading", "Beam Loading", "operations.beam_loading", "beam_loading"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom = need(conn, "loom", data.get("loom_id"), "loom_id")
        takes = 2 if loom["double_beam"] else 1
        if len(queries.open_loads(conn, loom["id"])) >= takes:
            already = "two beams" if takes == 2 else "a beam"
            raise ValidationError("loom_id", f"this loom already has {already}")
        _not_in_repair(ctx, loom, "loom_id")
        beam = need(conn, "beam", data.get("beam_id"), "beam_id")
        if beam["status"] != "Ready":
            raise ValidationError("beam_id", f"the beam is {beam['status'].lower()}, not ready")
        fitter = data.get("fitter_id") or None
        if fitter:
            need(conn, "employee", fitter, "fitter_id")
        weavers = data.get("weavers")
        if weavers is None:
            weavers = masters.loom_weavers(conn, loom)
        masters.check_weavers(conn, weavers)
        quality = need(conn, "quality", beam["quality_id"], "quality_id")
        weaving_checks.loom_fits(ctx, loom, quality)
        weaving_checks.beam_received(ctx, beam)
        length = Decimal(beam["length"])
        cloth = formulas.cloth_from_beam(length, Decimal(quality["tana_crimp_pct"]) / 100)
        per_day = masters.loom_speed(conn, loom, quality["id"]).get("expected_m_day")
        finish = ctx.on + timedelta(days=math.ceil(cloth / per_day)) if per_day else None
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "beam_id": beam["id"],
            "fitter_id": fitter,
            "weavers": weavers,
            "expected_finish": finish.isoformat() if finish else None,
        }

        earning = feature_service.is_on(conn, "contract_pay") and earnings.sees_pay(conn, ctx.session)
        wanted = earnings.fitter_earnings(ctx, fitter, quality["id"], loom["loom_type"]) if earning else []

        def post(p: Posting) -> None:
            p.movement("beam_load", "beams_ready", -1, "beam", beam_id=beam["id"], **_whose(beam))
            p.movement("beam_load", "on_loom", length, "m", beam_id=beam["id"], loom_id=loom["id"], **_whose(beam))
            if earning:
                earnings.settle(p, "beam_loading", wanted)

        return Built(out, post, uses=[f"beam:{beam['id']}"], creates=[f"load:{ctx.doc_id}"])


class BeamTransfer(DocType):
    """A partly woven beam moves to another loom (BR-33, CC-09): its meters and bana stay On loom."""

    name, title, menu, series = "beam_transfer", "Beam Transfer", "operations.beam_loading", "beam_transfer"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom, load, beam, quality = _running(ctx, data)
        to = need(conn, "loom", data.get("to_loom_id"), "to_loom_id")
        if to["id"] == loom["id"]:
            raise ValidationError("to_loom_id", "the beam is already on this loom")
        if len(queries.open_loads(conn, to["id"])) >= (2 if to["double_beam"] else 1):
            raise ValidationError("to_loom_id", "this loom has no room for another beam")
        _not_in_repair(ctx, to, "to_loom_id")
        weaving_checks.loom_fits(ctx, to, quality)
        reason = text(data, "move_reason", required=True)
        later = conn.execute(
            "SELECT 1 FROM document_live WHERE doc_type IN ('production', 'bana_issue', 'doffing') "
            "AND data ->> 'load_id'=? AND doc_date > ?",
            (load["id"], ctx.on.isoformat()),
        ).fetchone()
        if later:
            raise ValidationError("date", "is before entries already made on this beam")
        left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        bana = [x for x in _bana_on_loom(conn, beam["id"]) if x[1] != to["id"]]
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "to_loom_id": to["id"],
            "load_id": load["id"],
            "beam_id": beam["id"],
            "meters_left": s(left),
            "move_reason": reason,
        }

        def post(p: Posting) -> None:
            at = {"beam_id": beam["id"], **_whose(beam)}
            if left:
                p.movement("beam_transfer", "on_loom", -left, "m", loom_id=loom["id"], **at)
                p.movement("beam_transfer", "on_loom", left, "m", loom_id=to["id"], **at)
            for lot_id, loom_id, lbs in bana:
                p.movement("beam_transfer", "on_loom_bana", -lbs, "lbs", lot_id=lot_id, loom_id=loom_id, **at)
                p.movement("beam_transfer", "on_loom_bana", lbs, "lbs", lot_id=lot_id, loom_id=to["id"], **at)

        uses = [f"load:{load['id']}", *_load_entries(conn, load["id"])]
        return Built(out, post, uses=uses, creates=[f"move:{ctx.doc_id}"])


class BanaIssue(DocType):
    """Bana to a loom while Daily Production is off (BR-34, INV-11)."""

    name, title, menu, series = "bana_issue", "Bana Issue to Loom", "operations.beam_loading", "bana_issue"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        loom, load, beam, quality = _running(ctx, data)
        lbs = number(data, "bana_lbs", positive=True)
        lot = _bana_lot(ctx, data, beam, quality, lbs)
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "load_id": load["id"],
            "beam_id": beam["id"],
            "quality_id": quality["id"],
            "bana_lot_id": lot["id"],
            "bana_lbs": s(lbs),
            "bana_held": True,  # it sits On loom until doffing or Beam Finished
        }

        def post(p: Posting) -> None:
            p.movement("bana_issue", "bana_store", -lbs, "lbs", lot_id=lot["id"], **_whose(beam))
            p.movement(
                "bana_issue", "on_loom_bana", lbs, "lbs", lot_id=lot["id"], beam_id=beam["id"], loom_id=loom["id"],
                **_whose(beam),
            )  # fmt: skip

        uses = [f"load:{load['id']}", f"lot:{lot['id']}"]
        return Built(out, post, uses=uses, creates=[f"bana:{ctx.doc_id}"])


class BeamFinish(DocType):
    name, title, menu = "beam_finish", "Beam Finished", "operations.beam_loading"

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        return need(ctx.conn, "beam_load", data.get("load_id"), "load_id")["doc_no"]

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        load = need(conn, "beam_load", data.get("load_id"), "load_id")
        if load["finished_on"]:
            raise ValidationError("load_id", "this beam is already finished")
        if ctx.on.isoformat() < load["since"]:
            raise ValidationError("date", "is before the beam was on this loom")
        beam = need(conn, "beam", load["beam_id"], "load_id")
        quality = need(conn, "quality", beam["quality_id"], "quality_id")
        crimp = Decimal(quality["tana_crimp_pct"]) / 100
        doffed = _doffed(conn, load["id"], "", crimp)[0]
        logged = sum(
            (
                Decimal(r[0])
                for r in conn.execute("SELECT meters FROM production_row WHERE load_id=?", (load["id"],)).fetchall()
            ),
            ZERO,
        )
        undoffed = max(logged - doffed, ZERO)
        crosses = bool(data.get("last_than_crosses"))  # CC-14: the last than is doffed with the next beam
        if not crosses and undoffed > logged * Decimal(read(conn, "doffing_over_length_pct")) / 100:
            raise ValidationError(
                "load_id",
                f"{display(undoffed)} m woven on beam {beam['beam_no']} is not doffed: doff the last than first",
            )
        cloth_m = doffed + (undoffed if crosses else ZERO)
        left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        length = Decimal(beam["length"])
        end_m = q6(max(length - cloth_m * (1 + crimp), ZERO))  # beam length = tana in the cloth + beam end
        end_lbs = q6(formulas.beam_end_yarn_lbs(end_m, beam["yarn_lbs"], length))  # F-50
        weaving_checks.beam_end(ctx, beam, end_m)
        beam_end = choice(data, "beam_end", BEAM_END_CHOICES, "waste")
        lines = [_be_lot(ctx, beam, end_lbs)] if beam_end == "reuse" and end_lbs else []

        per_m = masters.quality_values(quality)["bana_lbs_m"]
        waste, old_waste, rows, issued, wasted = _bana_to_waste(conn, load, beam, cloth_m, per_m)
        pct = None
        if issued:
            pct = formulas.bana_wastage_pct(issued, cloth_m, per_m)
            if pct > Decimal(read(conn, "bana_wastage_alert_pct")):
                ctx.warnings.append(
                    f"bana wastage on beam {beam['beam_no']} is {display(pct, 1)}%, above "
                    f"{read(conn, 'bana_wastage_alert_pct')}%"
                )
        on_loom = _bana_on_loom(conn, beam["id"])
        out = {
            "date": ctx.on.isoformat(),
            "load_id": load["id"],
            "loom_id": load["loom_id"],
            "beam_id": beam["id"],
            "beam_end": beam_end,
            "last_than_crosses": crosses,
            "meters_left": s(end_m),
            "waste_lbs": s(end_lbs),
            "lines": lines,
            **_whose(beam),
            "order_id": beam["order_id"],
            "bana_issued": s(issued),
            "bana_wasted": s(wasted),
            "bana_pct": s(None if pct is None else q6(pct)),
            "waste_rows": rows,
        }

        def post(p: Posting) -> None:
            if left:
                p.movement(
                    "beam_finished", "on_loom", -left, "m", beam_id=beam["id"], loom_id=load["loom_id"], **_whose(beam)
                )
            if lines:
                p.movement("beam_finished", "tana_store", end_lbs, "lbs", lot_id=ctx.doc_id, **_whose(beam))
            elif end_lbs:
                p.movement(
                    "beam_finished", "waste", end_lbs, "lbs", beam_id=beam["id"], waste_source="beam_ends",
                    **_whose(beam),
                )  # fmt: skip
            _post_bana_waste(p, "beam_finished", old_waste, beam)
            for lot_id, loom_id, lbs in on_loom:  # what is not waste is in the cloth (Part 8 §4.1: 0 after finish)
                gone = waste.get((lot_id, loom_id))
                if gone:
                    _post_bana_waste(p, "beam_finished", [(lot_id, gone)], beam)
                p.movement(
                    "beam_finished", "on_loom_bana", -lbs, "lbs", lot_id=lot_id, beam_id=beam["id"], loom_id=loom_id,
                    **_whose(beam),
                )  # fmt: skip

        # a than cannot be changed under a finished beam: what was left on the loom has been counted
        uses = [f"load:{load['id']}", *_load_entries(conn, load["id"])]
        creates = [f"finish:{load['id']}"] + ([f"lot:{ctx.doc_id}"] if lines else [])
        return Built(out, post, uses=uses, creates=creates)


class Production(DocType):
    name, title, menu, series = "production", "Daily Production", "operations.daily_production", "production"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom, load, beam, quality = _running(ctx, data)
        shifts = masters.shift_hours(conn, _saved(ctx, "shift"))
        shift = choice(data, "shift", tuple(shifts))
        hours = shifts[shift]
        if conn.execute(  # a double-beam loom has one entry per beam
            "SELECT 1 FROM production_row WHERE loom_id=? AND doc_date=? AND shift=? AND (? = 0 OR beam_id=?)",
            (loom["id"], ctx.on.isoformat(), shift, loom["double_beam"], beam["id"]),
        ).fetchone():
            raise ValidationError("shift", f"{loom['loom_no']} already has an entry for this date and shift")
        weaver = data.get("weaver_id") or queries.load_weaver(conn, load["id"], loom, shift)
        if weaver:
            need(conn, "employee", weaver, "weaver_id")
        rpm, ppi = Decimal(loom["rpm"]), Decimal(quality["ppi"])
        counter = number(data, "pick_counter", default="0")
        counted = None
        if counter and feature_service.is_on(conn, "pick_counter"):
            counted = q6(counter / formulas.picks_per_meter(ppi))  # §2.7: picks of the shift / (PPI x 39.37)
        meters = number(data, "meters", default=counted)
        if counted is not None:
            weaving_checks.counter(ctx, meters, counted)
        max_m = q6(formulas.max_meters_per_hour(rpm, ppi) * hours)
        if meters > max_m:
            raise ValidationError("meters", f"the loom cannot make more than {display(max_m)} meters in this shift")
        stop = number(data, "stop_min", default="0")
        if stop > hours * 60:
            raise ValidationError("stop_min", "is longer than the shift")
        reason = _listed(ctx, data, "stop_reason", "stop_reason") if stop else None
        state = queries.loom_state_on(conn, loom["id"], ctx.on)
        weaving_checks.shift_output(ctx, loom, meters, stop, hours, state)
        values = masters.quality_values(quality)
        crimp = Decimal(quality["tana_crimp_pct"]) / 100
        tana_used = q6(meters * (1 + crimp))
        expected = q6(meters * values["bana_lbs_m"])
        bana = number(data, "bana_lbs", default="0")
        lot = None
        if bana or data.get("bana_lot_id"):
            lot = _bana_lot(ctx, data, beam, quality, bana)
        left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        if tana_used > left:
            ctx.warnings.append("these meters are more than the beam has left")
        at_entry = bana_waste_timing(conn) == "entry"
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
            "bana_held": True,  # this entry put its bana on the loom (v2 entries did not)
            "stop_min": s(stop),
            "stop_reason": reason,
            "max_meters": s(max_m),
            "efficiency": s(formulas.efficiency_pct(meters, rpm, ppi, hours)),
            "running_efficiency": s(running),
            "picks": s(formulas.picks(meters, ppi, read(conn, "pick_rate_unit"))),
            "tana_used": s(tana_used),
            "waste_rows": [ctx.doc_id] if at_entry else [],
        }

        paying = feature_service.is_on(conn, "contract_pay")
        event = earnings.pay_event(ctx) if paying else (ctx.old or {}).get("data", {}).get("pay_event")
        if event:
            out["pay_event"] = event
        earning = paying and earnings.sees_pay(conn, ctx.session)
        wanted = []
        if earning:
            wanted = earnings.day_earnings(
                conn, weaver, ctx.on, ctx.doc_id, quality_id=quality["id"], loom_type=loom["loom_type"]
            )
            if event:
                wanted += earnings.meter_earnings(
                    ctx, weaver, meters, quality_id=quality["id"], loom_type=loom["loom_type"]
                )

        def post(p: Posting) -> None:
            if earning:
                earnings.settle(p, "production", wanted)
                if ctx.old:  # an edit that moved the day to someone else leaves the old worker's day to cover
                    was = ctx.old["data"]
                    if (was.get("weaver_id"), was.get("date")) != (weaver, ctx.on.isoformat()):
                        earnings.cover_day(ctx, p, was.get("weaver_id"), was["date"], ctx.doc_id)
            at_loom = {"beam_id": beam["id"], "loom_id": loom["id"], **_whose(beam)}
            if bana and lot:
                p.movement("production", "bana_store", -bana, "lbs", lot_id=lot["id"], **_whose(beam))
                p.movement("production", "on_loom_bana", bana, "lbs", lot_id=lot["id"], **at_loom)
            if tana_used:
                p.movement(
                    "production", "on_loom", -tana_used, "m", beam_id=beam["id"], loom_id=loom["id"], **_whose(beam)
                )
            if at_entry and lot and bana > expected:
                p.movement("production", "on_loom_bana", expected - bana, "lbs", lot_id=lot["id"], **at_loom)
                _post_bana_waste(p, "production", [(lot["id"], bana - expected)], beam)

        uses = [f"load:{load['id']}"] + ([f"lot:{lot['id']}"] if lot else [])
        return Built(out, post, uses=uses, creates=[f"prod:{ctx.doc_id}"])


class Doffing(DocType):
    name, title, menu, series = "doffing", "Doffing", "operations.doffing", "than"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        loom, load, beam, quality = _running(ctx, data)
        meters = number(data, "meters", positive=True)
        grade = _listed(ctx, data, "grade", "grade", "A")
        crimp = Decimal(quality["tana_crimp_pct"]) / 100
        parts = [(load, beam, meters)]
        crossed = _crossed_from(ctx, data, loom, load, beam)
        if crossed:
            before_m = number(data, "prev_meters", positive=True)
            if before_m >= meters:
                raise ValidationError("prev_meters", "must be less than the than's meters")
            parts = [(*crossed, before_m), (load, beam, meters - before_m)]
        beams, returned, be_lot = self._tana(ctx, parts, crimp)
        if feature_service.is_on(conn, "daily_production"):
            for part_load, part_beam, part_m in parts:
                made = conn.execute("SELECT meters FROM production_row WHERE load_id=?", (part_load["id"],))
                logged = sum((Decimal(r[0]) for r in made.fetchall()), ZERO)
                before = _doffed(conn, part_load["id"], ctx.doc_id, crimp)[0]
                weaving_checks.doffed_over_logged(ctx, part_beam, before + part_m, logged)
        check = feature_service.is_on(conn, "than_weight_check")
        saved = (ctx.old or {}).get("data", {})  # switched off: what was recorded stays (ADR-0004)
        weight = number(data if check else saved, "weight_kg", default="0")
        measured = None
        if weight:
            measured = q6(weight * 1000 / (meters * Decimal(quality["width_in"]) * formulas.METERS_PER_INCH))
            target = masters.quality_values(quality)["gsm"]
            if check and abs(measured - target) / target * 100 > Decimal(read(conn, "gsm_alert_pct")):
                ctx.warnings.append(f"measured GSM {display(measured, 0)} is off the quality GSM {display(target, 0)}")
        last = conn.execute(
            "SELECT max(doc_date) FROM than WHERE load_id=? AND doc_date <= ? AND id <> ?",
            (load["id"], ctx.on.isoformat(), ctx.doc_id),
        ).fetchone()[0]
        lots = [
            r[0]
            for r in conn.execute(
                "SELECT DISTINCT lot_id FROM bana_issued WHERE load_id IN (?, ?) AND lot_id IS NOT NULL "
                "AND doc_date >= ? AND doc_date <= ? ORDER BY lot_id",
                (load["id"], parts[0][0]["id"], last or "", ctx.on.isoformat()),
            )
        ]
        due: list[tuple[str, Decimal]] = []
        rows: list[str] = []
        taken: list[tuple[str, str, Decimal]] = []
        there = _bana_on_loom(conn, beam["id"])
        if bana_waste_timing(conn) == "doffing":
            due, rows, held = bana_waste_due(conn, load["id"])
            excess = dict(due)
            for lot_id, loom_id, lbs in there:
                take = min(lbs, held.get(lot_id, ZERO), excess.get(lot_id, ZERO))
                if take > 0:
                    taken.append((lot_id, loom_id, take))
        # the bana of this than's cloth is no longer on the loom (BR-28); a finished beam's was cleared with it
        wanted = q6(parts[-1][2] * masters.quality_values(quality)["bana_lbs_m"])
        waste_taken = {(lot, at): lbs for lot, at, lbs in taken}
        for lot_id, loom_id, lbs in there:
            take = min(lbs - waste_taken.get((lot_id, loom_id), ZERO), wanted)
            if take > 0:
                taken.append((lot_id, loom_id, take))
                wanted -= take
        method, weights, total, split_rows, split_reason = earnings.split(ctx, data, [x for x, _, _ in parts], loom)
        shares = earnings.share_lines(weights, total)
        paying = feature_service.is_on(conn, "contract_pay")
        earning = paying and earnings.sees_pay(conn, ctx.session)
        pay: list[earnings.Earning] = []
        if paying and not shares:
            ctx.warnings.append("no weaver is recorded for this loom: nobody earns for this than")
        event = earnings.pay_event(ctx)
        pay_meters = earnings.unpaid_meters(ctx, meters, split_rows, event) if paying else meters
        if earning and pay_meters:
            pay = earnings.doffing_earnings(
                ctx, weights, total, pay_meters, quality_id=quality["id"], grade=grade, loom_type=loom["loom_type"]
            )
        out = {
            "date": ctx.on.isoformat(),
            "loom_id": loom["id"],
            "load_id": load["id"],
            "beam_id": beam["id"],
            "split_method": method,
            "shares": shares,
            "split_text": earnings.split_text(conn, shares),
            "split_reason": split_reason,
            "split_rows": split_rows,
            "prev_load_id": crossed[0]["id"] if crossed else None,
            "prev_beam_id": crossed[1]["id"] if crossed else None,
            "prev_meters": s(parts[0][2]) if crossed else None,
            "beams": beams,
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
        if event:
            out["pay_event"] = event
        if pay_meters != meters:
            out["pay_meters"] = s(pay_meters)

        def post(p: Posting) -> None:
            if earning:
                earnings.settle(p, "doffing", pay)
            p.movement(
                "doffing", "grey_cloth", meters, "m", than_id=ctx.doc_id, quality_id=quality["id"], grade=grade,
                **_whose(beam),
            )  # fmt: skip
            for part, (_, part_beam, _) in zip(beams, parts, strict=True):
                if part_beam["id"] == beam["id"] and Decimal(part["tana_posted"]):
                    p.movement(
                        "doffing", "on_loom", -Decimal(part["tana_posted"]), "m", beam_id=beam["id"],
                        loom_id=loom["id"], **_whose(beam),
                    )  # fmt: skip
                elif returned and part_beam["id"] != beam["id"] and be_lot:
                    p.movement("doffing", "tana_store", -returned, "lbs", lot_id=be_lot, **_whose(beam))
                elif returned and part_beam["id"] != beam["id"]:
                    p.movement(
                        "doffing", "waste", -returned, "lbs", beam_id=part_beam["id"], waste_source="beam_ends",
                        **_whose(beam),
                    )  # fmt: skip
            for lot_id, loom_id, lbs in taken:
                p.movement(
                    "doffing", "on_loom_bana", -lbs, "lbs", lot_id=lot_id, beam_id=beam["id"], loom_id=loom_id,
                    **_whose(beam),
                )  # fmt: skip
            _post_bana_waste(p, "doffing", due, beam)

        uses = [f"load:{load['id']}", *(f"prod:{r}" for r in rows)]
        if crossed:
            uses += [f"load:{crossed[0]['id']}", f"finish:{crossed[0]['id']}"]
        return Built(out, post, uses=uses, creates=[f"than:{ctx.doc_id}"])

    def _tana(
        self, ctx: Context, parts: list[tuple[dict[str, Any], dict[str, Any], Decimal]], crimp: Decimal
    ) -> tuple[list[dict[str, Any]], Decimal, str | None]:
        """The tana of each beam in the than, split by meters (CC-14), and the lbs that come back out of a finished
        beam's beam end (with the BE-yarn lot, if it was kept for reuse). Daily Production posts the tana as it is
        woven; with it switched off Doffing does, and so it does for a finished beam."""
        conn = ctx.conn
        posts = not feature_service.is_on(conn, "daily_production")
        over = 1 + Decimal(read(conn, "doffing_over_length_pct")) / 100
        out, returned, be_lot = [], ZERO, None
        for load, beam, meters in parts:
            doffed, covered = _doffed(conn, load["id"], ctx.doc_id, crimp)
            left = q6(formulas.cloth_from_beam(Decimal(beam["length"]), crimp) - doffed)
            if meters > left * over:  # CC-16
                said = f"more than the cloth left on beam {beam['beam_no']} ({display(max(left, ZERO))} m)"
                if ctx.session.role != "owner":
                    raise ValidationError("meters", f"{said}: only the Owner can confirm it")
                ctx.warnings.append(f"these meters are {said}")
            used = q6(meters * (1 + crimp))
            posted = ZERO
            if posts or load["finished_on"]:
                logged = sum(
                    (
                        Decimal(json.loads(r[0])["tana_used"])
                        for r in conn.execute(
                            "SELECT data FROM document_live WHERE doc_type='production' AND data ->> 'load_id'=?",
                            (load["id"],),
                        )
                    ),
                    ZERO,
                )
                posted = max(used - max(logged - covered, ZERO), ZERO)
            if posted and load["finished_on"]:  # Beam Finished counted it as the beam end
                row = conn.execute(
                    "SELECT id, data FROM document_live WHERE doc_type='beam_finish' AND data ->> 'load_id'=?",
                    (load["id"],),
                ).fetchone()
                finish = json.loads(row["data"])
                posted = min(posted, Decimal(finish["meters_left"]))
                if finish.get("lines"):
                    be_lot = row["id"]
                    held = books.stock_balance(conn, "tana_store", lot_id=be_lot)
                else:
                    held = books.stock_balance(conn, "waste", waste_source="beam_ends")
                returned = min(q6(posted * Decimal(beam["yarn_lbs"]) / Decimal(beam["length"])), max(held, ZERO))
            out.append(
                {
                    "load_id": load["id"],
                    "beam_id": beam["id"],
                    "meters": s(meters),
                    "tana_used": s(used),
                    "tana_posted": s(posted),
                }
            )
        return out, returned, be_lot


class LoomState(DocType):
    """The Loom Status form: a loom Stopped, in Repair or Running again, from a date and time (BR-29, CC-21).

    Downtime runs from a Stopped or Repair record to the loom's next one (queries.downtime)."""

    name, title, menu, series = "loom_state", "Loom Status", "operations.loom_status", "loom_status"

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        data = row["data"]
        loom = one(conn, "SELECT loom_no FROM loom WHERE id=?", data["loom_id"])
        said = f"{loom['loom_no'] if loom else ''} {data['state']}"
        if data.get("stop_reason"):
            name = one(conn, "SELECT name FROM list_item WHERE kind='stop_reason' AND code=?", data["stop_reason"])
            said += f": {name['name'] if name else data['stop_reason']}"
        spells = queries.downtime(conn, datetime.now(), data["loom_id"])
        spell = next((x for x in spells if x["doc_id"] == row["id"]), None)
        if spell is None:
            return said
        said += f", {spell['start']:%d-%m %H:%M}"
        if spell["end"] is None:
            return f"{said}, still open"
        return f"{said} to {spell['end']:%d-%m %H:%M} ({spell['minutes']} min)"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        loom = need(ctx.conn, "loom", data.get("loom_id"), "loom_id")
        state = choice(data, "state", LOOM_STATES)
        try:
            at = datetime.strptime(text(data, "time", required=True), "%H:%M")
        except ValueError:
            raise ValidationError("time", "enter the time as HH:MM") from None
        out = {
            "date": ctx.on.isoformat(),
            "time": f"{at:%H:%M}",
            "loom_id": loom["id"],
            "state": state,
            "stop_reason": None if state == "Running" else _listed(ctx, data, "stop_reason", "stop_reason"),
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
            "rate_basis": choice(data, "rate_basis", RATE_BASES, f"pick_{read(conn, 'pick_rate_unit')}"),
            "processing_allowed": bool(data.get("processing_allowed")),  # blocks Process Issue (CC-35, PC-03)
            "closed": bool(data.get("closed")),
            "notes": text(data, "notes"),
        }
        if out["closed"] and not (ctx.old or {}).get("data", {}).get("closed"):
            self._nothing_held(conn, ctx.doc_id)
        return Built(out, lambda p: None, party_id=party["id"], creates=[f"order:{ctx.doc_id}"])

    def _nothing_held(self, conn: sqlite3.Connection, order_id: str) -> None:
        """BR-30: yarn returned, delivered as cloth, or written off before the order closes."""
        yarn, cloth = queries.job_held(conn, order_id)
        if yarn > 0 or cloth > 0:
            raise ValidationError(
                "closed",
                f"the order still holds {display(yarn)} Pounds of the client's yarn and "
                f"{display(cloth, 0)} m of cloth not delivered",
            )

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
