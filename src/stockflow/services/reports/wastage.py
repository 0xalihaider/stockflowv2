"""Wastage reports (PRD Part 13 §9.3): sizing, bana, beam ends, disposal and job-work reconciliation."""

from __future__ import annotations

import json
from typing import Any

from stockflow.services.detail_service import Ref
from stockflow.services.inventory.stock import WASTE_SOURCES
from stockflow.services.ops.base import ZERO
from stockflow.services.ops.queries import job_reconciliation
from stockflow.services.reports.base import (
    NO_DATE,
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


def _sizing(r: Request) -> list[dict[str, Any]]:
    """Closed sizing orders only, by the date of the closing receipt (F-08, F-09)."""
    parties = names(r.conn, "party", "party_name")
    closed = [d for d in documents(r, ("sizing_output",)) if json.loads(d["data"]).get("close")]
    rows = []
    for d in closed:
        data = json.loads(d["data"])
        order = r.conn.execute("SELECT doc_no, weight FROM sizing_order WHERE id=?", (data["input_id"],)).fetchone()
        if order is None:
            continue
        sent, wasted = dec(order["weight"]), dec(data.get("wastage"))
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "party": parties.get(d["party_id"], ""),
                "input": order["doc_no"],
                "sent": sent,
                "in_beams": sent - wasted - _returned(r, data["input_id"]),
                "returned": _returned(r, data["input_id"]),
                "wasted": wasted,
                "pct": pct(wasted, sent),
                "ref": doc_ref(data["input_id"]),
            }
        )
    return sorted(rows, key=lambda x: (x["party"], x["input"]))


def _returned(r: Request, input_id: str) -> Any:
    found = r.conn.execute(
        "SELECT dsum(data ->> 'returned') FROM document_live WHERE doc_type='sizing_output' AND data ->> 'input_id'=?",
        (input_id,),
    ).fetchone()
    return dec(found[0])


def _finishes(r: Request) -> list[tuple[Any, dict[str, Any]]]:
    return [(d, json.loads(d["data"])) for d in documents(r, ("beam_finish",))]


def _bana(r: Request) -> list[dict[str, Any]]:
    """Bana issued against expected on the doffed meters, per finished beam (F-18)."""
    beams, looms = names(r.conn, "beam", "beam_no"), names(r.conn, "loom", "loom_no")
    rows = []
    for d, data in _finishes(r):
        issued, wasted = dec(data.get("bana_issued")), dec(data.get("bana_wasted"))
        if not issued:
            continue
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "beam": beams.get(data.get("beam_id"), ""),
                "loom": looms.get(data.get("loom_id"), ""),
                "issued": issued,
                "expected": issued - wasted,
                "wasted": wasted,
                "pct": pct(wasted, issued),
                "ref": Ref("beam", data["beam_id"]),
            }
        )
    return rows


def _beam_ends(r: Request) -> list[dict[str, Any]]:
    beams, looms = names(r.conn, "beam", "beam_no"), names(r.conn, "loom", "loom_no")
    return [
        {
            "date": dmy(d["doc_date"]),
            "beam": beams.get(data.get("beam_id"), ""),
            "loom": looms.get(data.get("loom_id"), ""),
            "meters": dec(data.get("meters_left")),
            "lbs": dec(data.get("waste_lbs")),
            "kind": data.get("beam_end", ""),
            "ref": doc_ref(d["id"]),
        }
        for d, data in _finishes(r)
        if dec(data.get("waste_lbs"))
    ]


def _disposal(r: Request) -> list[dict[str, Any]]:
    """What left Waste Stock and how (INV-13). Waste Sale is the legacy form of Sell."""
    parties = names(r.conn, "party", "party_name")
    labels = dict(WASTE_SOURCES)
    rows = []
    for d in documents(r, ("waste_disposal", "waste_sale")):
        data = json.loads(d["data"])
        sale = d["doc_type"] == "waste_sale"
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "doc_no": d["doc_no"],
                "action": "sell" if sale else data.get("action", ""),
                "type": "" if sale else labels.get(data.get("waste_source"), data.get("waste_source", "")),
                "lbs": dec(data.get("weight") if sale else data.get("lbs")),
                "party": parties.get(d["party_id"], ""),
                "amount": dec(data.get("amount")) if sale else ZERO,
                "ref": doc_ref(d["id"]),
            }
        )
    return rows


def _job_work(r: Request) -> list[dict[str, Any]]:
    """Received = in cloth + returned + held + wastage, per Job Work Order (F-35, INV-R7)."""
    parties = names(r.conn, "party", "party_name")
    rows = []
    for order in r.conn.execute("SELECT id, doc_no, party_id FROM job_order ORDER BY doc_date, doc_no"):
        x = job_reconciliation(r.conn, order["id"])
        rows.append(
            {
                "order": order["doc_no"],
                "party": parties.get(order["party_id"], ""),
                "received": x["received"],
                "in_cloth": x["in_cloth"],
                "returned": x["returned"],
                "held": x["held"],
                "wasted": x["wastage"],
                "pct": f"{x['wastage_pct']:.2f}%",
                "over": "Over allowed" if x["over_allowed"] else "",
                "delivered": x["delivered_meters"],
                "ref": doc_ref(order["id"]),
            }
        )
    return rows


REPORTS = (
    Report(
        "sizing_wastage", "wastage", "Sizing Wastage",
        (
            Column("date", "Closed on"), Column("party", "Sizing party"), Column("input", "Sizing Input"),
            Column("sent", "Sent Pounds", total=True), Column("in_beams", "In beams Pounds", total=True),
            Column("returned", "Returned Pounds", total=True), Column("wasted", "Wasted Pounds", total=True),
            Column("pct", "Wastage"),
        ),
        _sizing, filters=("party",),
    ),
    Report(
        "bana_wastage", "wastage", "Bana Wastage per Beam",
        (
            Column("date", "Finished"), Column("beam", "Beam"), Column("loom", "Loom"),
            Column("issued", "Issued Pounds", total=True), Column("expected", "Expected Pounds", total=True),
            Column("wasted", "Wasted Pounds", total=True), Column("pct", "Wastage"),
        ),
        _bana, filters=("loom",),
    ),
    Report(
        "beam_end_yarn", "wastage", "Beam-end Yarn",
        (
            Column("date", "Finished"), Column("beam", "Beam"), Column("loom", "Loom"), Column("kind", "Beam end"),
            Column("meters", "Meters left", total=True), Column("lbs", "Pounds", total=True),
        ),
        _beam_ends, filters=("loom", "kind"),
    ),
    Report(
        "waste_disposal_by_action", "wastage", "Waste Disposal by Action",
        (
            Column("date", "Date"), Column("doc_no", "Entry"), Column("action", "Action"), Column("type", "Waste"),
            Column("lbs", "Pounds", total=True), Column("party", "Party"),
            Column("amount", "Amount Rs", total=True, field="waste_sale.amount"),
        ),
        _disposal, filters=("action", "type", "party"),
    ),
    Report(
        "job_work_reconciliation", "wastage", "Job Work Reconciliation",
        (
            Column("order", "Order"), Column("party", "Client"), Column("received", "Received Pounds", total=True),
            Column("in_cloth", "In cloth Pounds", total=True), Column("returned", "Returned Pounds", total=True),
            Column("held", "Held Pounds", total=True), Column("wasted", "Wasted Pounds", total=True),
            Column("pct", "Wastage"), Column("over", "Alert"), Column("delivered", "Delivered m", total=True),
        ),
        _job_work, dated=NO_DATE, features=("job_work",), filters=("party", "over"),
    ),
)  # fmt: skip
