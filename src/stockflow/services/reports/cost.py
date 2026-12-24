"""Cost and Profit reports (PRD Part 13 §9.7) and Sales Tax. The cost figures are the Cost Sheet's own, so they are
equal to that page (F-32, F-46)."""

from __future__ import annotations

import json
import sqlite3
from typing import Any

from stockflow.services.ops.base import ZERO, q6
from stockflow.services.ops.finance_queries import cost_sheet, sale_lines, sales_of_month
from stockflow.services.reports.base import (
    MONEY,
    MONTH,
    Column,
    Report,
    Request,
    dec,
    dmy,
    doc_ref,
    documents,
    names,
)
from stockflow.services.settings_service import read


def _months(r: Request) -> list[str]:
    out, year, month = [], r.start.year, r.start.month
    while (year, month) <= (r.end.year, r.end.month):
        out.append(f"{year}-{month:02d}")
        year, month = (year + 1, 1) if month == 12 else (year, month + 1)
    return out


def _label(month: str) -> str:
    return f"{month[5:]}-{month[:4]}"


def _sheet(r: Request) -> list[dict[str, Any]]:
    data = cost_sheet(r.conn, r.session, f"{r.end:%Y-%m}")
    return [dict(line) for line in data["lines"]]


def _by_quality(r: Request) -> list[dict[str, Any]]:
    rows = []
    for month in _months(r):
        for quality, meters, per_meter in cost_sheet(r.conn, r.session, month)["qualities"]:
            rows.append({"month": _label(month), "quality": quality, "meters": meters, "per_meter": per_meter})
    return rows


def _processed(r: Request) -> list[dict[str, Any]]:
    """Cost per unit of every printed and packed lot made in the range (F-46)."""
    qualities, designs = names(r.conn, "quality", "quality_name"), names(r.conn, "design", "design_no")
    rows = []
    for lot in r.conn.execute(
        "SELECT * FROM processed_lot WHERE doc_date BETWEEN ? AND ? ORDER BY doc_date, lot_no", r.between()
    ):
        quantity = dec(lot["quantity"])
        cost = None if lot["cost_per_unit"] is None else dec(lot["cost_per_unit"])
        rows.append(
            {
                "date": dmy(lot["doc_date"]),
                "lot": lot["lot_no"],
                "kind": lot["kind"].title(),
                "quality": qualities.get(lot["quality_id"], ""),
                "design": designs.get(lot["design_id"], ""),
                "quantity": quantity,
                "unit": lot["unit"],
                "cost_per_unit": cost,
                "value": None if cost is None else q6(cost * quantity),
                "ref": doc_ref(lot["doc_id"]),
            }
        )
    return rows


def _sales(r: Request) -> list[dict[str, Any]]:
    """Sales less returns by sale type, buyer and quality (F-33)."""
    parties, qualities = names(r.conn, "party", "party_name"), names(r.conn, "quality", "quality_name")
    groups: dict[tuple[str, str, str], list[Any]] = {}
    for d in documents(r, ("sales_invoice", "sales_return")):
        data = json.loads(d["data"])
        sign = -1 if d["doc_type"] == "sales_return" else 1
        for kind, amount, line in sale_lines(r.conn, d["doc_type"], data):
            key = (kind.title(), parties.get(d["party_id"], ""), qualities.get(line.get("quality_id"), ""))
            sums = groups.setdefault(key, [ZERO, ZERO])
            sums[0] += sign * dec(line.get("quantity"))
            sums[1] += amount
    return [
        {"type": kind, "buyer": buyer, "quality": quality, "quantity": quantity, "amount": amount}
        for (kind, buyer, quality), (quantity, amount) in sorted(groups.items())
    ]


def _profit_by_month(r: Request) -> list[dict[str, Any]]:
    """Sales − cost of goods + other income, as on the Cost Sheet (FIN-58)."""
    rows = []
    for month in _months(r):
        data = cost_sheet(r.conn, r.session, month)
        rows.append(
            {
                "month": _label(month),
                "sales": data["sales"],
                "cost_of_goods": data["cost_of_goods"],
                "other_income": data["other_income"],
                "profit": data["profit"],
            }
        )
    return rows


def _profit_by_type(r: Request) -> list[dict[str, Any]]:
    """Gross profit by sale type: each invoice's cost of goods is shared over its lines by amount. An invoice with a
    line whose cost is not known yet is counted apart, never as zero cost."""
    sums: dict[str, list[Any]] = {}
    for month in _months(r):
        for kind, amount in sales_of_month(r.conn, month)[2].items():
            sums.setdefault(kind.title(), [ZERO, ZERO, ZERO])[0] += amount
    for d in documents(r, ("sales_invoice", "sales_return")):
        data = json.loads(d["data"])
        sign = -1 if d["doc_type"] == "sales_return" else 1
        lines = sale_lines(r.conn, d["doc_type"], data)
        total = sum((amount for _, amount, _ in lines), ZERO)
        for kind, amount, _ in lines:
            row = sums.setdefault(kind.title(), [ZERO, ZERO, ZERO])
            if data.get("cost_of_goods") is None:
                row[2] += amount
            elif total:
                row[1] += sign * q6(dec(data["cost_of_goods"]) * amount / total)
    return [
        {"type": kind, "sales": sales, "cost_of_goods": cost, "profit": sales - uncosted - cost, "uncosted": uncosted}
        for kind, (sales, cost, uncosted) in sorted(sums.items())
    ]


