"""Saving, editing and cancelling every document (ADR-0003).

One transaction: permission, reversal of the old version, the type's checks and lines, outbox and audit. The server
function sf_save_document repeats all of it.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import date, datetime
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.infrastructure.images import Prepared
from stockflow.services.number_series import FORMATS, LocalSeries, device_code
from stockflow.services.ops.base import (
    Context,
    DocType,
    NeedsConfirmation,
    as_date,
    check_not_negative,
    child_post_id,
)
from stockflow.services.ops.inventory import JobWorkDelivery, StockAdjustment, WasteSale
from stockflow.services.ops.purchase import BoraEntry, Payment
from stockflow.services.ops.sizing import ClientBeams, SizingInput, SizingOutput
from stockflow.services.ops.weaving import (
    BeamFinish,
    BeamLoading,
    Doffing,
    JobOrder,
    LoomState,
    Production,
)
from stockflow.services.pc_duties import check_pc_duty
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read
from stockflow.sync import uploads
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

RPC = "sf_save_document"
TYPES: dict[str, DocType] = {
    t.name: t
    for t in (
        BoraEntry(), SizingInput(), SizingOutput(), ClientBeams(), BeamLoading(), BeamFinish(), Production(),
        Doffing(), LoomState(), JobOrder(), Payment(), JobWorkDelivery(), WasteSale(), StockAdjustment(),
    )
}  # fmt: skip


def _row(row: sqlite3.Row) -> dict[str, Any]:
    out = dict(row)
    for key in ("data", "uses", "creates"):
        out[key] = json.loads(out[key])
    return out


class _Preview(Exception):
    def __init__(self, data: dict[str, Any], warnings: list[str]) -> None:
        super().__init__()
        self.data, self.warnings = data, warnings


class DocumentService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session

    # -- reading -------------------------------------------------------------
    def get(self, doc_id: str) -> dict[str, Any]:
        row = self._find(doc_id)
        if row is None:
            raise ValidationError("entry", "not found")
        self.session.permissions.require(TYPES[row["doc_type"]].menu, "view")
        return row

    def entries(self, doc_type: str, *, offset: int = 0, limit: int = 200) -> list[dict[str, Any]]:
        kind = TYPES[doc_type]
        self.session.permissions.require(kind.menu, "view")
        rows = self.conn.execute(
            "SELECT d.*, p.party_name FROM document AS d LEFT JOIN party AS p ON p.id = d.party_id "
            "WHERE d.doc_type=? ORDER BY d.doc_date DESC, d.created_at DESC, d.doc_no DESC LIMIT ? OFFSET ?",
            (doc_type, limit, offset),
        ).fetchall()
        out = [_row(r) for r in rows]
        for row in out:
            row["status_text"] = "Cancelled" if row["status"] == "cancelled" else kind.status_text(self.conn, row)
        return out

    def _find(self, doc_id: str) -> dict[str, Any] | None:
        row = self.conn.execute("SELECT * FROM document WHERE id=?", (doc_id,)).fetchone()
        return _row(row) if row else None

    def preview(
        self, doc_type: str, data: dict[str, Any], *, doc_id: str | None = None
    ) -> tuple[dict[str, Any], list[str]]:
        """What a save would calculate and warn about. Everything is rolled back."""
        try:
            self.save(doc_type, data, doc_id=doc_id, reason="preview", preview=True)
        except _Preview as result:
            return result.data, result.warnings
        raise ValidationError("entry", "nothing to calculate")

    # -- writing -------------------------------------------------------------
    def save(
        self,
        doc_type: str,
        data: dict[str, Any],
        *,
        doc_id: str | None = None,
        post_id: str | None = None,
        reason: str = "",
        accept_warnings: bool = False,
        photo: Prepared | None = None,
        preview: bool = False,
    ) -> str:
        """A new entry, or a new version of `doc_id`. `post_id` is fixed when the form opens (SYNC-03)."""
        kind = TYPES[doc_type]
        post_id = post_id or str(uuid.uuid4())
        with transaction(self.conn):
            done = self.conn.execute("SELECT entity_id FROM outbox WHERE client_doc_id=?", (post_id,)).fetchone()
            if done:
                return str(done[0])
            old = self._find(doc_id) if doc_id else None
            doc_id = doc_id or str(uuid.uuid4())
            on = as_date(data.get("date") or date.today())
            if old is None:
                self.session.permissions.require(kind.menu, "add", f"Your role cannot add {kind.title}")
                check_pc_duty(self.conn, doc_type if doc_type in FORMATS else "than", online=not self.session.offline)
            else:
                if old["doc_type"] != doc_type:
                    raise ValidationError("entry", "is a different kind of entry")
                self._may_change(old, "edit")
                if not reason.strip():
                    raise ValidationError("reason", "required")
                self._reverse(old, post_id, reason)
            ctx = Context(self.conn, self.session, doc_id, post_id, on, "", old)
            ctx.doc_no = old["doc_no"] if old else kind.number(ctx, data)
            built = kind.build(ctx, data)
            stored = dict(built.data)
            version = old["version"] if old else 0
            self._store(doc_id, doc_type, ctx, stored, built.party_id, built.uses, built.creates, old)
            posting = Posting(self.conn, post_id, doc_id, ctx.doc_no, on, self.session.user_id, version + 1)
            built.post(posting)
            check_not_negative(self.conn, doc_id)
            self._pay_now(ctx, stored, version)
            self._after_checks(ctx, stored)
            if preview:
                raise _Preview(stored, ctx.warnings)
            if ctx.warnings and not accept_warnings:
                raise NeedsConfirmation(ctx.warnings)
            self._send(doc_id, doc_type, "save", version, post_id, ctx.doc_no, reason, stored)
            if photo is not None:  # uploaded after the entry is on the server (SYNC-14)
                uploads.queue(self.conn, photo, entity=doc_type, entity_id=doc_id, author_id=self.session.user_id)
            audit(
                self.conn,
                user_id=self.session.user_id,
                action="edit" if old else "create",
                entity="document",
                entity_id=doc_id,
                detail={"doc_no": ctx.doc_no, "reason": reason, "warnings": ctx.warnings,
                        "old": old["data"] if old else None, "new": stored},
            )  # fmt: skip
        return doc_id

    def cancel(self, doc_id: str, reason: str) -> None:
        post_id = str(uuid.uuid4())
        with transaction(self.conn):
            old = self._find(doc_id)
            if old is None:
                raise ValidationError("entry", "not found")
            self._may_change(old, "cancel")
            if not reason.strip():
                raise ValidationError("reason", "required")
            self._reverse(old, post_id, reason)
            check_not_negative(self.conn, doc_id)
            self.conn.execute(
                "UPDATE document SET cancel_reason=?, sync_state='pending', updated_at=? WHERE id=? OR parent_id=?",
                (reason.strip(), utc_now(), doc_id, doc_id),
            )
            self._send(doc_id, old["doc_type"], "cancel", old["version"], post_id, old["doc_no"], reason, {})
            audit(
                self.conn,
                user_id=self.session.user_id,
                action="cancel",
                entity="document",
                entity_id=doc_id,
                detail={"doc_no": old["doc_no"], "reason": reason, "old": old["data"]},
            )

    # -- inside the transaction ------------------------------------------------
    def _may_change(self, old: dict[str, Any], action: str) -> None:
        kind = TYPES[old["doc_type"]]
        if old["status"] == "cancelled":
            raise ValidationError("entry", "is already cancelled")
        if old["sync_state"] in ("rejected", "conflict"):
            raise ValidationError("entry", "the server refused it; settle it in Sync Conflicts first")
        if old["parent_id"]:
            raise ValidationError("entry", "was made by another entry; change that one")
        permissions = self.session.permissions
        if not permissions.can(kind.menu, action):
            own_today = (
                action == "edit"
                and self.session.role == "manager"
                and read(self.conn, "manager_edit_own_same_day")
                and old["created_by"] == self.session.user_id
                and datetime.fromisoformat(old["created_at"]).astimezone().date() == date.today()
            )
            if not own_today:
                raise PermissionDenied(f"Your role cannot {action} saved {kind.title}")
        if action == "edit" and kind.editable_when_used:
            return
        users = self.conn.execute(
            "SELECT DISTINCT d.doc_no FROM document_live AS d, json_each(d.uses) AS u "
            "WHERE d.id <> ? AND coalesce(d.parent_id, '') <> ? AND u.value IN (SELECT value FROM json_each(?)) "
            "ORDER BY d.doc_no",
            (old["id"], old["id"], json.dumps(old["creates"])),
        ).fetchall()
        if users:
            names = ", ".join(r[0] for r in users)
            raise ValidationError("entry", f"cannot change: already used by {names}")

    def _reverse(self, old: dict[str, Any], post_id: str, reason: str) -> None:
        """Undo the books and set the old version aside, so the new one is checked without it."""
        children = self.conn.execute(
            "SELECT * FROM document WHERE parent_id=? AND status='active'", (old["id"],)
        ).fetchall()
        for child in map(_row, children):
            self._reverse(child, child_post_id(post_id), reason)
        posting = Posting(
            self.conn,
            post_id,
            old["id"],
            old["doc_no"],
            as_date(old["doc_date"]),
            self.session.user_id,
            old["version"] + 1,
        )
        posting.reverse(reason=reason, required=False)
        self.conn.execute("UPDATE document SET status='cancelled' WHERE id=?", (old["id"],))

    def _store(
        self,
        doc_id: str,
        doc_type: str,
        ctx: Context,
        data: dict[str, Any],
        party_id: str | None,
        uses: list[str],
        creates: list[str],
        old: dict[str, Any] | None,
        parent_id: str | None = None,
    ) -> None:
        now = utc_now()
        row = {
            "id": doc_id,
            "doc_type": doc_type,
            "doc_no": ctx.doc_no,
            "doc_date": ctx.on.isoformat(),
            "party_id": party_id,
            "data": json.dumps(data),
            "uses": json.dumps(uses),
            "creates": json.dumps(creates),
            "parent_id": parent_id,
            "status": "active",
            "cancel_reason": None,
            "version": old["version"] if old else 0,
            "sync_state": "pending",
            "created_by": old["created_by"] if old else self.session.user_id,
            "created_at": old["created_at"] if old else now,
            "updated_at": now,
        }
        updates = ", ".join(f"{k}=excluded.{k}" for k in row if k != "id")
        self.conn.execute(
            f"INSERT INTO document ({', '.join(row)}) VALUES ({', '.join('?' * len(row))}) "  # noqa: S608
            f"ON CONFLICT (id) DO UPDATE SET {updates}",
            list(row.values()),
        )

    def _pay_now(self, ctx: Context, data: dict[str, Any], version: int) -> None:
        """Paid Now is a real payment made with the entry (FIN-11)."""
        paid = data.get("paid_now")
        if not paid or paid == "0":
            return
        bill = self.conn.execute(
            "SELECT id FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)",
            (ctx.doc_id,),
        ).fetchone()
        before = (ctx.old or {}).get("data", {})
        child_id = before.get("payment_id") or str(uuid.uuid4())
        old = self._find(child_id)
        payment = {
            "date": ctx.on.isoformat(),
            "party_id": data["party_id"],
            "amount": paid,
            "account_id": data["paid_from"],
            "allocations": [{"bill_id": bill[0], "amount": paid}],
            "notes": f"Paid now with {ctx.doc_no}",
        }
        child = Context(self.conn, self.session, child_id, child_post_id(ctx.post_id), ctx.on, "", old)
        child.doc_no = old["doc_no"] if old else LocalSeries().next(self.conn, "payment", ctx.on)
        built = TYPES["payment"].build(child, payment)
        self._store(child_id, "payment", child, built.data, built.party_id, [], [], old, parent_id=ctx.doc_id)
        built.post(Posting(self.conn, child.post_id, child_id, child.doc_no, ctx.on, self.session.user_id, version + 1))
        data["payment_id"], data["payment_no"] = child_id, child.doc_no
        self.conn.execute("UPDATE document SET data=? WHERE id=?", (json.dumps(data), ctx.doc_id))

    def _after_checks(self, ctx: Context, data: dict[str, Any]) -> None:
        """Warnings that need the posted books: the supplier's limit to us (FIN-36, PD-13)."""
        if "bill_total" not in data or data["bill_total"] == "0":
            return
        from stockflow.services.ops.queries import limit_warning

        warning = limit_warning(self.conn, data["party_id"])
        if warning:
            ctx.warnings.append(warning)

    def _send(
        self,
        doc_id: str,
        doc_type: str,
        action: str,
        version: int,
        post_id: str,
        doc_no: str,
        reason: str,
        data: dict[str, Any],
    ) -> None:
        enqueue(
            self.conn,
            rpc=RPC,
            entity="document",
            entity_id=doc_id,
            payload={
                "id": doc_id,
                "doc_type": doc_type,
                "action": action,
                "base_version": version,
                "post_id": post_id,
                "doc_no": doc_no,
                "reason": reason.strip(),
                "data": data,
                "device_code": device_code(self.conn),
            },
            author_id=self.session.user_id,
            depends_on=self._depends(doc_id, data),
            client_doc_id=post_id,
        )

    def _depends(self, doc_id: str, data: dict[str, Any]) -> list[str]:
        """Unsent records this entry names must reach the server first (SYNC-24)."""
        row = self.conn.execute("SELECT uses FROM document WHERE id=?", (doc_id,)).fetchone()
        tokens = json.loads(row[0])
        found = self.conn.execute(
            "SELECT DISTINCT d.id FROM document AS d, json_each(d.creates) AS c "
            "WHERE c.value IN (SELECT value FROM json_each(?))",
            (json.dumps(tokens),),
        ).fetchall()
        ids = {r[0] for r in found}
        stack: list[Any] = [data]
        while stack:
            value = stack.pop()
            if isinstance(value, dict):
                stack += value.values()
            elif isinstance(value, list):
                stack += value
            elif isinstance(value, str) and len(value) == 36:
                ids.add(value)
        for allocation in data.get("allocations") or []:
            bill = self.conn.execute("SELECT source_id FROM bill WHERE id=?", (allocation["bill_id"],)).fetchone()
            ids |= {bill[0]} if bill else set()
        ids.discard(doc_id)
        rows = self.conn.execute(
            "SELECT client_doc_id FROM outbox WHERE entity_id IN (SELECT value FROM json_each(?)) "
            "AND status NOT IN ('done', 'cancelled') ORDER BY seq",
            (json.dumps(sorted(ids)),),
        ).fetchall()
        return [r[0] for r in rows]


