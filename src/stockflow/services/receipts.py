"""Photos and PDFs held by the server, seen from another PC (SYNC-15, PERM-02).

A record's file list and each file are read as the signed-in user, so the server's row and storage policies decide who
may see them. Nothing is fetched until asked: opening an entry asks for its list, opening a file downloads that file.
A downloaded file is kept under the attachments folder and remembered, so it opens again without internet.

The gateway calls block: run `remote_paths` and `download` off the UI thread, `remember` on it.
"""

from __future__ import annotations

import hashlib
import os
import re
import sqlite3
import tempfile
import uuid
from pathlib import Path
from typing import Protocol

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import utc_now

# <kind>/<record id>/<sha-256>.<webp|pdf>, the only form the server accepts
_PATH = re.compile(r"^([a-z_]+)/([0-9a-f-]{36})/([0-9a-f]{64})\.(webp|pdf)$")


class ReceiptGateway(Protocol):
    def attachment_paths(self, record_id: str, *, as_user: str) -> list[str]: ...

    def download(self, path: str, *, as_user: str | None = None) -> bytes: ...


def name_of(path: str) -> str:
    return path.replace("\\", "/").rsplit("/", 1)[-1]


def remote_paths(gateway: ReceiptGateway, record_id: str, user_id: str) -> list[str]:
    """The record's files on the server that this user may read. Anything not of the expected form is ignored."""
    found = gateway.attachment_paths(record_id, as_user=user_id)
    return [p for p in found if (m := _PATH.match(p)) and m[2] == record_id]


def cached(store: Path, path: str) -> Path:
    name = name_of(path)
    return store / name[:2] / name


def download(gateway: ReceiptGateway, store: Path, path: str, user_id: str) -> Path:
    """One file into the cache. Its name is the hash of its content, so a damaged download is never kept."""
    match = _PATH.match(path)
    if match is None:
        raise ValidationError("photo", "this is not a stored file")
    target = cached(store, path)
    if target.is_file():
        return target
    data = gateway.download(path, as_user=user_id)
    if hashlib.sha256(data).hexdigest() != match[3]:
        raise ValidationError("photo", "the downloaded file is damaged; try again")
    target.parent.mkdir(parents=True, exist_ok=True)
    handle, name = tempfile.mkstemp(dir=target.parent, suffix=".part")
    with os.fdopen(handle, "wb") as out:
        out.write(data)
    os.replace(name, target)  # never a half-written file under the final name
    return target


def remember(conn: sqlite3.Connection, path: str, file: Path) -> None:
    """List this downloaded file with its record from now on, also without internet. It is never uploaded again."""
    match = _PATH.match(path)
    assert match is not None
    with transaction(conn):
        if conn.execute("SELECT 1 FROM attachment WHERE remote_path=?", (path,)).fetchone():
            conn.execute("UPDATE attachment SET local_path=? WHERE remote_path=?", (str(file), path))
            return
        conn.execute(
            "INSERT INTO attachment (id, owner_entity, owner_id, sha256, local_path, remote_path, byte_size, status, "
            "created_at) VALUES (?,?,?,?,?,?,?,'uploaded',?)",
            (str(uuid.uuid4()), match[1], match[2], match[3], str(file), path, file.stat().st_size, utc_now()),
        )
