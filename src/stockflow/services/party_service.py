"""Parties master (PRD Part 10 §7.1, subset): the worked example of the save pattern.

Pattern for every screen (see .claude/skills/stockflow-feature-builder):
  validate -> permission check -> ONE local transaction (business rows + outbox + audit) -> return.
The server RPC re-validates and re-checks permissions (PERM-02, SYNC-12).
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

PARTY_TYPES = ("Company", "Person")
PARTY_ROLES = ("Supplier", "Buyer", "Sizing Unit", "Job Work Client", "Transporter", "Waste Buyer", "Other")
PERM = "masters.parties"
CREDIT_PERM = "masters.credit_limits"  # its own row in the PRD table (PERM-07)


@dataclass(frozen=True)
class PartyInput:
    party_name: str
    party_type: str
    roles: tuple[str, ...]
    phone: str = ""
    city: str = ""
    credit_limit: Decimal | str | int = Decimal(0)


def _validate(data: PartyInput) -> dict[str, Any]:
    name = data.party_name.strip()
    if not name:
        raise ValidationError("party_name", "required")
    if data.party_type not in PARTY_TYPES:
        raise ValidationError("party_type", f"must be one of {PARTY_TYPES}")
    unknown = set(data.roles) - set(PARTY_ROLES)
    if not data.roles or unknown:
        raise ValidationError("roles", f"choose at least one of {PARTY_ROLES}")
    limit = to_decimal(data.credit_limit, "credit_limit")
    if limit < 0:
        raise ValidationError("credit_limit", "cannot be negative (0 = no credit)")
    return {
        "party_name": name,
        "party_type": data.party_type,
        "roles": sorted(data.roles),
        "phone": data.phone.strip(),
        "city": data.city.strip(),
        "credit_limit": limit,
    }


class PartyService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session
        self.user_id = session.user_id

    def _require_credit_permission(self) -> None:
        self.session.permissions.require(CREDIT_PERM, "edit", "Your role cannot set credit limits")

    def create(self, data: PartyInput) -> str:
        self.session.permissions.require(PERM, "add", "Your role cannot add parties")
        if Decimal(data.credit_limit) != 0:
            self._require_credit_permission()
        row = _validate(data)
        party_id = str(uuid.uuid4())
        now = utc_now()
        with transaction(self.conn):
            self.conn.execute(
                "INSERT INTO party (id, party_name, party_type, roles, phone, city, credit_limit, created_at, "
                "updated_at) VALUES (?,?,?,?,?,?,?,?,?)",
                (
                    party_id,
                    row["party_name"],
                    row["party_type"],
                    json.dumps(row["roles"]),
                    row["phone"],
                    row["city"],
                    row["credit_limit"],
                    now,
                    now,
                ),
            )
            enqueue(
                self.conn,
                rpc="sf_upsert_party",
                entity="party",
                entity_id=party_id,
                payload={"id": party_id, "base_version": 0, **row},
                author_id=self.user_id,
            )
            audit(self.conn, user_id=self.user_id, action="create", entity="party", entity_id=party_id, detail=row)
        return party_id

    def update(self, party_id: str, data: PartyInput) -> None:
        self.session.permissions.require(PERM, "edit", "Your role cannot edit saved parties")
        row = _validate(data)
        with transaction(self.conn):
            current = self.conn.execute("SELECT version, credit_limit FROM party WHERE id=?", (party_id,)).fetchone()
            if current is None:
                raise ValidationError("id", "party not found")
            if row["credit_limit"] != current["credit_limit"]:
                self._require_credit_permission()
            self.conn.execute(
                "UPDATE party SET party_name=?, party_type=?, roles=?, phone=?, city=?, credit_limit=?, "
                "sync_state='pending', updated_at=? WHERE id=?",
                (
                    row["party_name"],
                    row["party_type"],
                    json.dumps(row["roles"]),
                    row["phone"],
                    row["city"],
                    row["credit_limit"],
                    utc_now(),
                    party_id,
                ),
            )
            # base_version = the server version this edit was made from (optimistic check, SYNC-10)
            enqueue(
                self.conn,
                rpc="sf_upsert_party",
                entity="party",
                entity_id=party_id,
                payload={"id": party_id, "base_version": current["version"], **row},
                author_id=self.user_id,
            )
            audit(self.conn, user_id=self.user_id, action="update", entity="party", entity_id=party_id, detail=row)

    def list_page(self, offset: int = 0, limit: int = 200, active_only: bool = True) -> list[sqlite3.Row]:
        where = "WHERE active = 1" if active_only else ""
        return self.conn.execute(
            f"SELECT id, party_code, party_name, party_type, city, credit_limit, sync_state FROM party {where} "  # noqa: S608
            "ORDER BY party_name, id LIMIT ? OFFSET ?",
            (limit, offset),
        ).fetchall()


def apply_server_result(conn: sqlite3.Connection, entity_id: str, outcome: str, result: dict[str, Any]) -> None:
    """Called by the sync engine inside its transaction after the server answered."""
    if outcome in ("applied", "duplicate"):
        version = int(result.get("version", 0))
        # later offline edits of the same party were made on top of this one: move their base version
        rebase_pending(conn, "party", entity_id, version)
        still_pending = conn.execute(
            "SELECT 1 FROM outbox WHERE entity='party' AND entity_id=? AND status NOT IN ('done', 'cancelled')",
            (entity_id,),
        ).fetchone()
        conn.execute(
            "UPDATE party SET version=?, party_code=COALESCE(?, party_code), sync_state=? WHERE id=?",
            (version, result.get("party_code"), "pending" if still_pending else "synced", entity_id),
        )
    else:
        conn.execute("UPDATE party SET sync_state=? WHERE id=?", (outcome, entity_id))


def on_resend(conn: sqlite3.Connection, entity_id: str) -> None:
    conn.execute("UPDATE party SET sync_state='pending' WHERE id=?", (entity_id,))


def on_cancel(conn: sqlite3.Connection, entity_id: str, never_created: bool, still_open: bool) -> None:
    """Undo a cancelled entry locally. Records are never deleted (BR-06)."""
    if never_created:  # the server has no such party: keep it, inactive
        conn.execute("UPDATE party SET active=0, sync_state='rejected' WHERE id=?", (entity_id,))
    elif still_open:
        conn.execute("UPDATE party SET sync_state='pending' WHERE id=?", (entity_id,))
    else:  # download the server's values again: the cursor may already be past this party
        conn.execute("UPDATE party SET sync_state='synced' WHERE id=?", (entity_id,))
        conn.execute("DELETE FROM sync_cursor WHERE stream=?", (STREAM.name,))


def apply_server_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    """Write one downloaded party. The pull engine calls this inside its transaction, never over an unsent edit."""
    conn.execute(
        "INSERT INTO party (id, party_code, party_name, party_type, roles, phone, city, credit_limit, active, "
        "version, sync_state, created_at, updated_at) VALUES (?,?,?,?,?,?,?,?,?,?,'synced',?,?) "
        "ON CONFLICT (id) DO UPDATE SET party_code=excluded.party_code, party_name=excluded.party_name, "
        "party_type=excluded.party_type, roles=excluded.roles, phone=excluded.phone, city=excluded.city, "
        "credit_limit=excluded.credit_limit, active=excluded.active, version=excluded.version, "
        "sync_state='synced', updated_at=excluded.updated_at",
        (
            row["id"],
            row["party_code"],
            row["party_name"],
            row["party_type"],
            json.dumps(row["roles"]),
            row["phone"],
            row["city"],
            to_decimal(row["credit_limit"], "credit_limit"),
            int(row["active"]),
            row["version"],
            row["created_at"],
            row["updated_at"],
        ),
    )


STREAM = Stream("parties", "sf_pull_parties", "party", apply_server_row)
