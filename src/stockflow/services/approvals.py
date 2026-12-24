"""Approval requests (PERM-17, PRD Part 14 §10.2): which entries need one, and who may decide it.

A document type says so in `DocType.approval` with one of the rules below; the server says the same in
private.approval_kind. Such an entry is saved as Pending approval and posts nothing until it is approved.
Someone who holds the right to approve it posts it at once, with no request.
"""

from __future__ import annotations

import sqlite3
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.session import Session
from stockflow.services.settings_service import read

# kind -> the flag that decides it; None = only the Owner (the PRD names no flag for over-receipt, CC-25)
KINDS: dict[str, str | None] = {
    "large_expense": "approve_large_expense",
    "large_advance": "approve_advance",
    "over_receipt": None,
    "credit_override": "override_credit_limit",
}


def may_decide(session: Session, kind: str) -> bool:
    flag = KINDS[kind]
    return session.role == "owner" if flag is None else session.permissions.has_flag(flag)


def request_if(session: Session, kind: str, needed: bool) -> str:
    """`kind` when the entry has to wait for someone else, else ""."""
    return kind if needed and not may_decide(session, kind) else ""


def large_expense(conn: sqlite3.Connection, session: Session, amount: Decimal | str) -> str:
    limit = Decimal(read(conn, "large_expense_approval_above"))
    return request_if(session, "large_expense", Decimal(amount) > limit)


def large_advance(conn: sqlite3.Connection, session: Session, amount: Decimal | str) -> str:
    return request_if(session, "large_advance", Decimal(amount) > Decimal(read(conn, "advance_approval_above")))


def over_receipt(conn: sqlite3.Connection, session: Session, received: Decimal, still: Decimal) -> str:
    """`received` in all buckets against what is still at the processor."""
    allowed = still * (100 + Decimal(read(conn, "over_receipt_allowance_pct"))) / 100
    return request_if(session, "over_receipt", received > allowed)


def credit_override(session: Session, blocked: bool) -> str:
    """`blocked`: the customer is over the limit and the action is Block (FIN-33)."""
    return request_if(session, "credit_override", blocked)


def require_decider(session: Session, row: dict[str, Any]) -> None:
    if session.user_id is None or not may_decide(session, row["approval_kind"]):
        raise PermissionDenied("Your role cannot decide this request")
    if row["created_by"] == session.user_id and session.role != "owner":
        raise PermissionDenied("Someone else has to decide your own request")


def state_text(row: sqlite3.Row | dict[str, Any]) -> str:
    """What a list shows instead of the type's own status; "" for a posted entry."""
    if row["status"] == "pending":
        return "Pending approval"
    if row["status"] == "cancelled":
        return "Rejected" if row["decided_by"] else "Cancelled"
    return ""
