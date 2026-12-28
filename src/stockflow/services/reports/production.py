"""Production reports (PRD Part 13 §9.1): daily production, efficiency, weavers, stops, beams."""

from __future__ import annotations

import json
from datetime import datetime
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.services.detail_service import Ref
from stockflow.services.ops.base import ZERO, q6
from stockflow.services.ops.queries import stop_minutes
from stockflow.services.reports.base import (
    PAY,
    Column,
    Report,
    Request,
    dec,
    dmy,
    doc_ref,
    documents,
    names,
    pct,
)
from stockflow.services.settings_service import read


def _daily(r: Request) -> list[dict[str, Any]]:
    looms, workers = names(r.conn, "loom", "loom_no"), names(r.conn, "employee", "name")
    rows = []
    for d in documents(r, ("production",)):
        data = json.loads(d["data"])
        meters, most = dec(data.get("meters")), dec(data.get("max_meters"))
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "doc_no": d["doc_no"],
                "loom": looms.get(data.get("loom_id"), ""),
                "shift": data.get("shift", ""),
                "weaver": workers.get(data.get("weaver_id"), ""),
                "meters": meters,
                "max_meters": most,
                "efficiency": pct(meters, most),
                "ref": doc_ref(d["id"]),
            }
        )
    return rows


def _efficiency(r: Request) -> list[dict[str, Any]]:
    """Σ meters ÷ Σ max meters per loom, and one line per loom type, against the target."""
    looms = {row["id"]: row for row in r.conn.execute("SELECT id, loom_no, loom_type, efficiency_target FROM loom")}
    targets = read(r.conn, "efficiency_targets")
    by_loom: dict[str, list[Decimal]] = {}
    for d in documents(r, ("production",)):
        data = json.loads(d["data"])
        sums = by_loom.setdefault(data.get("loom_id"), [ZERO, ZERO])
        sums[0] += dec(data.get("meters"))
        sums[1] += dec(data.get("max_meters"))
    rows: list[dict[str, Any]] = []
    by_type: dict[str, list[Decimal]] = {}
    for loom_id, (meters, most) in by_loom.items():
        loom = looms.get(loom_id)
        if loom is None:
            continue
        kind = loom["loom_type"] or ""
        target = loom["efficiency_target"] or (targets or {}).get(kind)
        rows.append(
            {
                "level": "Loom",
                "name": loom["loom_no"],
                "type": kind,
                "meters": meters,
                "max_meters": most,
                "efficiency": pct(meters, most),
                "target": f"{target}%" if target else "",
                "ref": Ref("loom", loom_id),
            }
        )
        sums = by_type.setdefault(kind, [ZERO, ZERO])
        sums[0] += meters
        sums[1] += most
    rows.sort(key=lambda x: x["name"])
    rows += [
        {"level": "Loom type", "name": kind, "type": kind, "meters": m, "max_meters": x, "efficiency": pct(m, x)}
        for kind, (m, x) in sorted(by_type.items())
    ]
    return rows


def _weavers(r: Request) -> list[dict[str, Any]]:
    """Meters and efficiency from Daily Production; B-grade % from doffing shares; earnings from the Worker Ledger."""
    workers = names(r.conn, "employee", "name")
    found: dict[str, dict[str, Decimal]] = {}

    def of(worker: str) -> dict[str, Decimal]:
        return found.setdefault(worker, dict.fromkeys(("meters", "made", "most", "doffed", "b", "earned"), ZERO))

    for d in documents(r, ("production",)):
        data = json.loads(d["data"])
        if data.get("weaver_id"):
            row = of(data["weaver_id"])
            row["made"] += dec(data.get("meters"))
            row["most"] += dec(data.get("max_meters"))
    for d in documents(r, ("doffing",)):
        data = json.loads(d["data"])
        for share in data.get("shares") or []:
            row = of(share["employee_id"])
            meters = q6(dec(data.get("meters")) * dec(share["pct"]) / 100)
            row["doffed"] += meters
            if data.get("grade") == "B":
                row["b"] += meters
    for line in r.conn.execute(
        "SELECT employee_id, dsum(amount) AS amount FROM worker_line_live WHERE entry_date BETWEEN ? AND ? "
        "AND kind IN ('earned', 'adjustment') AND source_type IN ('doffing', 'production', 'earning_adjustment') "
        "GROUP BY employee_id",
        r.between(),
    ):
        of(line["employee_id"])["earned"] = dec(line["amount"])
    return sorted(
        (
            {
                "weaver": workers.get(worker, ""),
                "meters": v["made"] or v["doffed"],
                "efficiency": pct(v["made"], v["most"]),
                "doffed": v["doffed"],
                "b_pct": pct(v["b"], v["doffed"]),
                "earned": v["earned"],
                "ref": Ref("employee", worker),
            }
            for worker, v in found.items()
        ),
        key=lambda x: x["weaver"],
    )


