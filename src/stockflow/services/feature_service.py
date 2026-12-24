"""Feature Control data (PRD Part 4 §4.3, Part 14 §10.4; ADR-0004). Code asks `is_on(conn, key)`.

Only the Owner changes a switch (PERM-16); the server checks this again in sf_set_feature_switch and applies the
same parent/child rules. One change is one document, also when it moves a parent or children with it.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.features import ALSO_NEEDS, DOC_SWITCHES, MENU_SWITCHES, SWITCHES
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import audit, enqueue, rebase_pending, utc_now
from stockflow.sync.pull import Stream

ENTITY = "feature_switch"
SEEDED_VERSION = 1  # every switch exists on the server at this version until somebody changes it


def _stored(conn: sqlite3.Connection, key: str) -> tuple[bool, int]:
    row = conn.execute("SELECT enabled, version FROM feature_switch WHERE key=?", (key,)).fetchone()
    return (bool(row["enabled"]), row["version"]) if row else (SWITCHES[key].default, SEEDED_VERSION)


def is_on(conn: sqlite3.Connection, key: str) -> bool:
    """True when the switch and every parent of it are on."""
    if key not in SWITCHES:
        raise ValueError(f"unknown feature switch {key}")
    parent = SWITCHES[key].parent
    return _stored(conn, key)[0] and (parent is None or is_on(conn, parent))


# -- the guard (PF-02) -----------------------------------------------------
def require_document(conn: sqlite3.Connection, doc_type: str) -> None:
    """Refuse a new or edited entry of a switched-off feature. The server repeats this (PERM-02)."""
    for key in (DOC_SWITCHES.get(doc_type), ALSO_NEEDS.get(doc_type)):
        if key and not is_on(conn, key):
            raise ValidationError("entry", f"{SWITCHES[key].name} is switched off in Feature Control")


def require_client_stock(conn: sqlite3.Connection, doc_id: str, version: int) -> None:
    """With Job work off the Owner of stock is always Own (BR-05): no entry may post client stock."""
    if is_on(conn, "job_work"):
        return
    if conn.execute(
        "SELECT 1 FROM stock_movement WHERE source_id=? AND source_version=? "
        "AND owner='client' AND reverses_id IS NULL",
        (doc_id, version),
    ).fetchone():
        raise ValidationError("entry", f"{SWITCHES['job_work'].name} is switched off in Feature Control")


def menu_on(conn: sqlite3.Connection, menu_key: str) -> bool:
    key = MENU_SWITCHES.get(menu_key)
    return key is None or is_on(conn, key)


# -- the off-check (PRD Part 4 §4.3, CC-67) ----------------------------------
@dataclass(frozen=True)
class Blocker:
    """An open record that stops a switch-off; `record_id` lets the screen open it."""

    kind: str  # "entry" (a document) or "worker"
    record_id: str
    label: str


class SwitchOffBlocked(ValidationError):
    def __init__(self, key: str, found: list[Blocker]) -> None:
        labels = ", ".join(b.label for b in found[:10])
        more = f" and {len(found) - 10} more" if len(found) > 10 else ""
        super().__init__(key, f"cannot switch off while records are open: {labels}{more}")
        self.blockers = found


_STOCK_KEYS = ("place", "lot_id", "beam_id", "than_id", "printed_lot_id", "packed_lot_id", "fent_lot_id",
               "waste_source", "issue_id", "sale_id", "owner", "owner_party_id", "unit")  # fmt: skip


def _open_stock(conn: sqlite3.Connection, where: str) -> list[Blocker]:
    """One blocker for each entry that brought in stock which is still there."""
    totals: dict[tuple[Any, ...], Decimal] = {}
    first: dict[tuple[Any, ...], tuple[str, str]] = {}
    sql = f"SELECT * FROM stock_movement_live WHERE {where} ORDER BY move_date, created_at, source_no"  # noqa: S608
    for row in conn.execute(sql):
        group = tuple(row[k] for k in _STOCK_KEYS)
        quantity = Decimal(row["quantity"])
        totals[group] = totals.get(group, Decimal(0)) + quantity
        if quantity > 0:
            first.setdefault(group, (row["source_id"], f"{row['source_no']} ({row['place'].replace('_', ' ')})"))
    found = {first[g][0]: first[g][1] for g, total in totals.items() if total > 0}
    return [Blocker("entry", record_id, label) for record_id, label in found.items()]


def _open_pay(conn: sqlite3.Connection) -> list[Blocker]:
    rows = conn.execute(
        "SELECT e.id, e.employee_code, e.name, dsum(w.amount) AS balance FROM employee AS e "
        "JOIN worker_line_live AS w ON w.employee_id = e.id WHERE e.pay_type NOT IN ('Salary', 'Monthly salary') "
        "GROUP BY e.id ORDER BY e.name"
    )
    return [
        Blocker("worker", r["id"], f"{r['name']} {r['employee_code'] or ''}".strip())
        for r in rows
        if Decimal(r["balance"])
    ]


def _pending_cheques(conn: sqlite3.Connection) -> list[Blocker]:
    rows = conn.execute(
        "SELECT d.id, d.doc_no, d.data ->> 'cheque_no' AS cheque_no FROM document_live AS d "
        "WHERE d.doc_type IN ('payment', 'receipt') AND d.data ->> 'mode'='Cheque' AND coalesce((SELECT "
        "c.data ->> 'status' FROM document_live AS c WHERE c.doc_type='cheque_status' AND c.data ->> 'cheque_id'=d.id "
        "ORDER BY c.doc_date DESC, c.created_at DESC LIMIT 1), 'Pending') IN ('Pending', 'Deposited') ORDER BY d.doc_no"
    )
    return [Blocker("document", r["id"], f"{r['doc_no']} cheque {r['cheque_no']}") for r in rows]


# A feature with no entry here can always be switched off. Register a new check with one line; the server has the
# same list in private.off_blockers.
OFF_CHECKS: dict[str, Callable[[sqlite3.Connection], list[Blocker]]] = {
    "processing": lambda c: _open_stock(c, "place IN ('at_processor', 'printed', 'packed')"),
    "job_work": lambda c: _open_stock(c, "owner = 'client'"),
    "multi_unit_packed": lambda c: _open_stock(c, "place = 'packed'"),
    "contract_pay": _open_pay,
    "cheques": _pending_cheques,
    "dispatch_gatepass": lambda c: _open_stock(c, "place = 'sold_awaiting_dispatch'"),
}


def blockers(conn: sqlite3.Connection, key: str) -> list[Blocker]:
    """What stops switching `key` off now, including the children that would go off with it."""
    keys = [key] + [k for k, s in SWITCHES.items() if s.parent == key and is_on(conn, k)]
    found = [b for k in keys if k in OFF_CHECKS for b in OFF_CHECKS[k](conn)]
    return list(dict.fromkeys(found))


def _write(conn: sqlite3.Connection, key: str, enabled: bool, version: int, sync_state: str, updated_at: str) -> None:
    conn.execute(
        "INSERT INTO feature_switch (key, enabled, version, sync_state, updated_at) VALUES (?,?,?,?,?) "
        "ON CONFLICT (key) DO UPDATE SET enabled=excluded.enabled, version=excluded.version, "
        "sync_state=excluded.sync_state, updated_at=excluded.updated_at",
        (key, enabled, version, sync_state, updated_at),
    )


def _unsent_of_family(conn: sqlite3.Connection, key: str) -> list[str]:
    """Unsent changes of this switch's parent or children: they must reach the server first (SYNC-24)."""
    family = [k for k, s in SWITCHES.items() if s.parent == key or SWITCHES[key].parent == k]
    rows = conn.execute(
        "SELECT client_doc_id, entity_id FROM outbox WHERE entity=? AND status NOT IN ('done', 'cancelled') "
        "ORDER BY seq",
        (ENTITY,),
    )
    return [r["client_doc_id"] for r in rows if r["entity_id"] in family]


