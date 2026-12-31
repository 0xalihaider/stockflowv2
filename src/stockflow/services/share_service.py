"""Send a saved Bora Entry on WhatsApp (client feedback, 30 Dec 2026).

The message carries a link to a read-only page the server draws from the record it already holds, so no file is
made or copied. The token exists only in the link: the server stores its hash. Money is never in the message or on
the page. Making a link needs the server, so it is not an outbox entry.
"""

from __future__ import annotations

import hashlib
import secrets
import sqlite3
from collections.abc import Callable
from datetime import date
from typing import Any
from urllib.parse import quote

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display, to_decimal
from stockflow.domain.session import Session
from stockflow.domain.units import POUND
from stockflow.services.feature_service import is_on
from stockflow.services.ops.service import DocumentService

DAYS = (1, 7, 30)  # offered; the server refuses more than 30
DEFAULT_DAYS = 7

Rpc = Callable[..., dict[str, Any]]


def offered(conn: sqlite3.Connection, session: Session, doc_id: str) -> bool:
    """Whether the button is shown: a live Bora Entry, the switch on, and a role that may see it."""
    row = conn.execute("SELECT doc_type, status FROM document WHERE id=?", (doc_id,)).fetchone()
    return bool(
        row
        and row["doc_type"] == "bora_entry"
        and row["status"] == "active"
        and is_on(conn, "whatsapp_share")
        and session.permissions.can("operations.bora_entry", "view")
    )


def require_ready(conn: sqlite3.Connection, session: Session, doc_id: str) -> None:
    """Refuse where a link could not show what is on this PC."""
    if not offered(conn, session, doc_id):
        raise ValidationError("share", "this entry cannot be shared")
    if session.offline:
        raise ValidationError("share", "you are offline. Sign in online to make a secure link")
    synced = conn.execute("SELECT sync_state FROM document WHERE id=?", (doc_id,)).fetchone()[0]
    waiting = conn.execute(
        "SELECT 1 FROM outbox WHERE entity='document' AND entity_id=? AND status NOT IN ('done', 'cancelled')",
        (doc_id,),
    ).fetchone()
    if synced != "synced" or waiting:
        raise ValidationError(
            "share", "this entry is not on the server yet. Wait until it has synchronized, then try again"
        )


def photos_waiting(conn: sqlite3.Connection, doc_id: str) -> bool:
    found = conn.execute(
        "SELECT 1 FROM attachment WHERE owner_entity='bora_entry' AND owner_id=? AND status<>'uploaded'", (doc_id,)
    ).fetchone()
    return found is not None


def message(conn: sqlite3.Connection, session: Session, doc_id: str, link: str, days: int) -> str:
    """What is sent. Built from the entry as this user sees it, so a hidden field is not in it (PERM-02)."""
    entry = DocumentService(conn, session).get(doc_id)
    data = entry["data"]
    out = [f"Bora Entry {entry['doc_no']}", f"Date: {date.fromisoformat(entry['doc_date']):%d-%m-%Y}"]
    if party := conn.execute("SELECT party_name FROM party WHERE id=?", (data.get("party_id"),)).fetchone():
        out.append(f"Supplier: {party[0]}")
    names = dict(conn.execute("SELECT code, name FROM list_item WHERE kind='yarn_type'").fetchall())
    for line in data.get("lines") or []:
        parts = []
        if line.get("yarn_type"):
            parts.append(names.get(line["yarn_type"], line["yarn_type"]))
        if line.get("count"):
            parts.append(f"{line['count']}s")
        if line.get("use"):
            parts.append(line["use"])
        if line.get("bags"):
            parts.append(f"{display(to_decimal(line['bags']))} bags")
        if weight := line.get("weighed_lbs") or line.get("total_lbs"):
            parts.append(f"{display(to_decimal(weight))} Pounds")
        unit = line.get("weight_unit")
        if unit not in (None, POUND):
            if line.get("unit_weighed"):
                parts.append(f"weighed {line['unit_weighed']} {unit}")
            elif line.get("unit_per_bag"):
                parts.append(f"{line['unit_per_bag']} {unit} per bag")
        if line.get("lot_no"):
            parts.append(f"Lot {line['lot_no']}")
        out.append("- " + ", ".join(parts))
    out.append(f"View (valid {days} day{'s' if days > 1 else ''}): {link}")
    return "\n".join(out)


def create_link(call_rpc: Rpc, base_url: str, user_id: str, doc_id: str, days: int) -> str:
    """Network only (call it off the UI thread). Returns the link; raises with the server's reason."""
    token = secrets.token_urlsafe(32)
    payload = {"document_id": doc_id, "days": days, "token_hash": hashlib.sha256(token.encode()).hexdigest()}
    _applied(call_rpc("sf_create_entry_share", {"payload": payload}, as_user=user_id))
    return f"{base_url.rstrip('/')}/functions/v1/share-entry?t={token}"


def revoke_links(call_rpc: Rpc, user_id: str, doc_id: str) -> int:
    """Stop every live link of this entry that this user may stop. Returns how many."""
    answer = call_rpc("sf_revoke_entry_share", {"payload": {"document_id": doc_id}}, as_user=user_id)
    return int(_applied(answer)["revoked"])


def _applied(answer: dict[str, Any]) -> dict[str, Any]:
    if answer.get("status") != "applied":
        raise ValidationError("share", str(answer.get("reason") or "the server refused"))
    return answer


def whatsapp_url(text: str) -> str:
    """Click to chat: WhatsApp asks for the contact, and the person presses Send."""
    return "https://wa.me/?text=" + quote(text, safe="")
