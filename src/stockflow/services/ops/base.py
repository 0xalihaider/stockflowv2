"""What a document type is, and the checks every type shares (ADR-0003)."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import ROUND_HALF_UP, Decimal
from typing import Any

from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.services.feature_service import is_on
from stockflow.services.number_series import LocalSeries
from stockflow.services.posting import Posting, line_id

_STEP = Decimal("0.000001")
ZERO = Decimal(0)


class NeedsConfirmation(DomainError):
    """The entry is allowed but looks wrong. Save again with accept_warnings=True."""

    def __init__(self, warnings: list[str]) -> None:
        super().__init__("; ".join(warnings))
        self.warnings = warnings


@dataclass
class Context:
    conn: sqlite3.Connection
    session: Session
    doc_id: str
    post_id: str
    on: date
    doc_no: str
    old: dict[str, Any] | None  # the version being replaced
    online: bool = True
    warnings: list[str] = field(default_factory=list)


def gatepass_no(ctx: Context, direction: str) -> str | None:
    """The number for the gatepass an operations entry writes, or None while legacy_gatepasses is off (BR-71).

    An edit keeps the number it had. With the switch off the reversal voids the old pass and no new one is made.
    """
    if not is_on(ctx.conn, "legacy_gatepasses"):
        return None
    old = (ctx.old or {}).get("data", {}).get("gatepass_no")
    return str(old or LocalSeries().next(ctx.conn, direction, ctx.on))


@dataclass(frozen=True)
class Built:
    data: dict[str, Any]  # normalised inputs plus calculated values; decimals and dates as text
    post: Callable[[Posting], None]
    party_id: str | None = None
    uses: list[str] = field(default_factory=list)
    creates: list[str] = field(default_factory=list)


class DocType:
    name = ""
    title = ""
    menu = ""  # permission key
    series = ""  # number series; "" = the type gives its own number
    editable_when_used = False
    editable = True  # False: cancel and enter again, never edit
    child_only = False  # made by another entry, never on its own

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        return LocalSeries().next(ctx.conn, self.series, ctx.on)

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        raise NotImplementedError

    def approval(self, ctx: Context, data: dict[str, Any]) -> str:
        """The kind of request this entry has to be, or "" to post it now (approvals.py)."""
        return ""

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        return "Saved"


# -- values -----------------------------------------------------------------
def q6(value: Decimal) -> Decimal:
    return value.quantize(_STEP, ROUND_HALF_UP)


def s(value: Decimal | None) -> str | None:
    """Plain text with at most 6 decimals, the same on every PC (ADR-0003)."""
    if value is None:
        return None
    text = f"{q6(value):f}"
    text = text.rstrip("0").rstrip(".") if "." in text else text
    return "0" if text in ("-0", "") else text


def as_date(value: Any, name: str = "date") -> date:
    if isinstance(value, date):
        return value
    try:
        return date.fromisoformat(str(value))
    except ValueError:
        raise ValidationError(name, "enter a date") from None


def text(data: dict[str, Any], name: str, *, required: bool = False) -> str:
    value = str(data.get(name) or "").strip()
    if required and not value:
        raise ValidationError(name, "required")
    return value


def number(data: dict[str, Any], name: str, *, default: Any = None, positive: bool = False) -> Decimal:
    value = data.get(name)
    if value is None or value == "":
        if default is None:
            raise ValidationError(name, "required")
        value = default
    result = q6(to_decimal(value, name))
    if result < 0 or (positive and result == 0):
        raise ValidationError(name, f"{name} must be {'above 0' if positive else '0 or more'}")
    return result


def choice(data: dict[str, Any], name: str, allowed: tuple[str, ...], default: str = "") -> str:
    value = str(data.get(name) or default)
    if value not in allowed:
        raise ValidationError(name, f"{name} must be one of {', '.join(allowed)}")
    return value


# -- records ----------------------------------------------------------------
def one(conn: sqlite3.Connection, sql: str, *args: object) -> dict[str, Any] | None:
    row = conn.execute(sql, args).fetchone()
    return dict(row) if row else None


def need(conn: sqlite3.Connection, table: str, record_id: Any, name: str) -> dict[str, Any]:
    """The master or derived record picked in a dropdown."""
    if not record_id:
        raise ValidationError(name, "required")
    row = one(conn, f"SELECT * FROM {table} WHERE id=?", record_id)  # noqa: S608
    if row is None:
        raise ValidationError(name, "not found")
    if row.get("active") == 0:
        raise ValidationError(name, "is not active")
    return row


def need_party(conn: sqlite3.Connection, record_id: Any, *roles: str, name: str = "party_id") -> dict[str, Any]:
    party = need(conn, "party", record_id, name)
    if roles and not set(roles) & set(json.loads(party["roles"])):
        raise ValidationError(name, f"choose a {' or '.join(roles)}")
    return party


def document_data(conn: sqlite3.Connection, doc_id: str) -> dict[str, Any]:
    row = conn.execute("SELECT data FROM document WHERE id=?", (doc_id,)).fetchone()
    return json.loads(row[0]) if row else {}


def need_open_order(conn: sqlite3.Connection, order_id: Any, name: str = "order_id") -> dict[str, Any]:
    """A Job Work Order something may still be recorded on (BR-30: a closed one takes nothing more)."""
    order = need(conn, "job_order", order_id, name)
    if document_data(conn, order["id"]).get("closed"):
        raise ValidationError(name, f"{order['doc_no']} is closed")
    return order


def child_post_id(post_id: str, number: int = 1) -> str:
    """1 = the Paid Now payment, 2 = the debit note; the server uses the same."""
    return line_id(post_id, "child", number)


def check_not_negative(conn: sqlite3.Connection, source_id: str) -> None:
    """INV-05 backstop: no document may leave any stock it touched below zero. Cloth on a loom may overrun."""
    keys = ("place", "lot_id", "beam_id", "than_id", "sizing_input_id", "waste_source", "owner", "unit",
            "printed_lot_id", "packed_lot_id", "fent_lot_id", "issue_id", "sale_id")  # fmt: skip
    touched = conn.execute(
        f"SELECT DISTINCT {', '.join(keys)} FROM stock_movement WHERE source_id=? AND place <> 'on_loom'",  # noqa: S608
        (source_id,),
    ).fetchall()
    where = " AND ".join(f"{k} IS ?" for k in keys)
    for row in touched:
        total = conn.execute(
            f"SELECT dsum(quantity) FROM stock_movement_live WHERE {where}",  # noqa: S608
            tuple(row),
        ).fetchone()[0]
        if total is not None and Decimal(total) < 0:
            raise ValidationError("entry", f"this would leave less than nothing in {row['place'].replace('_', ' ')}")
