"""Entries the server refused, or that clash with another PC's (SYNC-08, SYNC-09, BR-10).

Nothing is deleted. The Owner either resends the record as it stands now, as a new document, or cancels the
entry. Edit a record on its own screen before resending it.
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import (
    feature_service,
    field_help_service,
    field_service,
    masters,
    party_service,
    payment_auth,
    settings_service,
)
from stockflow.services.ops import service as documents
from stockflow.sync.outbox import audit, enqueue, utc_now

REFUSED = ("rejected", "conflict")
# entity -> (put the local record back to waiting, undo it locally after the last open entry was cancelled)
HANDLERS: dict[str, tuple[Callable[..., None], Callable[..., None]]] = {
    "party": (party_service.on_party_resend, party_service.on_party_cancel),
    **{entity: (masters.on_resend(m), masters.on_cancel(m)) for entity, m in masters.MASTERS.items()},
    "setting": (settings_service.on_resend, settings_service.on_cancel),
    "feature_switch": (feature_service.on_resend, feature_service.on_cancel),
    "field_rule": (field_service.on_resend, field_service.on_cancel),
    "field_help": (field_help_service.on_resend, field_help_service.on_cancel),
    "document": (documents.on_resend, documents.on_cancel),
    "payment_invoice": (payment_auth.on_resend, payment_auth.on_cancel),
}


@dataclass(frozen=True)
class Item:
    seq: int
    client_doc_id: str
    entity: str
    entity_id: str
    status: str
    reason: str
    author_id: str | None
    created_at: str
    payload: dict[str, Any]
    server_result: dict[str, Any]
    waiting_on: str | None  # a cancelled document this entry depends on: it can never be sent
    author_name: str | None  # None = this PC does not know who that is
    server_row: dict[str, Any] | None  # what the server holds, when this PC has downloaded it
    needs_approval: bool  # waiting, and its author can never send it: inactive, or not recorded


_OPEN_ROWS = (
    "SELECT o.*, (SELECT d.client_doc_id FROM json_each(o.depends_on) AS needed "
    "JOIN outbox AS d ON d.client_doc_id = needed.value WHERE d.status = 'cancelled' LIMIT 1) AS waiting_on, "
    "(SELECT full_name FROM session_profile WHERE user_id = o.author_id) AS author_name, "
    "(SELECT data FROM server_copy AS s WHERE s.entity = o.entity AND s.entity_id = o.entity_id) AS server_row, "
    "(o.status IN ('pending', 'retry') AND o.approved_by IS NULL AND (o.author_id IS NULL OR EXISTS "
    "(SELECT 1 FROM session_profile WHERE user_id = o.author_id AND inactive = 1))) AS needs_approval "
    "FROM outbox AS o WHERE o.status NOT IN ('done', 'cancelled')"
)


def _item(row: sqlite3.Row) -> Item:
    return Item(
        seq=row["seq"],
        client_doc_id=row["client_doc_id"],
        entity=row["entity"],
        entity_id=row["entity_id"],
        status=row["status"],
        reason=row["last_error"] or "",
        author_id=row["author_id"],
        created_at=row["created_at"],
        payload=json.loads(row["payload"]),
        server_result=json.loads(row["server_result"] or "{}"),
        waiting_on=row["waiting_on"],
        author_name=row["author_name"],
        server_row=json.loads(row["server_row"]) if row["server_row"] else None,
        needs_approval=bool(row["needs_approval"]),
    )


class ConflictService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session

    def list_open(self) -> list[Item]:
        """What only the Owner can move on: refused, clashing, stuck behind a cancelled one, or orphaned."""
        rows = self.conn.execute(f"{_OPEN_ROWS} ORDER BY o.seq").fetchall()
        return [i for i in map(_item, rows) if i.status in REFUSED or i.waiting_on or i.needs_approval]

    def held(self) -> list[tuple[Item, Item]]:
        """Entries waiting behind a listed one, each with that entry (SYNC-08, SYNC-24). Nothing to do on them."""
        rows = [_item(r) for r in self.conn.execute(f"{_OPEN_ROWS} ORDER BY o.seq").fetchall()]
        needs = {
            r["seq"]: set(json.loads(r["depends_on"]))
            for r in self.conn.execute("SELECT seq, depends_on FROM outbox WHERE status NOT IN ('done', 'cancelled')")
        }
        roots = self.list_open()
        placed = {(root.entity, root.entity_id) for root in roots}
        out: list[tuple[Item, Item]] = []
        for root in roots:
            ahead = {r.client_doc_id for r in rows if (r.entity, r.entity_id) == (root.entity, root.entity_id)}
            for row in rows:  # in save order, so a chain is met link by link
                record = (row.entity, row.entity_id)
                if record not in placed and needs[row.seq] & ahead:
                    placed.add(record)
                    ahead |= {r.client_doc_id for r in rows if (r.entity, r.entity_id) == record}
                    out.append((row, root))
        return out

    def approve(self, seq: int, reason: str) -> None:
        """Send an orphaned record's entries in the Owner's name; the server records both names."""
        reason = self._check(reason)
        with transaction(self.conn):
            item = self._load(seq)
            if not item.needs_approval:
                raise ValidationError("entry", "it does not need approval")
            for row in self._open_rows_of(item):
                if row.needs_approval:
                    self._approve(row.seq, reason)
                    self._audit("approve", row, reason, {})
            self.conn.execute(  # its files would otherwise wait for the same person for ever
                "UPDATE attachment SET author_id=? WHERE owner_id=? AND status='pending'",
                (self.session.user_id, item.entity_id),
            )

    def resend(self, seq: int, reason: str) -> str:
        """Send the record as it stands now under a new client_doc_id, in the Owner's name. Returns that id."""
        reason = self._check(reason)
        with transaction(self.conn):
            item = self._load(seq)
            if item.status not in REFUSED:
                raise ValidationError("entry", "only a refused entry can be resent; cancel this one")
            rows = self._open_rows_of(item)
            latest = rows[-1]
            payload = {k: v for k, v in latest.payload.items() if k != "client_doc_id"}
            if "base_version" in payload:  # start from what the server holds (a clash names its version)
                payload["base_version"] = item.server_result.get("version", item.payload["base_version"])
            replaced = {row.client_doc_id for row in rows}
            needs = [
                doc
                for row in rows
                for doc in json.loads(
                    self.conn.execute("SELECT depends_on FROM outbox WHERE seq=?", (row.seq,)).fetchone()[0]
                )
                if doc not in replaced
            ]
            rpc = self.conn.execute("SELECT rpc FROM outbox WHERE seq=?", (latest.seq,)).fetchone()[0]
            self._close(rows, reason)
            new_id = enqueue(
                self.conn,
                rpc=rpc,
                entity=item.entity,
                entity_id=item.entity_id,
                payload=payload,
                author_id=self.session.user_id,
                depends_on=needs,
            )
            for row in rows:
                self.conn.execute("UPDATE outbox SET replaced_by=? WHERE seq=?", (new_id, row.seq))
            if item.author_id != self.session.user_id:
                self.conn.execute("UPDATE outbox SET author_id=? WHERE client_doc_id=?", (item.author_id, new_id))
                self._approve(
                    self.conn.execute("SELECT seq FROM outbox WHERE client_doc_id=?", (new_id,)).fetchone()[0], reason
                )
            self._repoint(replaced, new_id)
            if item.entity in HANDLERS:
                HANDLERS[item.entity][0](self.conn, item.entity_id)
            self._audit("resend", item, reason, {"replaced_by": new_id})
        return new_id

    def cancel(self, seq: int, reason: str) -> None:
        """Give up on an entry. Later saves of the same record are then sent, unless it was never created."""
        reason = self._check(reason)
        with transaction(self.conn):
            item = self._load(seq)
            if item.status not in REFUSED and not item.waiting_on and not item.needs_approval:
                raise ValidationError("entry", "it is only waiting to upload")
            never_created = item.payload.get("base_version") == 0
            rows = self._open_rows_of(item) if never_created else [item]
            self._close(rows, reason)
            left = self._open_rows_of(item)
            # later saves of this record no longer wait for the cancelled one; other documents still do
            self._repoint({row.client_doc_id for row in rows}, None, only=[row.seq for row in left])
            if item.entity in HANDLERS:
                HANDLERS[item.entity][1](self.conn, item.entity_id, never_created, bool(left))
            self._audit("cancel", item, reason, {})
            for row in rows:  # another person's entry: the server's audit log gets both names too
                if row.author_id != self.session.user_id:
                    self._tell_server(row, reason)

    # -- inside the transaction ---------------------------------------------
    def _approve(self, seq: int, reason: str) -> None:
        self.conn.execute(
            "UPDATE outbox SET approved_by=?, approval_reason=?, next_attempt_at=NULL WHERE seq=?",
            (self.session.user_id, reason, seq),
        )

    def _tell_server(self, item: Item, reason: str) -> None:
        enqueue(
            self.conn,
            rpc="sf_record_resolution",
            entity="resolution",
            entity_id=item.client_doc_id,
            payload={
                "entity": item.entity,
                "cancelled_doc_id": item.client_doc_id,
                "author_id": item.author_id,
                "reason": reason,
            },
            author_id=self.session.user_id,
        )

    def _check(self, reason: str) -> str:
        if self.session.role != "owner" or self.session.user_id is None:
            raise PermissionDenied("Only the signed-in Owner resolves refused entries")
        if not reason.strip():
            raise ValidationError("reason", "required")
        return reason.strip()

    def _load(self, seq: int) -> Item:
        row = self.conn.execute(f"{_OPEN_ROWS} AND o.seq = ?", (seq,)).fetchone()
        if row is None:
            raise ValidationError("entry", "already dealt with")
        return _item(row)

    def _open_rows_of(self, item: Item) -> list[Item]:
        rows = self.conn.execute(
            f"{_OPEN_ROWS} AND o.entity = ? AND o.entity_id = ? ORDER BY o.seq", (item.entity, item.entity_id)
        ).fetchall()
        return [_item(row) for row in rows]

    def _close(self, rows: list[Item], reason: str) -> None:
        now = utc_now()
        for row in rows:
            self.conn.execute(
                "UPDATE outbox SET status='cancelled', resolved_at=?, resolved_by=?, resolution_reason=? WHERE seq=?",
                (now, self.session.user_id, reason, row.seq),
            )

    def _repoint(self, old: set[str], new: str | None, only: list[int] | None = None) -> None:
        """In other open entries, depend on `new` instead of any of `old` (or on nothing)."""
        for row in self.conn.execute(f"{_OPEN_ROWS}").fetchall():
            needs = json.loads(row["depends_on"])
            if (only is not None and row["seq"] not in only) or not old.intersection(needs):
                continue
            if row["client_doc_id"] == new:
                continue
            kept = [new if doc in old else doc for doc in needs]
            self.conn.execute(
                "UPDATE outbox SET depends_on=? WHERE seq=?",
                (json.dumps(list(dict.fromkeys(d for d in kept if d))), row["seq"]),
            )

    def _audit(self, action: str, item: Item, reason: str, extra: dict[str, Any]) -> None:
        detail = {"client_doc_id": item.client_doc_id, "reason": reason, "author_id": item.author_id, **extra}
        audit(
            self.conn,
            user_id=self.session.user_id,
            action=action,
            entity=item.entity,
            entity_id=item.entity_id,
            detail={**detail, "payload": item.payload},
        )