def _stops(r: Request) -> list[dict[str, Any]]:
    """Downtime from Loom Status (CC-21). Stop minutes typed in Daily Production are kept apart (PD-86)."""
    looms = names(r.conn, "loom", "loom_no")
    reasons = dict(r.conn.execute("SELECT code, name FROM list_item WHERE kind='stop_reason'").fetchall())
    rows = [
        {
            "loom": looms.get(loom, ""),
            "reason": reasons.get(reason, reason or ""),
            "source": "Loom Status",
            "minutes": Decimal(minutes),
            "ref": Ref("loom", loom),
        }
        for (loom, reason), minutes in stop_minutes(r.conn, r.start, r.end, datetime.now()).items()
    ]
    typed: dict[tuple[str, str], Decimal] = {}
    for d in documents(r, ("production",)):
        data = json.loads(d["data"])
        minutes = dec(data.get("stop_min"))
        if minutes:
            key = (data.get("loom_id"), data.get("stop_reason") or "")
            typed[key] = typed.get(key, ZERO) + minutes
    rows += [
        {
            "loom": looms.get(loom, ""),
            "reason": reasons.get(reason, reason),
            "source": "Daily Production",
            "minutes": minutes,
            "ref": Ref("loom", loom),
        }
        for (loom, reason), minutes in typed.items()
    ]
    return sorted(rows, key=lambda x: (x["source"], x["loom"], x["reason"]))


