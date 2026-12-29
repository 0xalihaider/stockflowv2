"""Upload queue for photos and PDFs (SYNC-14, SYNC-15). Pure Python, like the rest of the sync loop.

A document never waits for its file; the file waits for its document. The upload and the link to the record are
both safe to repeat. The local file is kept after upload, so this PC still shows it without internet (SYNC-15
allows removing it only after both are confirmed; it does not require that).
"""

from __future__ import annotations

import sqlite3
import uuid
from pathlib import Path
from typing import Any, Protocol

from stockflow.infrastructure.db.connection import transaction
from stockflow.infrastructure.images import Prepared
from stockflow.sync.engine import OtherUser, ServerFault, UploadRefused
from stockflow.sync.outbox import utc_now


class UploadGateway(Protocol):
    def upload(self, path: str, data: bytes, content_type: str, *, as_user: str) -> None: ...

    def call_rpc(self, rpc: str, params: dict[str, Any], *, as_user: str | None = None) -> dict[str, Any]: ...


def queue(conn: sqlite3.Connection, file: Prepared, *, entity: str, entity_id: str, author_id: str | None) -> str:
    """Remember a prepared file for upload. Call inside the transaction that saves its document (SYNC-01)."""
    if not conn.in_transaction:
        raise RuntimeError("queue() must be called inside the same transaction as the business write")
    attachment_id = str(uuid.uuid4())
    conn.execute(
        "INSERT INTO attachment (id, owner_entity, owner_id, sha256, local_path, byte_size, author_id, created_at) "
        "VALUES (?,?,?,?,?,?,?,?)",
        (attachment_id, entity, entity_id, file.sha256, str(file.path), file.size, author_id, utc_now()),
    )
    return attachment_id


def _document_is_on_the_server(conn: sqlite3.Connection, entity: str, entity_id: str) -> bool:
    statuses = {  # a document's photo is named by its type; its outbox entity is "document"
        r[0]
        for r in conn.execute(
            "SELECT status FROM outbox WHERE entity IN (?, 'document') AND entity_id=?", (entity, entity_id)
        )
    }
    if statuses - {"done", "cancelled"}:
        return False  # still queued or refused
    return not statuses or "done" in statuses  # only cancelled entries: it was never created


def _mark(conn: sqlite3.Connection, attachment_id: str, status: str, path: str | None, error: str | None) -> None:
    with transaction(conn):
        conn.execute(
            "UPDATE attachment SET status=?, remote_path=?, last_error=? WHERE id=?",
            (status, path, error, attachment_id),
        )


def requeue_failed(conn: sqlite3.Connection) -> None:
    """Try refused photos once more (a server setting or permission may have been put right). Called at start."""
    with transaction(conn):
        conn.execute("UPDATE attachment SET status='pending' WHERE status='failed'")


def upload_pending(conn: sqlite3.Connection, gateway: UploadGateway) -> int:
    """Upload what is ready. Returns how many were confirmed. Network and sign-in errors are left to the caller."""
    done = 0
    for row in conn.execute("SELECT * FROM attachment WHERE status='pending' ORDER BY created_at, id").fetchall():
        entity, entity_id, author = row["owner_entity"], row["owner_id"], row["author_id"]
        if author is None or not _document_is_on_the_server(conn, entity, entity_id):
            continue
        local = Path(row["local_path"])
        try:
            data = local.read_bytes()
        except OSError:
            _mark(conn, row["id"], "failed", None, f"the file is missing on this PC: {local.name}")
            continue
        remote = f"{entity}/{entity_id}/{local.name}"
        content_type = Prepared(row["sha256"], local, row["byte_size"]).content_type
        try:
            gateway.upload(remote, data, content_type, as_user=author)
            payload = {"client_doc_id": row["id"], "entity": entity, "entity_id": entity_id, "path": remote}
            answer = gateway.call_rpc("sf_attach", {"payload": payload}, as_user=author)
        except OtherUser:
            continue
        except ServerFault as exc:  # the server broke on this file: the others still go (SYNC-04)
            _mark(conn, row["id"], "pending", None, str(exc)[:500])
            continue
        except UploadRefused as exc:
            _mark(conn, row["id"], "failed", None, str(exc)[:500])
            continue
        status = answer.get("original_status") if answer.get("status") == "duplicate" else answer.get("status")
        if status != "applied":
            _mark(conn, row["id"], "failed", None, str(answer.get("reason", answer))[:500])
            continue
        _mark(conn, row["id"], "uploaded", remote, None)
        done += 1
    return done