# -- sync --------------------------------------------------------------------
def apply_server_result(conn: sqlite3.Connection, doc_id: str, outcome: str, result: dict[str, Any]) -> None:
    where = "WHERE id=? OR parent_id=?"
    if outcome not in ("applied", "duplicate"):
        conn.execute(f"UPDATE document SET sync_state=? {where}", (outcome, doc_id, doc_id))  # noqa: S608
        return
    version = result.get("version")
    if version:
        conn.execute(f"UPDATE document SET version=? {where}", (version, doc_id, doc_id))  # noqa: S608
        rebase_pending(conn, "document", doc_id, version)
    waiting = conn.execute(
        "SELECT 1 FROM outbox WHERE entity='document' AND entity_id=? AND status NOT IN ('done', 'cancelled')",
        (doc_id,),
    ).fetchone()
    state = "pending" if waiting else "synced"
    conn.execute(f"UPDATE document SET sync_state=? {where}", (state, doc_id, doc_id))  # noqa: S608


def on_resend(conn: sqlite3.Connection, doc_id: str) -> None:
    conn.execute("UPDATE document SET sync_state='pending' WHERE id=? OR parent_id=?", (doc_id, doc_id))


def on_cancel(conn: sqlite3.Connection, doc_id: str, never_created: bool, still_open: bool) -> None:
    if never_created:
        conn.execute("UPDATE document SET status='cancelled' WHERE id=? OR parent_id=?", (doc_id, doc_id))
        return
    state = "pending" if still_open else "synced"
    conn.execute("UPDATE document SET sync_state=? WHERE id=? OR parent_id=?", (state, doc_id, doc_id))
    conn.execute("DELETE FROM sync_cursor WHERE stream='documents'")  # fetch the server's version again


def apply_server_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    local = [r[1] for r in conn.execute("PRAGMA table_info(document)")]
    values = {k: v for k, v in row.items() if k in local}
    for key in ("data", "uses", "creates"):
        values[key] = json.dumps(values.get(key) or ([] if key != "data" else {}))
    values["sync_state"] = "synced"
    updates = ", ".join(f"{k}=excluded.{k}" for k in values if k != "id")
    conn.execute(
        f"INSERT INTO document ({', '.join(values)}) VALUES ({', '.join('?' * len(values))}) "  # noqa: S608
        f"ON CONFLICT (id) DO UPDATE SET {updates}",
        list(values.values()),
    )
    series = LocalSeries()
    kind = TYPES.get(row["doc_type"])
    if kind and kind.series:
        series.seen(conn, kind.series, row["doc_no"])
    gatepass_no = (row.get("data") or {}).get("gatepass_no")
    for direction in ("gatepass_in", "gatepass_out"):
        if gatepass_no:
            series.seen(conn, direction, gatepass_no)


STREAM = Stream("documents", "sf_pull_documents", "document", apply_server_row)