class FeatureService:
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.conn, self.session = conn, session

    def set(self, key: str, enabled: bool, *, with_parent: bool = False) -> None:
        """Switch a feature. A parent going off takes its children with it. A child can come on under an off
        parent only `with_parent`, which the caller passes after asking the user (§10.4)."""
        if self.session.role != "owner" or not self.session.permissions.has_flag("manage_features"):
            raise PermissionDenied("Only the Owner changes Feature Control")
        if key not in SWITCHES:
            raise ValidationError("key", "no such feature switch")
        if type(enabled) is not bool:
            raise ValidationError(key, "must be on or off")
        parent = SWITCHES[key].parent
        if not enabled and self.session.offline:  # the server runs the open-records check (SYNC-28)
            raise ValidationError(key, "switching a feature off needs a connection")
        with transaction(self.conn):
            old, version = _stored(self.conn, key)
            changes = {key: enabled} if old != enabled else {}
            if enabled and parent and not is_on(self.conn, parent):
                if not with_parent:
                    raise ValidationError(key, f"switch on {SWITCHES[parent].name} first")
                changes[parent] = True
            if not enabled:
                changes |= {k: False for k, s in SWITCHES.items() if s.parent == key and _stored(self.conn, k)[0]}
            if not changes:
                return
            if not enabled and (found := blockers(self.conn, key)):
                raise SwitchOffBlocked(key, found)
            needs = _unsent_of_family(self.conn, key)
            for changed, value in changes.items():
                before, at = _stored(self.conn, changed)
                _write(self.conn, changed, value, at, "pending", utc_now())  # the server issues the new version
                audit(
                    self.conn,
                    user_id=self.session.user_id,
                    action="Feature switch",
                    entity=ENTITY,
                    entity_id=changed,
                    detail={"old": before, "new": value},
                )
            enqueue(
                self.conn,
                rpc="sf_set_feature_switch",
                entity=ENTITY,
                entity_id=key,
                payload={
                    "id": key,
                    "key": key,
                    "enabled": enabled,
                    "with_parent": with_parent,
                    "base_version": version,
                },
                author_id=self.session.user_id,
                depends_on=needs,
            )