def _beams(r: Request) -> list[dict[str, Any]]:
    """One row per beam made in the range: where it wove, what it gave, tana used against expected (F-10)."""
    conn = r.conn
    looms = names(conn, "loom", "loom_no")
    lots = names(conn, "yarn_lot", "lot_no")
    qualities = {row["id"]: row for row in conn.execute("SELECT id, quality_name, tana_crimp_pct FROM quality")}
    loaded: dict[str, list[str]] = {}
    for row in conn.execute("SELECT beam_id, loom_id FROM beam_load ORDER BY doc_date, doc_no"):
        loom = looms.get(row["loom_id"], "")
        if loom not in loaded.setdefault(row["beam_id"], []):
            loaded[row["beam_id"]].append(loom)
    woven: dict[str, list[Decimal]] = {}  # beam -> [meters, thans]
    ends: dict[str, Decimal] = {}
    for row in conn.execute("SELECT doc_type, data FROM document_live WHERE doc_type IN ('doffing', 'beam_finish')"):
        data = json.loads(row["data"])
        if row["doc_type"] == "beam_finish":
            ends[data.get("beam_id")] = ends.get(data.get("beam_id"), ZERO) + dec(data.get("waste_lbs"))
            continue
        crossed = data.get("prev_beam_id")
        before = dec(data.get("prev_meters")) if crossed else ZERO
        for beam, meters in ((crossed, before), (data.get("beam_id"), dec(data.get("meters")) - before)):
            if beam:
                sums = woven.setdefault(beam, [ZERO, ZERO])
                sums[0] += meters
                sums[1] += 1
    used = {
        row[0]: -dec(row[1])
        for row in conn.execute(
            "SELECT beam_id, dsum(quantity) FROM stock_movement_live WHERE place='on_loom' "
            "AND source_type IN ('production', 'doffing', 'beam_finished') GROUP BY beam_id"
        )
    }
    rows = []
    for beam in conn.execute("SELECT * FROM beam WHERE doc_date BETWEEN ? AND ? ORDER BY doc_date, beam_no",
                             r.between()):  # fmt: skip
        quality = qualities.get(beam["quality_id"])
        crimp = (dec(quality["tana_crimp_pct"]) if quality else dec(read(conn, "tana_crimp_pct"))) / 100
        length, lbs = dec(beam["length"]), dec(beam["yarn_lbs"])
        meters, thans = woven.get(beam["id"], [ZERO, ZERO])
        rows.append(
            {
                "beam": beam["beam_no"],
                "lot": ", ".join(lots.get(x, "") for x in json.loads(beam["lot_ids"])),
                "quality": quality["quality_name"] if quality else "",
                "looms": " → ".join(loaded.get(beam["id"], [])),
                "length": length,
                "cloth_expected": q6(formulas.cloth_from_beam(length, crimp)),
                "woven": meters,
                "thans": thans,
                "tana_used": q6(used.get(beam["id"], ZERO) / length * lbs) if length else ZERO,
                "tana_expected": q6(meters * (1 + crimp) / length * lbs) if length else ZERO,
                "beam_end": ends.get(beam["id"], ZERO),
                "status": beam["status"],
                "ref": Ref("beam", beam["id"]),
            }
        )
    return rows


REPORTS = (
    Report(
        "daily_production", "production", "Daily Production",
        (
            Column("date", "Date"), Column("doc_no", "Entry"), Column("loom", "Loom"), Column("shift", "Shift"),
            Column("weaver", "Weaver"), Column("meters", "Meters", total=True),
            Column("max_meters", "Max m", total=True),
            Column("efficiency", "Efficiency"),
        ),
        _daily, features=("daily_production",), filters=("loom", "shift", "weaver"),
    ),
    Report(
        "loom_efficiency", "production", "Loom Efficiency",
        (
            Column("level", "Level"), Column("name", "Loom / Type"), Column("type", "Type"),
            Column("meters", "Meters", number=True), Column("max_meters", "Max m", number=True),
            Column("efficiency", "Efficiency"), Column("target", "Target"),
        ),
        _efficiency, features=("daily_production",), filters=("level", "type"),
    ),
    Report(
        "weaver_performance", "production", "Weaver Performance",
        (
            Column("weaver", "Weaver"), Column("meters", "Meters", total=True), Column("efficiency", "Efficiency"),
            Column("doffed", "Doffed m", total=True), Column("b_pct", "B grade"),
            Column("earned", "Earnings", total=True, flag=PAY),
        ),
        _weavers,
    ),
    Report(
        "stop_analysis", "production", "Stop Analysis",
        (
            Column("loom", "Loom"), Column("reason", "Reason"), Column("source", "Recorded in"),
            Column("minutes", "Minutes", total=True),
        ),
        _stops, filters=("loom", "reason", "source"),
    ),
    Report(
        "beam_report", "production", "Beam Report",
        (
            Column("beam", "Beam"), Column("lot", "Lot"), Column("quality", "Quality"), Column("looms", "Loom(s)"),
            Column("length", "Length m", total=True), Column("cloth_expected", "Cloth expected m", total=True),
            Column("woven", "Woven m", total=True), Column("thans", "Thans", total=True),
            Column("tana_used", "Tana used Pounds", total=True),
            Column("tana_expected", "Tana expected Pounds", total=True),
            Column("beam_end", "Beam-end Pounds", total=True), Column("status", "Status"),
        ),
        _beams, filters=("quality", "status"), note="Beams made in the date range.",
    ),
)  # fmt: skip
