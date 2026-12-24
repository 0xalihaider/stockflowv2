"""The Audit Log list (PRD Part 14 §10.6, PERM-10). Read only.

Online it is the server's log of everybody (sf_audit_log). Offline it is only what was done on this PC, and the
screen says so.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import date, datetime
from typing import Any

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.session import Session
from stockflow.services.user_admin_service import AdminGateway

RPC = "sf_audit_log"
MENU = "admin.audit_log"
PAGE = 2000
LONGEST = 500  # characters of one value shown; a logo or a whole document would fill the screen
_LOCAL_ACTIONS = {"create": "Created", "edit": "Edited", "update": "Edited", "cancel": "Cancelled",
                  "approve": "Approved", "reject": "Rejected"}  # fmt: skip
ACTIONS = (
    "Created", "Edited", "Cancelled", "Approved", "Rejected", "Refused", "Login", "Failed login",
    "Permission change", "Field visibility change", "Feature switch", "Help text change", "Viewed sensitive",
)  # fmt: skip


def _short(value: Any) -> str:
    if value in (None, "", {}, []):
        return ""
    if isinstance(value, dict):
        text = "; ".join(f"{k}: {_short(v)}" for k, v in value.items() if v not in (None, "", {}, []))
    elif isinstance(value, list):
        text = " | ".join(_short(v) for v in value)
    else:
        text = str(value)
        if text.startswith("data:image"):
            text = "(image)"
    return text if len(text) <= LONGEST else text[:LONGEST] + "…"


def _when(value: str) -> str:
    try:
        return f"{datetime.fromisoformat(value).astimezone():%d-%m-%Y %H:%M}"
    except ValueError:
        return value


def _row(at: str, user: str, action: str, entity: str, entry: str, old: Any, new: Any, reason: Any) -> dict[str, str]:
    return {
        "when": _when(at), "user": user, "action": action, "module": entity.replace("_", " "), "entry": entry,
        "old": _short(old), "new": _short(new), "reason": str(reason or ""),
    }  # fmt: skip


def _entry_names(conn: sqlite3.Connection) -> dict[str, str]:
    """Numbers and names to show instead of ids, for what this PC holds."""
    out: dict[str, str] = {}
    for sql in (
        "SELECT id, doc_no FROM document",
        "SELECT id, party_name FROM party",
        "SELECT id, name FROM employee",
        "SELECT id, loom_no FROM loom",
        "SELECT id, quality_name FROM quality",
        "SELECT user_id, full_name FROM session_profile",
    ):
        out.update((r[0], r[1]) for r in conn.execute(sql))
    return out


def server_rows(
    conn: sqlite3.Connection,
    session: Session,
    gateway: AdminGateway,
    start: date,
    end: date,
    action: str = "",
) -> dict[str, Any]:
    """The server's answer as {"rows": [...], "more": bool} or {"error": text}. Call off the UI thread with a
    connection of that thread."""
    session.permissions.require(MENU, "view")
    answer = gateway.call_rpc(
        RPC, {"p_from": start.isoformat(), "p_to": end.isoformat(), "p_action": action or None, "p_limit": PAGE}
    )
    if answer.get("status") != "ok":
        return {"error": str(answer.get("reason") or "the server refused")}
    known = _entry_names(conn)
    rows = [
        _row(r["at"], r["user_name"], r["action"], r["entity"], known.get(r["entity_id"], r["entity_id"]),
             r.get("old"), r.get("new"), r.get("reason"))
        for r in answer["rows"]
    ]  # fmt: skip
    return {"rows": rows, "more": len(rows) >= PAGE}


def local_rows(
    conn: sqlite3.Connection, session: Session, start: date, end: date, action: str = ""
) -> list[dict[str, str]]:
    if not session.permissions.can(MENU, "view"):
        raise PermissionDenied("Your role does not read the audit log")
    known = _entry_names(conn)
    out = []
    for r in conn.execute("SELECT * FROM audit_log ORDER BY id DESC"):
        day = datetime.fromisoformat(r["at_local"]).astimezone().date()
        name = _LOCAL_ACTIONS.get(r["action"], r["action"])
        if not start <= day <= end or (action and name != action):
            continue
        detail = json.loads(r["detail"])
        new = detail.get("new") if "new" in detail or "old" in detail else {
            k: v for k, v in detail.items() if k != "reason"
        }  # fmt: skip
        out.append(
            _row(r["at_local"], known.get(r["user_id"], ""), name, r["entity"], known.get(r["entity_id"],
                 r["entity_id"]), detail.get("old"), new, detail.get("reason"))
        )  # fmt: skip
    return out
