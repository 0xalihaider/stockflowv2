"""Processing reports (PRD Part 13 §9.4): cloth at processors, issue vs receipt, loss, statement and cost per meter.
All are hidden when Processing is off."""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from stockflow.services.ops import processor_stock
from stockflow.services.ops.base import ZERO, q6
from stockflow.services.reports.base import (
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
    pct,
)

_STILL_COLUMNS = (
    Column("party_name", "Processor"), Column("doc_no", "Issue"), Column("date", "Sent on"),
    Column("sent", "Sent m", total=True, field="process_issue.meters"), Column("good_m", "Good m", total=True),
    Column("rejected_m", "Rejected m", total=True), Column("returned", "Returned m", total=True),
    Column("fents", "Fents m", total=True), Column("loss", "Loss m", total=True),
    Column("still", "Still out m", total=True), Column("days_out", "Days out", number=True),
    Column("status", "Status"),
)  # fmt: skip


def _issues(r: Request, *, open_only: bool) -> list[dict[str, Any]]:
    found = processor_stock.rows(r.conn, r.session, open_only=open_only, today=r.today)
    if not open_only:
        found = [x for x in found if r.start <= x["doc_date"] <= r.end]
    return [
        x | {"date": dmy(x["doc_date"]), "overdue_text": "Too long" if x["overdue"] else "", "ref": doc_ref(x["id"])}
        for x in found
    ]


def _at_processors(r: Request) -> list[dict[str, Any]]:
    return _issues(r, open_only=True)


def _issue_vs_receipt(r: Request) -> list[dict[str, Any]]:
    return _issues(r, open_only=False)


def _statement(r: Request) -> list[dict[str, Any]]:
    """Every issue with cloth still out, by processor: filter by one processor and print it."""
    return sorted(_issues(r, open_only=True), key=lambda x: (x["party_name"] or "", x["doc_date"], x["doc_no"]))


def _receipts(r: Request) -> list[dict[str, Any]]:
    return [{**json.loads(d["data"]), "id": d["id"], "doc_no": d["doc_no"], "doc_date": d["doc_date"]}
            for d in documents(r, ("process_receipt",))]  # fmt: skip


def _loss(r: Request) -> list[dict[str, Any]]:
    """Loss % = loss ÷ meters taken off the processor, by processor and design (F-45)."""
    parties, designs = names(r.conn, "party", "party_name"), names(r.conn, "design", "design_no")
    groups: dict[tuple[Any, Any], list[Decimal]] = {}
    for x in _receipts(r):
        sums = groups.setdefault((x.get("party_id"), x.get("design_id")), [ZERO, ZERO, ZERO])
        sums[0] += dec(x.get("received_total"))
        sums[1] += dec(x.get("loss"))
        sums[2] += 1
    return sorted(
        (
            {
                "party": parties.get(party, ""),
                "design": designs.get(design, ""),
                "receipts": count,
                "meters": meters,
                "loss": loss,
                "loss_pct": pct(loss, meters),
            }
            for (party, design), (meters, loss, count) in groups.items()
        ),
        key=lambda x: (x["party"], x["design"]),
    )


def _cost(r: Request) -> list[dict[str, Any]]:
    """Processing charge and cost per meter of every receipt (F-46)."""
    parties, designs = names(r.conn, "party", "party_name"), names(r.conn, "design", "design_no")
    qualities = names(r.conn, "quality", "quality_name")
    rows = []
    for x in _receipts(r):
        meters, charge = dec(x.get("good_m")), dec(x.get("charge"))
        rows.append(
            {
                "date": dmy(x["doc_date"]),
                "doc_no": x["doc_no"],
                "party": parties.get(x.get("party_id"), ""),
                "design": designs.get(x.get("design_id"), ""),
                "quality": qualities.get(x.get("quality_id"), ""),
                "good_m": meters,
                "charge": charge,
                "charge_per_m": q6(charge / meters) if meters else None,
                "cost_per_meter": dec(x["cost_per_meter"]) if x.get("cost_per_meter") else None,
                "ref": doc_ref(x["id"]),
            }
        )
    return rows


REPORTS = (
    Report(
        "cloth_at_processors", "processing", "Cloth at Processors (aged)",
        (*_STILL_COLUMNS, Column("overdue_text", "Alert")),
        _at_processors, dated=NO_DATE, features=("processing",), filters=("party_name", "status", "overdue_text"),
    ),
    Report(
        "issue_vs_receipt", "processing", "Issue vs Receipt", _STILL_COLUMNS, _issue_vs_receipt,
        features=("processing",), filters=("party_name", "status"), note="Issues sent in the date range.",
    ),
    Report(
        "processing_loss", "processing", "Loss % by Processor and Design",
        (
            Column("party", "Processor"), Column("design", "Design"), Column("receipts", "Receipts", total=True),
            Column("meters", "Meters received", total=True), Column("loss", "Loss m", total=True),
            Column("loss_pct", "Loss"),
        ),
        _loss, features=("processing",), filters=("party", "design"),
    ),
    Report(
        "processor_statement", "processing", "Processor Statement", _STILL_COLUMNS, _statement, dated=NO_DATE,
        features=("processing",), filters=("party_name",),
    ),
    Report(
        "processing_cost", "processing", "Processing Cost per Meter",
        (
            Column("date", "Date"), Column("doc_no", "Receipt"), Column("party", "Processor"),
            Column("design", "Design"), Column("quality", "Quality"), Column("good_m", "Good m", total=True),
            Column("charge", "Charge Rs", total=True, field="process_receipt.charge"),
            Column("charge_per_m", "Charge per m", number=True, field="process_receipt.charge"),
            Column("cost_per_meter", "Cost per m", number=True, flag=MONEY, field="process_receipt.cost_per_meter"),
        ),
        _cost, features=("processing",), filters=("party", "design", "quality"),
    ),
)  # fmt: skip
