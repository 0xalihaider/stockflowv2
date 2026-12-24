"""Stock at Processors and Reconciliation (PRD Part 7 §3.5; BR-66, INV-R10, F-48). Read only.

For every issue: Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.session import Session
from stockflow.services.letterhead import letterhead
from stockflow.services.ops.base import ZERO
from stockflow.services.ops.receipt import earlier_receipts
from stockflow.services.settings_service import read

_BUCKETS = ("good_m", "rejected_m", "returned", "fents", "loss")
MENU = "processing.processor_stock"


def rows(
    conn: sqlite3.Connection,
    session: Session,
    *,
    party_id: str | None = None,
    open_only: bool = True,
    today: date | None = None,
) -> list[dict[str, Any]]:
    """One row for each issue, oldest first. `open_only`: only those with cloth still out."""
    session.permissions.require(MENU, "view")
    today = today or date.today()
    alert = read(conn, "processing_alert_days")
    still = {
        r[0]: Decimal(r[1])
        for r in conn.execute(
            "SELECT issue_id, dsum(quantity) FROM stock_movement_live WHERE place='at_processor' GROUP BY issue_id"
        )
    }
    out = []
    sql = (
        "SELECT d.id, d.doc_no, d.doc_date, d.party_id, d.data, p.party_name FROM document_live AS d "
        "LEFT JOIN party AS p ON p.id = d.party_id WHERE d.doc_type='process_issue' "
        "AND (? IS NULL OR d.party_id = ?) ORDER BY d.doc_date, d.doc_no"
    )
    for issue in conn.execute(sql, (party_id, party_id)).fetchall():
        left = still.get(issue["id"], ZERO)
        if open_only and left <= 0:
            continue
        data = json.loads(issue["data"])
        receipts = earlier_receipts(conn, issue["id"])
        totals = {k: sum((Decimal(r[k]) for r in receipts), ZERO) for k in _BUCKETS}
        sent_on = date.fromisoformat(issue["doc_date"])
        days = (today - sent_on).days if left > 0 else None
        back = data.get("expected_back")
        out.append(
            {
                "id": issue["id"],
                "party_id": issue["party_id"],
                "party_name": issue["party_name"],
                "doc_no": issue["doc_no"],
                "doc_date": sent_on,
                "sent": Decimal(data["meters"]),
                **totals,
                "still": left,
                "days_out": days,
                "expected_back": date.fromisoformat(back) if back else None,
                "overdue": days is not None and days > alert,
                "status": "Closed" if any(r["close"] for r in receipts) or left <= 0 else
                          "Partly received" if receipts else "Open",
            }
        )  # fmt: skip
    return out


def statement(conn: sqlite3.Connection, session: Session, party_id: str, today: date | None = None) -> dict[str, Any]:
    """The Processor Statement of one processor: every issue with cloth still out, and the totals."""
    today = today or date.today()
    lines = rows(conn, session, party_id=party_id, today=today)
    party = conn.execute("SELECT party_name FROM party WHERE id=?", (party_id,)).fetchone()
    return {
        **letterhead(conn),
        "party": party[0] if party else "",
        "date": today,
        "lines": lines,
        "totals": {k: sum((x[k] for x in lines), ZERO) for k in ("sent", *_BUCKETS, "still")},
    }