def apply_server_result(conn: sqlite3.Connection, key: str, outcome: str, result: dict[str, Any]) -> None:
    """Called by the sync engine inside its transaction after the server answered."""
    if outcome not in ("applied", "duplicate"):
        conn.execute("UPDATE feature_switch SET sync_state=? WHERE key=?", (outcome, key))
        return
    for changed, version in result.get("versions", {}).items():  # the parent or children moved with it
        rebase_pending(conn, ENTITY, changed, version)
        still_pending = conn.execute(
            "SELECT 1 FROM outbox WHERE entity=? AND entity_id=? AND status NOT IN ('done', 'cancelled')",
            (ENTITY, changed),
        ).fetchone()
        conn.execute(
            "UPDATE feature_switch SET version=?, sync_state=? WHERE key=?",
            (version, "pending" if still_pending else "synced", changed),
        )


def on_resend(conn: sqlite3.Connection, key: str) -> None:
    conn.execute("UPDATE feature_switch SET sync_state='pending' WHERE key=?", (key,))


def on_cancel(conn: sqlite3.Connection, key: str, never_created: bool, still_open: bool) -> None:
    """Every switch exists on the server, so a cancelled change (and whatever moved with it) is downloaded again."""
    conn.execute("UPDATE feature_switch SET sync_state=? WHERE key=?", ("pending" if still_open else "synced", key))
    if not still_open:
        conn.execute("DELETE FROM sync_cursor WHERE stream=?", (STREAM.name,))


def apply_server_row(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    _write(conn, row["key"], row["enabled"], row["version"], "synced", row.get("updated_at") or utc_now())


STREAM = Stream("features", "sf_pull_feature_switches", ENTITY, apply_server_row)
