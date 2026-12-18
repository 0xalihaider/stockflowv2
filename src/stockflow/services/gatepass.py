"""Gatepasses written by operations documents (PRD Part 9, BR-70, BR-72). They never move stock (INV-08).

Call inside the document's own transaction, so the pass and its document save together.
"""

from __future__ import annotations

import sqlite3
import uuid
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal

from stockflow.domain.errors import ValidationError
from stockflow.services.month_lock import check_month_open
from stockflow.services.number_series import LocalSeries, NumberSeries
from stockflow.sync.outbox import utc_now

_RETURNABLE_SOURCES = {"sizing_input"}  # BR-72: goods that are expected back; a screen may override


@dataclass(frozen=True)
class Gatepass:
    direction: str  # inward, outward
    pass_date: date
    pass_time: str | None = None
    party_id: str | None = None
    source_type: str | None = None
    source_id: str | None = None
    source_no: str | None = None
    items: str = ""
    package_count: str = ""
    quantity: Decimal | None = None
    unit: str | None = None
    vehicle_no: str = ""
    driver_name: str = ""
    driver_phone: str = ""
    returnable: bool | None = None


def create(
    conn: sqlite3.Connection,
    data: Gatepass,
    *,
    user_id: str | None,
    pass_id: str | None = None,
    client_doc_id: str | None = None,
    series: NumberSeries | None = None,
    number: str | None = None,
) -> str:
    check_month_open(conn, data.pass_date)
    number = number or (series or LocalSeries()).next(
        conn, f"gatepass_{'in' if data.direction == 'inward' else 'out'}", data.pass_date
    )
    returnable = data.source_type in _RETURNABLE_SOURCES if data.returnable is None else data.returnable
    row = asdict(data) | {
        "id": pass_id or str(uuid.uuid4()),
        "gatepass_no": number,
        "pass_date": data.pass_date.isoformat(),
        "returnable": int(returnable),
        "created_by": user_id,
        "created_at": utc_now(),
        "client_doc_id": client_doc_id,
    }
    conn.execute(
        f"INSERT INTO gatepass ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",  # noqa: S608
        list(row.values()),
    )
    return str(row["id"])


def return_status(conn: sqlite3.Connection, pass_id: str) -> str:
    """'Pending' or 'Returned' for goods expected back, else ''."""
    row = conn.execute(
        "SELECT returnable, EXISTS (SELECT 1 FROM gatepass_event_live "
        "WHERE gatepass_id=gatepass.id AND kind='returned') "
        "OR EXISTS (SELECT 1 FROM sizing_order WHERE id=gatepass.source_id AND status='Closed') "
        "FROM gatepass WHERE id=?",
        (pass_id,),
    ).fetchone()
    if row is None:
        raise ValidationError("gatepass", "not found")
    return "" if not row[0] else "Returned" if row[1] else "Pending"


def mark_returned(
    conn: sqlite3.Connection,
    pass_id: str,
    *,
    source_id: str,
    user_id: str | None,
    client_doc_id: str | None = None,
    event_id: str | None = None,
) -> None:
    """The linked return entry closes the pass (BR-72)."""
    if not conn.in_transaction:
        raise RuntimeError("mark_returned() must run inside the return entry's transaction")
    status = return_status(conn, pass_id)
    if status != "Pending":
        raise ValidationError("gatepass", "already returned" if status else "no goods are expected back")
    now = utc_now()
    conn.execute(
        "INSERT INTO gatepass_event (id, gatepass_id, kind, at, source_id, created_by, created_at, client_doc_id) "
        "VALUES (?,?,'returned',?,?,?,?,?)",
        (event_id or str(uuid.uuid4()), pass_id, now, source_id, user_id, now, client_doc_id),
    )
