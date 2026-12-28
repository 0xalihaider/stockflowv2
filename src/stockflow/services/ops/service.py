"""Saving, editing and cancelling every document (ADR-0003).

One transaction: permission, reversal of the old version, the type's checks and lines, outbox and audit. The server
function sf_save_document repeats all of it.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from datetime import date, datetime
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.pay import PAY_DOCS
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.infrastructure.images import Prepared
from stockflow.services import approvals, books, payment_auth
from stockflow.services.feature_service import require_client_stock, require_document
from stockflow.services.field_service import LINE_KEYS, Locks, hidden, without
from stockflow.services.month_lock import check_month_open
from stockflow.services.number_series import FORMATS, LocalSeries, device_code
from stockflow.services.ops import advances, weaving
from stockflow.services.ops.attendance import Attendance
from stockflow.services.ops.base import (
    Built,
    Context,
    DocType,
    NeedsConfirmation,
    as_date,
    check_not_negative,
    child_post_id,
    need_open_order,
    s,
)
from stockflow.services.ops.client_return import ClientYarnReturn
from stockflow.services.ops.contract_sheet import ContractSheet
from stockflow.services.ops.debit_note import DebitNote
from stockflow.services.ops.direct_beam import DirectBeam
from stockflow.services.ops.earnings import EarningAdjustment, cancelled
from stockflow.services.ops.final_settlement import FinalSettlement
from stockflow.services.ops.finance import (
    AccountTransfer,
    CashClosing,
    ChequeStatus,
    Expense,
    LedgerEntry,
    MonthLock,
    PurchaseBill,
    Receipt,
)
from stockflow.services.ops.inventory import JobWorkDelivery, StockAdjustment, WasteSale
from stockflow.services.ops.opening import OpeningBeams, OpeningLots, OpeningThans, OpeningWaste, OpeningYarn
from stockflow.services.ops.packing import InhousePacking
from stockflow.services.ops.pay_worker import PayWorker
from stockflow.services.ops.processing import ProcessIssue
from stockflow.services.ops.purchase import BoraEntry, Payment
from stockflow.services.ops.purchase_return import YarnReturn
from stockflow.services.ops.receipt import ProcessReceipt, later_receipts
from stockflow.services.ops.salary_sheet import SalarySheet
from stockflow.services.ops.sales import (
    DispatchGatepass,
    GateLeft,
    OtherSale,
    SalesInvoice,
    SalesReturn,
    check_owner_cancel,
)
from stockflow.services.ops.sizing import ClientBeams, SizingInput, SizingOutput
from stockflow.services.ops.than_tools import ThanTool, UseChange
from stockflow.services.ops.unpack import Unpack
from stockflow.services.ops.waste import WasteDisposal, write_off_new
from stockflow.services.ops.weaving import (
    BanaIssue,
    BeamFinish,
    BeamLoading,
    BeamTransfer,
    Doffing,
    JobOrder,
    LoomState,
    Production,
)
from stockflow.services.ops.worker_advances import Advance, AdvanceWriteOff
from stockflow.services.pc_duties import check_pc_duty
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read
from stockflow.sync import uploads
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

RPC = "sf_save_document"
DECIDE_RPC = "sf_decide_approval"
# the entries made with another one, when its request is approved
CHILD_KEYS = ("payment_id", "payment_no", "debit_note_id", "debit_note_no", "advance_id", "advance_no")
TYPES: dict[str, DocType] = {
    t.name: t
    for t in (
        BoraEntry(), SizingInput(), SizingOutput(), ClientBeams(), BeamLoading(), BeamFinish(), Production(),
        Doffing(), LoomState(), JobOrder(), Payment(), JobWorkDelivery(), WasteSale(), StockAdjustment(),
        DebitNote(), EarningAdjustment(), Attendance(), Advance(), AdvanceWriteOff(),
        SalarySheet(), ContractSheet(), PayWorker(), FinalSettlement(), YarnReturn(), DirectBeam(),
        BeamTransfer(), BanaIssue(), ClientYarnReturn(), ProcessIssue(),
        ProcessReceipt(), InhousePacking(), Unpack(), WasteDisposal(), ThanTool(), UseChange(),
        OpeningYarn(), OpeningBeams(),
        OpeningThans(),
        OpeningLots(), OpeningWaste(), SalesInvoice(), OtherSale(), DispatchGatepass(), GateLeft(),
        SalesReturn(), PurchaseBill(), Receipt(), ChequeStatus(), LedgerEntry(), AccountTransfer(), CashClosing(),
        Expense(), MonthLock(),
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
        self._require_pay(row["doc_type"])
        shown = self._shown(row, hidden(self.conn, self.session, row["doc_type"], ruled_only=True))
        return shown | {"revision": self._revision(row)}

    def _sees(self, doc_type: str) -> bool:
        return doc_type not in PAY_DOCS or self.session.permissions.has_flag("view_salaries")

    def _require_pay(self, doc_type: str) -> None:
        """Entries that are nothing but pay need view_salaries, whatever the page grant says (PERM-09)."""
        if not self._sees(doc_type):
            raise PermissionDenied("Your role does not see salaries")

    def _revision(self, row: dict[str, Any]) -> int:
        """The version the server will hold once everything queued here is sent: it moves with every change, made
        here or pulled, and stays the same when an own change is accepted (SYNC-26)."""
        waiting = self.conn.execute(
            "SELECT count(*) FROM outbox WHERE entity='document' AND entity_id=? "
            "AND status NOT IN ('done', 'cancelled')",
            (row["id"],),
        ).fetchone()
        return int(row["version"] + waiting[0])

    def _check_current(self, old: dict[str, Any], based_on: int | None) -> None:
        """Refuse a change based on a copy of the entry that is no longer the latest (CC-69)."""
        if based_on is None or based_on == self._revision(old):
            return
        at = datetime.fromisoformat(old["updated_at"]).astimezone()
        who = old["updated_by_name"] or "another user"
        raise ValidationError("entry", f"changed by {who} at {at:%d-%m-%Y %H:%M}; reload and try again")

    @staticmethod
    def _shown(row: dict[str, Any], names: frozenset[str]) -> dict[str, Any]:
        """The entry as this user may see it (Field Visibility, PERM-13)."""
        out = {k: v for k, v in row.items() if k not in names and not (k == "party_name" and "party_id" in names)}
        return out | {"data": without(row["data"], names)}

    def entries(self, doc_type: str, *, offset: int = 0, limit: int = 200) -> list[dict[str, Any]]:
        kind = TYPES[doc_type]
        self.session.permissions.require(kind.menu, "view")
        if not self._sees(doc_type):
            return []
        rows = self.conn.execute(
            "SELECT d.*, p.party_name FROM document AS d LEFT JOIN party AS p ON p.id = d.party_id "
            "WHERE d.doc_type=? ORDER BY d.doc_date DESC, d.created_at DESC, d.doc_no DESC LIMIT ? OFFSET ?",
            (doc_type, limit, offset),
        ).fetchall()
        out = [_row(r) for r in rows]
        for row in out:
            row["status_text"] = approvals.state_text(row) or kind.status_text(self.conn, row)
        names = hidden(self.conn, self.session, doc_type, ruled_only=True)
        return [self._shown(row, names) for row in out]

    def requests(self) -> list[dict[str, Any]]:
        """Requests this user may decide, oldest first (the Approvals queue)."""
        rows = self.conn.execute("SELECT * FROM document WHERE status='pending' ORDER BY created_at, doc_no")
        return [
            self._shown(row, hidden(self.conn, self.session, row["doc_type"], ruled_only=True))
            for row in map(_row, rows.fetchall())
            if approvals.may_decide(self.session, row["approval_kind"])
            and self._sees(row["doc_type"])
            and self.session.permissions.can(TYPES[row["doc_type"]].menu, "view")
        ]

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
            return without(result.data, hidden(self.conn, self.session, doc_type, ruled_only=True)), result.warnings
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
        based_on: int | None = None,
    ) -> str:
        """A new entry, or a new version of `doc_id`. `post_id` is fixed when the form opens (SYNC-03), and
        `based_on` is the `revision` of the entry the form was filled from (SYNC-26)."""
        kind = TYPES[doc_type]
        if kind.child_only:
            raise ValidationError("entry", f"a {kind.title} is made by the entry it belongs to")
        post_id = post_id or str(uuid.uuid4())
        with transaction(self.conn):
            done = self.conn.execute("SELECT entity_id FROM outbox WHERE client_doc_id=?", (post_id,)).fetchone()
            if done:
                return str(done[0])
            self._require_pay(doc_type)
            require_document(self.conn, doc_type)  # cancel stays open: a saved entry can always be undone
            old = self._find(doc_id) if doc_id else None
            doc_id = doc_id or str(uuid.uuid4())
            locks = Locks(self.conn, self.session, doc_type, old["data"] if old else None)
            typed, data = data, locks.clean(data)
            on = as_date(data.get("date") or date.today())
            if old is None:
                self.session.permissions.require(kind.menu, "add", f"Your role cannot add {kind.title}")
                if doc_type not in (
                    "attendance",
                    "advance_write_off",
                    "gate_left",
                ):  # no series, not a than: no PC duty
                    duty = doc_type if doc_type in FORMATS else "than"
                    check_pc_duty(self.conn, duty, online=not self.session.offline)
            else:
                if old["doc_type"] != doc_type:
                    raise ValidationError("entry", "is a different kind of entry")
                if not kind.editable:
                    raise ValidationError("entry", "is never edited: cancel it with a reason and enter it again")
                self._check_current(old, based_on)
                self._may_change(old, "edit")
                if not reason.strip():
                    raise ValidationError("reason", "required")
                self._reverse(old, post_id, reason)
            ctx = Context(self.conn, self.session, doc_id, post_id, on, "", old)
            ctx.doc_no = old["doc_no"] if old else kind.number(ctx, data)
            built = kind.build(ctx, data)
            locks.check(typed, built.data)
            stored = dict(built.data)
            version = old["version"] if old else 0
            request = kind.approval(ctx, stored)
            uses = built.uses + weaving.moves(self.conn, built.uses)
            self._store(
                doc_id, doc_type, ctx, stored, built.party_id, uses, built.creates, old,
                status="pending" if request else "active", approval_kind=request or None,
            )  # fmt: skip
            if request:  # posts nothing until approved (PERM-17)
                check_month_open(self.conn, on)
                ctx.warnings.append("needs approval: nothing is posted until it is approved")
            else:
                self._post(ctx, built, stored, version)
            if preview:
                raise _Preview(stored, ctx.warnings)
            if ctx.warnings and not accept_warnings:
                raise NeedsConfirmation(ctx.warnings)
            sent = self._sendable(doc_type, stored, old)
            self._send(doc_id, doc_type, "save", version, post_id, ctx.doc_no, reason, sent, stored, request=request)
            if photo is not None:  # uploaded after the entry is on the server (SYNC-14)
                uploads.queue(self.conn, photo, entity=doc_type, entity_id=doc_id, author_id=self.session.user_id)
            audit(
                self.conn,
                user_id=self.session.user_id,
                action="edit" if old else "create",
                entity="document",
                entity_id=doc_id,
                detail={"doc_no": ctx.doc_no, "reason": reason, "warnings": ctx.warnings, "approval": request,
                        "old": old["data"] if old else None, "new": stored},
            )  # fmt: skip
        return doc_id

    def cancel(self, doc_id: str, reason: str, *, based_on: int | None = None) -> None:
        post_id = str(uuid.uuid4())
        with transaction(self.conn):
            old = self._find(doc_id)
            if old is None:
                raise ValidationError("entry", "not found")
            parent = self._find(old["parent_id"]) if old["parent_id"] else None
            if old["doc_type"] == "other_sale" and parent is not None:
                old, doc_id, based_on = parent, parent["id"], None
            self._require_pay(old["doc_type"])
            self._check_current(old, based_on)
            self._may_change(old, "cancel")
            if not reason.strip():
                raise ValidationError("reason", "required")
            if old["doc_type"] == "final_settlement":  # BUG-14: its cancel brings back a balance
                worker = self.conn.execute(
                    "SELECT name, active FROM employee WHERE id=?", (old["data"]["employee_id"],)
                ).fetchone()
                if worker is not None and not worker["active"]:
                    raise ValidationError("entry", f"make {worker['name']} active again first")
            self._reverse(old, post_id, reason)
            if old["doc_type"] == "beam_transfer":
                weaving.check_room(self.conn, old["data"]["loom_id"])
            if old["doc_type"] == "client_yarn_return":  # the yarn comes back: a closed order would hold it
                need_open_order(self.conn, old["data"]["order_id"], "entry")
            on = as_date(old["doc_date"])
            cancelled(Context(self.conn, self.session, doc_id, post_id, on, old["doc_no"], old), old)
            check_not_negative(self.conn, doc_id)
            self.conn.execute(
                "UPDATE document SET cancel_reason=?, sync_state='pending', updated_at=?, updated_by_name=? "
                "WHERE id=? OR parent_id=?",
                (reason.strip(), utc_now(), self.session.full_name, doc_id, doc_id),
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

    def approve(self, doc_id: str, reason: str, *, based_on: int | None = None) -> None:
        """Post a pending request, once (PERM-17). It is built again, so today's stock and limits apply."""
        self._decide(doc_id, "approve", reason, based_on)

    def reject(self, doc_id: str, reason: str, *, based_on: int | None = None) -> None:
        """A rejected request is cancelled with the reason; it never posted anything."""
        self._decide(doc_id, "reject", reason, based_on)

    def _decide(self, doc_id: str, decision: str, reason: str, based_on: int | None) -> None:
        post_id, reason = str(uuid.uuid4()), reason.strip()
        with transaction(self.conn):
            old = self._find(doc_id)
            if old is None:
                raise ValidationError("entry", "not found")
            self._check_current(old, based_on)
            if old["status"] != "pending":
                raise ValidationError("entry", "is not waiting for approval")
            kind = TYPES[old["doc_type"]]
            self.session.permissions.require(kind.menu, "view")
            approvals.require_decider(self.session, old)
            if old["sync_state"] in ("rejected", "conflict"):
                raise ValidationError("entry", "the server refused it; settle it in Sync Conflicts first")
            if not reason:
                raise ValidationError("reason", "required")
            version, now, sent = old["version"], utc_now(), {}
            decided = {"decided_by": self.session.user_id, "decided_at": now, "decision_reason": reason}
            if decision == "reject":
                values = decided | {
                    "status": "cancelled",
                    "cancel_reason": reason,
                    "sync_state": "pending",
                    "updated_by_name": self.session.full_name,
                }
                self.conn.execute(
                    f"UPDATE document SET {', '.join(f'{k}=?' for k in values)}, updated_at=? WHERE id=?",  # noqa: S608
                    [*values.values(), now, doc_id],
                )
            else:
                require_document(self.conn, old["doc_type"])
                if hidden(self.conn, self.session, old["doc_type"]):  # nobody approves what they cannot see
                    raise PermissionDenied("Your role does not see all of this entry; it cannot approve it")
                ctx = Context(self.conn, self.session, doc_id, post_id, as_date(old["doc_date"]), old["doc_no"], old)
                built = kind.build(ctx, old["data"])
                stored = dict(built.data)
                self._store(
                    doc_id, old["doc_type"], ctx, stored, built.party_id, built.uses, built.creates, old,
                    approval_kind=old["approval_kind"], decided_by=self.session.user_id, decided_at=now,
                    decision_reason=reason,
                )  # fmt: skip
                self._post(ctx, built, stored, version)
                sent = {k: stored[k] for k in CHILD_KEYS if k in stored}
            enqueue(
                self.conn,
                rpc=DECIDE_RPC,
                entity="document",
                entity_id=doc_id,
                payload={"id": doc_id, "decision": decision, "base_version": version, "post_id": post_id,
                         "reason": reason, "data": sent},
                author_id=self.session.user_id,
                depends_on=self._depends(doc_id, old["data"]),
                client_doc_id=post_id,
            )  # fmt: skip
            audit(
                self.conn,
                user_id=self.session.user_id,
                action=decision,
                entity="document",
                entity_id=doc_id,
                detail={"doc_no": old["doc_no"], "reason": reason, "approval": old["approval_kind"],
                        "requested_by": old["created_by"]},
            )  # fmt: skip

    def offers(self, doc_id: str, action: str) -> bool:
        """Whether to show the Edit or Cancel button: permission, state and an open month (Part 4 §4.1). What
        depends on the entry is only checked by the action itself, which names it (BR-06)."""
        old = self._find(doc_id)
        if old is None or old["status"] == "cancelled" or old["parent_id"] or TYPES[old["doc_type"]].child_only:
            return False
        if old["sync_state"] in ("rejected", "conflict") or not self._allowed(old, action):
            return False
        if action == "edit" and not TYPES[old["doc_type"]].editable:
            return False
        try:
            check_month_open(self.conn, old["doc_date"])
        except ValidationError:
            return False
        return True

    def _allowed(self, old: dict[str, Any], action: str) -> bool:
        if self.session.permissions.can(TYPES[old["doc_type"]].menu, action):
            return True
        # PD-97: a status has no Edit, so the Owner takes a wrong one back and records it again
        if action == "cancel" and old["doc_type"] == "cheque_status":
            return self.session.role == "owner"
        return bool(  # a Manager's own entry of today (PD-07)
            action == "edit"
            and self.session.role == "manager"
            and read(self.conn, "manager_edit_own_same_day")
            and old["created_by"] == self.session.user_id
            and datetime.fromisoformat(old["created_at"]).astimezone().date() == date.today()
        )

    # -- inside the transaction ------------------------------------------------
    def _post(self, ctx: Context, built: Built, data: dict[str, Any], version: int) -> None:
        """The books, the checks that need them, and the entries made with this one."""
        posting = Posting(self.conn, ctx.post_id, ctx.doc_id, ctx.doc_no, ctx.on, self.session.user_id, version + 1)
        built.post(posting)
        row = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (ctx.doc_id,)).fetchone()
        write_off_new(posting, row[0] if row else "")  # before the stock check: a return may need it (BR-44)
        require_client_stock(self.conn, ctx.doc_id, version + 1)
        check_not_negative(self.conn, ctx.doc_id)
        self._debit_note(ctx, data, version)  # first: the claim comes off its own bill (PD-76)
        self._pay_now(ctx, data, version)
        self._over_pay(ctx, data, version)
        self._sell_waste(ctx, data, version)
        self._receive_now(ctx, data, version, posting)
        self._after_checks(ctx, data)

    def _may_change(self, old: dict[str, Any], action: str) -> None:
        kind = TYPES[old["doc_type"]]
        if old["status"] == "cancelled":
            raise ValidationError("entry", "is already cancelled")
        if old["sync_state"] in ("rejected", "conflict"):
            raise ValidationError("entry", "the server refused it; settle it in Sync Conflicts first")
        if old["doc_type"] == "month_lock":
            raise ValidationError("entry", "is never cancelled: lock or unlock the month again")
        if old["parent_id"]:
            raise ValidationError("entry", "was made by another entry; change that one")
        if not self._allowed(old, action):
            raise PermissionDenied(f"Your role cannot {action} saved {kind.title}")
        check_owner_cancel(self.session, kind)
        at_processor = old["doc_type"] == "stock_adjustment" and old["data"]["place"] == "at_processor"
        if at_processor and (later := later_receipts(self.conn, old)):  # BR-06: they were worked out from it
            raise ValidationError(
                "entry", f"cannot change: already used by {', '.join(later)}; cancel that receipt first"
            )
        if action == "edit" and kind.editable_when_used:
            return
        users = self.conn.execute(
            "SELECT DISTINCT d.doc_no FROM document_live AS d, json_each(d.uses) AS u "
            "WHERE d.id <> ? AND coalesce(d.parent_id, '') <> ? AND u.value IN (SELECT value FROM json_each(?)) "
            "ORDER BY d.doc_no",
            (old["id"], old["id"], json.dumps(old["creates"] + self._child_creates(old["id"]))),
        ).fetchall()
        if users:
            names = ", ".join(r[0] for r in users)
            raise ValidationError("entry", f"cannot change: already used by {names}")

    def _child_creates(self, doc_id: str) -> list[str]:
        rows = self.conn.execute("SELECT creates FROM document WHERE parent_id=? AND status='active'", (doc_id,))
        return [token for row in rows.fetchall() for token in json.loads(row[0])]

    def _reverse(self, old: dict[str, Any], post_id: str, reason: str, *, doc: str = "") -> None:
        """Undo the books and set the old version aside, so the new one is checked without it."""
        children = self.conn.execute(
            "SELECT * FROM document WHERE parent_id=? AND status='active'", (old["id"],)
        ).fetchall()
        for child in map(_row, children):
            self._reverse(child, child_post_id(post_id), reason, doc=doc or post_id)
        posting = Posting(
            self.conn,
            post_id,
            old["id"],
            old["doc_no"],
            as_date(old["doc_date"]),
            self.session.user_id,
            old["version"] + 1,
            doc=doc,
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
        *,
        status: str = "active",
        approval_kind: str | None = None,
        decided_by: str | None = None,
        decided_at: str | None = None,
        decision_reason: str | None = None,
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
            "status": status,
            "cancel_reason": None,
            "approval_kind": approval_kind,
            "decided_by": decided_by,
            "decided_at": decided_at,
            "decision_reason": decision_reason,
            "version": old["version"] if old else 0,
            "sync_state": "pending",
            "created_by": old["created_by"] if old else self.session.user_id,
            "created_at": old["created_at"] if old else now,
            "updated_at": now,
            "updated_by_name": self.session.full_name,
        }
        updates = ", ".join(f"{k}=excluded.{k}" for k in row if k != "id")
        self.conn.execute(
            f"INSERT INTO document ({', '.join(row)}) VALUES ({', '.join('?' * len(row))}) "  # noqa: S608
            f"ON CONFLICT (id) DO UPDATE SET {updates}",
            list(row.values()),
        )
        if status == "active":  # pending and cancelled entries pay nothing
            payment_auth.claim(self.conn, doc_id, doc_type, data, party_id, parent_id, old)

    def _debit_note(self, ctx: Context, data: dict[str, Any], version: int) -> None:
        """A claim made with the entry, against the bill it posted (FIN-19)."""
        if data.get("claim_amount", "0") == "0":
            return
        note = {
            "party_id": data["party_id"],
            "amount": data["claim_amount"],
            "bill_id": self._own_bill(ctx.doc_id),  # None: closed with nothing to bill
            "notes": f"Claim with {ctx.doc_no}",
        }
        self._child(ctx, data, version, "debit_note", 2, note)

    def _pay_now(self, ctx: Context, data: dict[str, Any], version: int) -> None:
        """Paid Now is a real payment made with the entry (FIN-11)."""
        paid = data.get("paid_now")
        if not paid or paid == "0":
            return
        bill_id = str(self._own_bill(ctx.doc_id))
        take = min(Decimal(paid), books.bill_state(self.conn, bill_id, ctx.on).balance)  # the rest is an advance
        payment = {
            "date": ctx.on.isoformat(),
            "party_id": data["party_id"],
            "amount": paid,
            "account_id": data["paid_from"],
            "allocations": [{"bill_id": bill_id, "amount": s(take)}] if take > 0 else [],
            "notes": f"Paid now with {ctx.doc_no}",
        }
        self._child(ctx, data, version, "payment", 1, payment)

    def _over_pay(self, ctx: Context, data: dict[str, Any], version: int) -> None:
        """What Pay Worker paid above what was unpaid is a real Advance made with it (PRD Part 11 §7.8)."""
        if data.get("new_advance", "0") == "0":
            return
        advance = {
            "date": ctx.on.isoformat(),
            "employee_id": data["employee_id"],
            "advance_type": "Advance",
            "amount": data["new_advance"],
            "paid_from": data["paid_from"],
            "recovery_plan": "full",
            "notes": f"Paid over with {ctx.doc_no}",
        }
        self._child(ctx, data, version, "advance", 1, advance)

    def _receive_now(self, ctx: Context, data: dict[str, Any], version: int, posting: Posting) -> None:
        """Received Now on a sale is a real receipt made with it (P7-10, FIN-11)."""
        received = data.get("received_now")
        if "dispatch" not in data or "lines" not in data or not received or received == "0":
            return
        bill_id = self._own_bill(ctx.doc_id)
        if bill_id is None:  # not a sale
            return
        take = min(Decimal(received), books.bill_state(self.conn, bill_id, ctx.on).balance)
        receipt = {
            "date": ctx.on.isoformat(),
            "party_id": data["party_id"],
            "amount": received,
            "account_id": data["received_into"],
            "allocations": [{"bill_id": bill_id, "amount": s(take)}] if take > 0 else [],
            "notes": f"Received with {ctx.doc_no}",
        }
        self._child(ctx, data, version, "receipt", 4, receipt)
        advances.apply(posting, data["party_id"], bill_id)

    def _sell_waste(self, ctx: Context, data: dict[str, Any], version: int) -> None:
        """Waste Disposal > Sell is a real Other Sale made with the entry (IV-10, BR-56)."""
        if data.get("action") != "sell" or data.get("disposal_reason") is None:
            return
        require_document(self.conn, "other_sale")
        self.session.permissions.require(TYPES["other_sale"].menu, "add", "Your role cannot add Other Sales")
        sale = {
            "date": ctx.on.isoformat(),
            "party_id": data["party_id"],
            "lines": [{"item": f"waste|{data['waste_source']}", "quantity": data["lbs"], "rate": data["rate"]}],
            "notes": f"Sold with {ctx.doc_no}",
        }
        try:
            self._child(ctx, data, version, "other_sale", 3, sale)
        except ValidationError as e:
            if e.field == "override_reason":
                raise ValidationError("party_id", "over the credit limit: make this sale in Other Sales") from e
            raise

    def _own_bill(self, doc_id: str) -> str | None:
        row = self.conn.execute(
            "SELECT id FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)", (doc_id,)
        ).fetchone()
        return str(row[0]) if row else None

    def _child(
        self,
        ctx: Context,
        data: dict[str, Any],
        version: int,
        doc_type: str,
        number: int,
        values: dict[str, Any],
    ) -> None:
        """An entry made and saved with its parent: it keeps its id and number through edits."""
        before = (ctx.old or {}).get("data", {})
        child_id = data.get(f"{doc_type}_id") or before.get(f"{doc_type}_id") or str(uuid.uuid4())
        old = self._find(child_id)
        kind = TYPES[doc_type]
        post_id = child_post_id(ctx.post_id, number)
        child = Context(self.conn, self.session, child_id, post_id, ctx.on, "", old)
        child.doc_no = old["doc_no"] if old else LocalSeries().next(self.conn, kind.series, ctx.on)
        built = kind.build(child, values)
        if kind.approval(child, built.data):  # a child is never held for approval: it has its own screen for that
            raise ValidationError("party_id", "over the credit limit: make this sale in Other Sales")
        ctx.warnings += child.warnings
        self._store(
            child_id, doc_type, child, built.data, built.party_id, built.uses, built.creates, old, parent_id=ctx.doc_id
        )
        posting = Posting(
            self.conn, post_id, child_id, child.doc_no, ctx.on, self.session.user_id, version + 1, doc=ctx.post_id
        )
        built.post(posting)
        data[f"{doc_type}_id"], data[f"{doc_type}_no"] = child_id, child.doc_no
        self.conn.execute("UPDATE document SET data=? WHERE id=?", (json.dumps(data), ctx.doc_id))

    def _after_checks(self, ctx: Context, data: dict[str, Any]) -> None:
        """Warnings that need the posted books: the supplier's limit to us (FIN-36, PD-13)."""
        if "bill_total" not in data or data["bill_total"] == "0":
            return
        from stockflow.services.ops.queries import limit_warning

        warning = limit_warning(self.conn, data["party_id"], self.session)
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
        full: dict[str, Any] | None = None,
        *,
        request: str = "",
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
                **({"request": request} if request else {}),
            },
            author_id=self.session.user_id,
            depends_on=self._depends(doc_id, data if full is None else full),
            client_doc_id=post_id,
        )

    def _sendable(self, doc_type: str, data: dict[str, Any], old: dict[str, Any] | None) -> dict[str, Any]:
        """Without what a rule hides, and on an edit what this PC was never sent: the server fills both in from
        its own record and settings, and refuses anything else (§4.2 rule 6)."""
        names = set(hidden(self.conn, self.session, doc_type, ruled_only=True))
        if old is not None:
            known = [old["data"], *(line for key in LINE_KEYS for line in old["data"].get(key) or [])]
            names |= {n for n in hidden(self.conn, self.session, doc_type) if not any(n in row for row in known)}
        return without(data, names)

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
    for lot in (row.get("data") or {}).get("lots") or []:
        if lot.get("kind") != "fent":
            series.seen(conn, f"{lot['kind']}_lot", lot["lot_no"].removesuffix("-B"))
    gatepass_no = (row.get("data") or {}).get("gatepass_no")
    for direction in ("gatepass_in", "gatepass_out"):
        if gatepass_no:
            series.seen(conn, direction, gatepass_no)


STREAM = Stream("documents", "sf_pull_documents", "document", apply_server_row)