def _tax(r: Request) -> list[dict[str, Any]]:
    parties = names(r.conn, "party", "party_name")
    rows = []
    for d in documents(r, ("sales_invoice", "other_sale", "job_work_delivery", "sales_return")):
        data = json.loads(d["data"])
        if d["doc_type"] == "sales_return":
            invoice = r.conn.execute("SELECT data FROM document WHERE id=?", (data.get("invoice_id"),)).fetchone()
            rate = dec(json.loads(invoice[0]).get("tax_pct")) if invoice else ZERO
            if not rate:
                continue
            total = dec(data.get("total"))
            tax = -q6(total * rate / (100 + rate))  # a return's total includes the tax given back
            taxable = -total - tax
        else:
            tax = dec(data.get("tax"))
            if not tax:
                continue
            taxable = (
                dec(data.get("amount")) - tax
                if d["doc_type"] == "job_work_delivery"
                else dec(data.get("subtotal")) - dec(data.get("discount"))
            )
            rate = dec(data.get("tax_pct"))
        rows.append(
            {
                "date": dmy(d["doc_date"]),
                "doc_no": d["doc_no"],
                "party": parties.get(d["party_id"], ""),
                "taxable": taxable,
                "rate": f"{rate}%",
                "tax": tax,
                "ref": doc_ref(d["id"]),
            }
        )
    return rows


def _taxed(conn: sqlite3.Connection) -> bool:
    """Tax is on in Settings, or a saved sale carries tax."""
    if dec(read(conn, "sales_tax_pct")):
        return True
    return bool(
        conn.execute(
            "SELECT 1 FROM document_live WHERE doc_type IN ('sales_invoice', 'other_sale', 'job_work_delivery') "
            "AND data ->> 'tax' IS NOT NULL LIMIT 1"
        ).fetchone()
    )


REPORTS = (
    Report(
        "monthly_cost_sheet", "cost_profit", "Monthly Cost Sheet",
        (
            Column("line", "Cost line"), Column("amount", "Rs", total=True, field="cost_sheet.amount"),
            Column("per_meter", "Per meter", number=True, field="cost_sheet.per_meter"), Column("share", "Share"),
        ),
        _sheet, dated=MONTH, flags=(MONEY,),
    ),
    Report(
        "cost_by_quality", "cost_profit", "Cost per Meter by Quality",
        (
            Column("month", "Month"), Column("quality", "Quality"), Column("meters", "Meters", total=True),
            Column("per_meter", "Cost per meter", number=True, field="cost_sheet.per_meter"),
        ),
        _by_quality, flags=(MONEY,), filters=("month", "quality"),
    ),
    Report(
        "processed_cost", "cost_profit", "Printed / Packed Cost",
        (
            Column("date", "Made"), Column("lot", "Lot"), Column("kind", "Kind"), Column("quality", "Quality"),
            Column("design", "Design"), Column("quantity", "Quantity", total=True), Column("unit", "Unit"),
            Column("cost_per_unit", "Cost per unit", number=True), Column("value", "Value Rs", total=True),
        ),
        _processed, flags=(MONEY,), features=("processing",), filters=("kind", "quality", "design", "unit"),
    ),
    Report(
        "sales_analysis", "cost_profit", "Sales by Type, Buyer, Quality",
        (
            Column("type", "Type"), Column("buyer", "Buyer"), Column("quality", "Quality"),
            Column("quantity", "Quantity", total=True, field="sales_invoice.quantity"),
            Column("amount", "Sales less returns", total=True, field="sales_invoice.amount"),
        ),
        _sales, flags=(MONEY,), filters=("type", "buyer", "quality"),
    ),
    Report(
        "profit_by_month", "cost_profit", "Profit by Month",
        (
            Column("month", "Month"), Column("sales", "Sales", total=True),
            Column("cost_of_goods", "Cost of goods", total=True, field="sales_invoice.cost_of_goods"),
            Column("other_income", "Other income", total=True),
            Column("profit", "Profit", total=True, field="sales_invoice.gross_profit"),
        ),
        _profit_by_month, flags=(MONEY,),
    ),
    Report(
        "profit_by_type", "cost_profit", "Profit by Sale Type",
        (
            Column("type", "Type"), Column("sales", "Sales", total=True),
            Column("cost_of_goods", "Cost of goods", total=True, field="sales_invoice.cost_of_goods"),
            Column("profit", "Gross profit", total=True, field="sales_invoice.gross_profit"),
            Column("uncosted", "Sales without a cost", total=True),
        ),
        _profit_by_type, flags=(MONEY,),
    ),
    Report(
        "sales_tax", "cost_profit", "Sales Tax",
        (
            Column("date", "Date"), Column("doc_no", "Document"), Column("party", "Party"),
            Column("taxable", "Taxable Rs", total=True, field="sales_invoice.amount"), Column("rate", "Rate"),
            Column("tax", "Tax Rs", total=True, field="sales_invoice.tax"),
        ),
        _tax, filters=("rate", "party"), enabled=_taxed,
    ),
)  # fmt: skip
