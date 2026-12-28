"""Payment invoices: prepare and print offline, upload the signed copy, approve on the server, then pay.

Saving, printing and cancelling are queued like any entry. A decision is sent straight to the server, so nothing is
ever shown as approved that the server has not approved. The server repeats every rule (PERM-02).
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import date
from decimal import Decimal
from typing import Any, Protocol

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.infrastructure.images import Prepared
from stockflow.services.feature_service import is_on
from stockflow.services.number_series import device_code
from stockflow.sync import uploads
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

MENU, APPROVAL = "finance.payment_invoices", "finance.payment_approval"
RPC, ENTITY, SWITCH = "sf_payment_invoice", "payment_invoice", "payment_authorization"
RECIPIENT_TYPES = ("Employee", "Supplier", "Contractor", "Customer", "Transporter", "Other")
CATEGORIES = (
    "Supplier payment",
    "Contractor payment",
    "Salary",
    "Advance",
    "Reimbursement",
    "Expense",
    "Refund",
    "Other",
)
METHODS = ("Cash", "Bank transfer", "Cheque")
STATUS_TITLES = {
    "draft": "Draft",
    "pending_verification": "Pending Verification",
    "awaiting_signature": "Awaiting Signed Invoice",
    "awaiting_approval": "Awaiting Approval",
    "approved": "Approved",
    "rejected": "Rejected",
    "paid": "Paid",
    "cancelled": "Cancelled",
}
PAYING = ("payment", "expense", "advance", "pay_worker", "final_settlement", "sales_return")
EDITABLE = ("draft", "pending_verification")  # before it is printed or decided
DECIDABLE = ("pending_verification", "awaiting_signature", "awaiting_approval")
_FIELDS = (
    "invoice_no", "invoice_date", "recipient_type", "recipient_id", "recipient_name", "amount", "purpose",
    "category", "method", "reference", "remarks", "authorizer_name",
)  # fmt: skip
_LIVE_PAYMENT = (
    "EXISTS (SELECT 1 FROM document d WHERE d.id = p.local_document_id AND d.status = 'active' "
    "AND d.sync_state NOT IN ('rejected', 'conflict'))"
)


class Duplicate(ValidationError):
    """An open invoice already pays this recipient this amount. Save again with allow_duplicate=True."""


class Gateway(Protocol):
    def call_rpc(self, rpc: str, params: dict[str, Any], *, as_user: str | None = None) -> dict[str, Any]: ...


def rows(conn: sqlite3.Connection, session: Session, status: str = "") -> list[dict[str, Any]]:
    """Newest first. `status` filters on the shown status."""
    if not (session.permissions.can(MENU, "view") or session.permissions.can(APPROVAL, "view")):
        return []
    found = conn.execute(
        f"SELECT p.*, {_LIVE_PAYMENT} AS used_here, EXISTS (SELECT 1 FROM attachment a WHERE a.owner_id = p.id "  # noqa: S608
        "AND a.status = 'pending') AS uploading FROM payment_invoice p ORDER BY p.invoice_date DESC, p.invoice_no DESC"
    ).fetchall()
    out = []
    for row in map(dict, found):
        salary = row["recipient_type"] == "Employee" and not session.permissions.has_flag("view_salaries")
        if salary and row["prepared_by"] != session.user_id:
            continue
        if row["used_here"] and row["status"] == "approved":
            row["status"] = "paid"
        row["history"] = json.loads(row["history"])
        row["status_title"] = STATUS_TITLES[row["status"]]
        if row["uploading"] and row["status"] in ("awaiting_signature", "rejected"):
            row["status_title"] += " (signed copy waiting to upload)"
        if not status or row["status"] == status:
            out.append(row)
    return out


def get(conn: sqlite3.Connection, session: Session, invoice_id: str) -> dict[str, Any]:
    for row in rows(conn, session):
        if row["id"] == invoice_id:
            return row
    raise ValidationError("invoice", "not found")


def _next_no(conn: sqlite3.Connection) -> str:
    code = device_code(conn)
    stem = "PI-" + (f"{code}-" if code else "")
    found = conn.execute(
        "SELECT coalesce(max(CAST(substr(invoice_no, ?) AS INTEGER)), 0) FROM payment_invoice "
        "WHERE substr(invoice_no, 1, ?) = ? AND substr(invoice_no, ?) NOT LIKE '%-%'",
        (len(stem) + 1, len(stem), stem, len(stem) + 1),
    ).fetchone()[0]
    return f"{stem}{found + 1:04d}"


def _clean(data: dict[str, Any]) -> dict[str, Any]:
    out = {k: str(data.get(k) or "").strip() for k in _FIELDS}
    for name, allowed in (("recipient_type", RECIPIENT_TYPES), ("category", CATEGORIES), ("method", METHODS)):
        if out[name] not in allowed:
            raise ValidationError(name, f"{name} must be one of {', '.join(allowed)}")
    for name in ("recipient_name", "purpose"):
        if not out[name]:
            raise ValidationError(name, "required")
    amount = to_decimal(out["amount"] or "0", "amount")
    if amount <= 0 or amount != amount.quantize(Decimal("0.01")):
        raise ValidationError("amount", "enter an amount above 0, with at most 2 decimals")
    out["amount"] = str(amount)
    out["recipient_id"] = out["recipient_id"] or None  # type: ignore[assignment]
    if out["recipient_id"] is None and out["category"] not in ("Expense", "Reimbursement"):
        raise ValidationError("recipient_id", f"choose the recipient from the list for {out['category']}")
    try:
        out["invoice_date"] = date.fromisoformat(out["invoice_date"] or date.today().isoformat()).isoformat()
    except ValueError:
        raise ValidationError("invoice_date", "enter a date") from None
    return out


class PaymentAuthService:
    def __init__(self, conn: sqlite3.Connection, session: Session, gateway: Gateway | None = None) -> None:
        self.conn, self.session, self.gateway = conn, session, gateway

    def _require(self, menu: str, action: str, row: dict[str, Any] | None = None) -> None:
        own_draft = row is not None and row["status"] in EDITABLE and row["prepared_by"] == self.session.user_id
        if not (self.session.permissions.can(menu, action) or (own_draft and action in ("edit", "cancel"))):
            raise PermissionDenied("Your role cannot do this")

    def _queue(self, row: dict[str, Any], action: str, **extra: Any) -> None:
        enqueue(
            self.conn,
            rpc=RPC,
            entity=ENTITY,
            entity_id=row["id"],
            payload={"id": row["id"], "action": action, "base_version": row["version"], **extra},
            author_id=self.session.user_id,
        )
        audit(self.conn, user_id=self.session.user_id, action=action, entity=ENTITY, entity_id=row["id"],
              detail={"invoice_no": row["invoice_no"], **extra})  # fmt: skip

    def save(
        self, data: dict[str, Any], invoice_id: str | None = None, *, draft: bool = False, allow_duplicate: bool = False
    ) -> str:
        """Saved, it waits for verification; `draft` keeps it with the preparer."""
        if not is_on(self.conn, SWITCH):
            raise ValidationError("entry", "Payment authorization is switched off in Feature Control")
        with transaction(self.conn):
            old = get(self.conn, self.session, invoice_id) if invoice_id else None
            self._require(MENU, "edit" if old else "add", old)
            if old and old["status"] not in EDITABLE:
                raise ValidationError("entry", "it can be edited only before it is printed")
            values = _clean(data)
            if not allow_duplicate and (twin := self._twin(values, invoice_id)):
                raise Duplicate("amount", f"{twin} already pays this recipient this amount")
            values["invoice_no"] = old["invoice_no"] if old else _next_no(self.conn)
            row_id = old["id"] if old else str(uuid.uuid4())
            status = "draft" if draft else "pending_verification"
            row = {"id": row_id, **values, "status": status, "updated_at": utc_now(), "sync_state": "pending"}
            if not old:
                row |= {"prepared_by": self.session.user_id, "prepared_by_name": self.session.full_name}
            _upsert(self.conn, row)
            version = old["version"] if old else 0
            self._queue(
                {"id": row_id, "version": version, "invoice_no": values["invoice_no"]},
                "save",
                data=values | {"draft": draft},
            )
        return row_id

    def _twin(self, values: dict[str, Any], invoice_id: str | None) -> str | None:
        found = self.conn.execute(
            "SELECT invoice_no FROM payment_invoice WHERE id <> ? AND status NOT IN ('paid', 'cancelled', 'rejected') "
            "AND lower(recipient_name) = lower(?) AND amount = ? AND category = ?",
            (invoice_id or "", values["recipient_name"], values["amount"], values["category"]),
        ).fetchone()
        return found[0] if found else None

    def printed(self, invoice_id: str) -> None:
        with transaction(self.conn):
            row = get(self.conn, self.session, invoice_id)
            if row["status"] not in EDITABLE:
                return  # a reprint changes nothing
            self.conn.execute(
                "UPDATE payment_invoice SET status='awaiting_signature', sync_state='pending' WHERE id=?",
                (invoice_id,),
            )
            self._queue(row, "print")

    def cancel(self, invoice_id: str, reason: str) -> None:
        if not reason.strip():
            raise ValidationError("reason", "required")
        with transaction(self.conn):
            row = get(self.conn, self.session, invoice_id)
            self._require(MENU, "cancel", row)
            if row["status"] in ("paid", "cancelled"):
                raise ValidationError("entry", f"is already {row['status_title'].lower()}")
            self.conn.execute(
                "UPDATE payment_invoice SET status='cancelled', reason=?, sync_state='pending' WHERE id=?",
                (reason.strip(), invoice_id),
            )
            self._queue(row, "cancel", reason=reason.strip())

    def attach_signed(self, invoice_id: str, file: Prepared) -> None:
        with transaction(self.conn):
            row = get(self.conn, self.session, invoice_id)
            self._require(MENU, "add")
            if row["status"] not in ("awaiting_signature", "awaiting_approval", "rejected"):
                raise ValidationError("entry", "print the invoice first; a decided invoice takes no new copy")
            uploads.queue(self.conn, file, entity=ENTITY, entity_id=invoice_id, author_id=self.session.user_id)
            audit(self.conn, user_id=self.session.user_id, action="signed copy", entity=ENTITY, entity_id=invoice_id,
                  detail={"invoice_no": row["invoice_no"], "sha256": file.sha256})  # fmt: skip

    def decide(self, invoice_id: str, action: str, reason: str = "") -> None:
        """approve (the signed copy), approve_direct, reject or rescan.

        Needs the server: call it off the UI thread with its own connection.
        """
        if action not in ("approve", "approve_direct", "reject", "rescan"):
            raise ValueError(action)
        self._require(APPROVAL, "edit")
        row = get(self.conn, self.session, invoice_id)
        if row["status"] not in (DECIDABLE if action in ("approve_direct", "reject") else ("awaiting_approval",)):
            raise ValidationError("entry", "has no uploaded signed invoice waiting for approval")
        own = row["prepared_by"] == self.session.user_id
        if self.session.role == "accountant" and (action == "approve_direct" or own):
            raise PermissionDenied("An accountant cannot approve this; a Manager or the Owner decides")
        if action in ("reject", "rescan") and not reason.strip():
            raise ValidationError("reason", "required")
        if self.gateway is None:
            raise ValidationError("entry", "a decision needs the server")
        payload = {
            "client_doc_id": str(uuid.uuid4()), "id": invoice_id, "action": action, "base_version": row["version"],
            "signed_path": row["signed_path"], "reason": reason.strip(),
        }  # fmt: skip
        answer = self.gateway.call_rpc(RPC, {"payload": payload}, as_user=self.session.user_id)
        if answer.get("status") != "applied":
            raise ValidationError("entry", str(answer.get("reason") or "the server refused it"))
        with transaction(self.conn):
            apply_row(self.conn, answer["row"])


def _upsert(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    updates = ", ".join(f"{k}=excluded.{k}" for k in row if k != "id")
    insert = {"invoice_no": "", "invoice_date": "", "recipient_type": "", "recipient_name": "", "amount": "0",
              "purpose": "", "category": "", "method": "", "updated_at": utc_now()} | row  # fmt: skip
    conn.execute(
        f"INSERT INTO payment_invoice ({', '.join(insert)}) VALUES ({', '.join('?' * len(insert))}) "  # noqa: S608
        f"ON CONFLICT (id) DO UPDATE SET {updates}",
        list(insert.values()),
    )


def apply_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    """A row as the server holds it. Which local entry used it is kept."""
    local = {r[1] for r in conn.execute("PRAGMA table_info(payment_invoice)")} - {"local_document_id"}
    values = {k: v for k, v in row.items() if k in local}
    values["amount"] = str(row["amount"])
    values["history"] = json.dumps(row.get("history") or [])
    values["sync_state"] = "synced"
    _upsert(conn, values)


def apply_server_result(conn: sqlite3.Connection, invoice_id: str, outcome: str, result: dict[str, Any]) -> None:
    applied = outcome in ("applied", "duplicate")
    conn.execute(
        "UPDATE payment_invoice SET sync_state=?, version=coalesce(?, version) WHERE id=?",
        ("synced" if applied else outcome, result.get("version") if applied else None, invoice_id),
    )
    if applied and result.get("version") is not None:
        rebase_pending(conn, ENTITY, invoice_id, int(result["version"]))


def on_resend(conn: sqlite3.Connection, invoice_id: str) -> None:
    conn.execute("UPDATE payment_invoice SET sync_state='pending' WHERE id=?", (invoice_id,))


def on_cancel(conn: sqlite3.Connection, invoice_id: str, never_created: bool, still_open: bool) -> None:
    """A queued change given up in Sync Conflicts: show what the server holds again."""
    if never_created:  # kept, never deleted
        conn.execute("UPDATE payment_invoice SET status='cancelled', sync_state='rejected' WHERE id=?", (invoice_id,))
        return
    conn.execute(
        "UPDATE payment_invoice SET sync_state=? WHERE id=?", ("pending" if still_open else "synced", invoice_id)
    )
    if not still_open:  # the cursor may already be past this row
        conn.execute("DELETE FROM sync_cursor WHERE stream='payment_invoices'")


STREAM = Stream("payment_invoices", "sf_pull_payment_invoices", ENTITY, apply_row)


def paid_out(doc_type: str, data: dict[str, Any]) -> Decimal:
    """The money an entry pays out; 0 = none (on credit, or a settlement that only collects)."""
    if doc_type not in PAYING or (doc_type == "expense" and not data.get("paid_from")):
        return Decimal(0)
    return Decimal(str(data.get("refund" if doc_type == "sales_return" else "amount") or 0))


def fits(row: sqlite3.Row, doc_type: str, data: dict[str, Any], party_id: str | None) -> bool:
    """The same rule as private.invoice_fits on the server."""
    if Decimal(row["amount"]) != paid_out(doc_type, data):
        return False
    category, who = row["category"], row["recipient_id"]
    if doc_type == "payment":
        return category in ("Supplier payment", "Contractor payment", "Other") and who == party_id
    if doc_type == "expense":
        return category in ("Expense", "Reimbursement")
    if doc_type == "sales_return":
        return category == "Refund" and who == party_id
    wanted = "Advance" if doc_type == "advance" else "Salary"
    return category == wanted and who == data.get("employee_id")


def claim(conn: sqlite3.Connection, doc_id: str, doc_type: str, data: dict[str, Any], party_id: str | None,
          parent_id: str | None, old: dict[str, Any] | None) -> None:  # fmt: skip
    """Called in the Save transaction of every posted entry: a paying entry needs an approved invoice."""
    if not paid_out(doc_type, data):
        return
    if parent_id:
        parent = conn.execute("SELECT doc_type FROM document WHERE id=?", (parent_id,)).fetchone()
        if parent and parent[0] in PAYING:
            return
    linked = conn.execute(
        "SELECT * FROM payment_invoice WHERE local_document_id=? OR paid_document_id=?", (doc_id, doc_id)
    ).fetchone()
    if linked:
        if not fits(linked, doc_type, data, party_id):
            raise ValidationError("amount", f"this entry no longer matches payment invoice {linked['invoice_no']}")
        return
    if not is_on(conn, SWITCH):
        return
    same = old and all(old["data"].get(k) == data.get(k) for k in ("party_id", "employee_id"))
    if old and same and paid_out(doc_type, old["data"]) == paid_out(doc_type, data):
        return  # saved before the switch was on, and what is paid is unchanged
    free = conn.execute(
        f"SELECT p.* FROM payment_invoice p WHERE p.status='approved' AND NOT {_LIVE_PAYMENT} "  # noqa: S608
        "ORDER BY p.decided_at, p.id"
    ).fetchall()
    for row in free:
        if fits(row, doc_type, data, party_id):
            conn.execute("UPDATE payment_invoice SET local_document_id=? WHERE id=?", (doc_id, row["id"]))
            return
    raise ValidationError(
        "amount",
        "no approved payment invoice for this recipient and amount. Create one under Finance > Payment Invoices",
    )
