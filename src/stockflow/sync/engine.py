"""Push side of the sync loop. Pure Python (no Qt) so it can be tested directly.

Contract with the server RPC (see supabase/migrations):
  call_rpc(rpc, {"payload": {...}}) returns {"status": "applied" | "duplicate" | "conflict" | "rejected", ...}
  - applied: the server holds the document
  - duplicate: same client_doc_id seen before (SYNC-03); original_status says what happened the first time
  - conflict: stale version on a master (SYNC-10); rejected: business rule refused it (SYNC-07, SYNC-08)
  Network failures, timeouts, 5xx and 429 raise TransientError: retry with backoff, same key (SYNC-06/07).
"""

from __future__ import annotations

import json
import logging
import random
import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import UTC, datetime, timedelta
from typing import Any, Protocol

from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import utc_now

log = logging.getLogger(__name__)

BACKOFF_BASE_S = 5
BACKOFF_CAP_S = 600


class TransientError(Exception):
    """Network/timeout/5xx/429: the outcome is unknown, retry with the same client_doc_id."""


class ServerFault(TransientError):
    """The server broke while handling one entry. The entry is retried a few times, the queue goes on (SYNC-04)."""


SERVER_FAULT_TRIES = 5


class AuthRequired(Exception):
    """No valid session: stop pushing until the user signs in again (outbox is kept)."""


class PasswordChangeRequired(AuthRequired):
    """The signed-in user is on a temporary password: the server refuses them, so nothing is sent (SEC-01)."""


class OtherUser(Exception):
    """The signed-in person did not save this entry, so it must not go up in their name (SYNC-22)."""


class ReceiptUnavailable(Exception):
    """The server holds no such file, or this user may not read it."""

    def __init__(self) -> None:
        super().__init__("it is missing on the server or you may not view it")


class PullRefused(Exception):
    """The server refused a download or answered with something that is not a list of rows."""


class UploadRefused(Exception):
    """The server will not take this file; sending it again would not help."""


class Gateway(Protocol):
    def call_rpc(self, rpc: str, params: dict[str, Any], *, as_user: str | None = None) -> dict[str, Any]:
        """With `as_user`, send only if that person is signed in, else raise OtherUser."""
        ...

    def pull(self, rpc: str, params: dict[str, Any]) -> list[dict[str, Any]]: ...

    def upload(self, path: str, data: bytes, content_type: str, *, as_user: str) -> None: ...


# entity -> function(conn, entity_id, outcome, server_result) that updates local rows in the same transaction
Applier = Callable[[sqlite3.Connection, str, str, dict[str, Any]], None]


@dataclass
class SyncReport:
    sent: int = 0
    retry: int = 0
    rejected: int = 0
    conflict: int = 0
    skipped_blocked: int = 0
    waiting_author: int = 0  # saved by someone who is not signed in, or by nobody known
    stopped_reason: str | None = None
    errors: list[str] = field(default_factory=list)


def backoff_seconds(attempts: int, rng: random.Random | None = None) -> float:
    """Exponential backoff with jitter, 5 s doubling to a 10 min cap (SYNC-07)."""
    r = rng or random
    ceiling = min(BACKOFF_CAP_S, BACKOFF_BASE_S * 2 ** max(attempts - 1, 0))
    return ceiling / 2 + r.uniform(0, ceiling / 2)


class SyncEngine:
    def __init__(
        self, conn: sqlite3.Connection, gateway: Gateway, appliers: dict[str, Applier], rng: random.Random | None = None
    ) -> None:
        self.conn, self.gateway, self.appliers, self.rng = conn, gateway, appliers, rng

    def run_once(self, now: datetime | None = None, limit: int = 200) -> SyncReport:
        now = now or datetime.now(UTC)
        report = SyncReport()
        blocked: set[tuple[str, str]] = set()
        # no SQL LIMIT: entries waiting for someone else must not fill the batch and starve this person's
        rows = self.conn.execute(
            "SELECT * FROM outbox WHERE status NOT IN ('done', 'cancelled') ORDER BY seq"
        ).fetchall()
        tried = 0
        for row in rows:
            if tried >= limit:
                break
            key = (row["entity"], row["entity_id"])
            if key in blocked:
                report.skipped_blocked += 1
                continue
            if self._waits_for_another(row["seq"]):
                report.skipped_blocked += 1
                blocked.add(key)
                continue
            if row["status"] in ("rejected", "conflict"):
                blocked.add(key)  # later edits of this record wait for the user to resolve (SYNC-05/08)
                continue
            due = row["next_attempt_at"] is None or datetime.fromisoformat(row["next_attempt_at"]) <= now
            if not due:
                blocked.add(key)
                continue
            sender = row["approved_by"] or row["author_id"]
            if sender is None:  # never send an entry in a name we cannot prove
                report.waiting_author += 1
                blocked.add(key)
                continue
            # re-read: an earlier row of the same record may have rebased this payload (rebase_pending)
            payload = self.conn.execute("SELECT payload FROM outbox WHERE seq=?", (row["seq"],)).fetchone()[0]
            try:
                rpc, params = row["rpc"], {"payload": json.loads(payload)}
                if row["approved_by"]:  # the server runs the same function and records both names
                    params |= {"p_rpc": rpc, "p_author": row["author_id"], "p_reason": row["approval_reason"]}
                    rpc = "sf_approve_entry"
                result = self.gateway.call_rpc(rpc, params, as_user=sender)
            except OtherUser:
                report.waiting_author += 1
                blocked.add(key)
                continue
            except AuthRequired:
                report.stopped_reason = "auth"
                break
            except ServerFault as exc:
                if self._server_fault(row, str(exc), now):
                    report.rejected += 1
                else:
                    report.retry += 1
                tried += 1
                blocked.add(key)
                continue
            except TransientError as exc:
                self._schedule_retry(row, str(exc), now)
                report.retry += 1
                report.stopped_reason = "offline"
                break  # the network is down: do not hammer it with the rest of the queue
            tried += 1
            outcome = self._apply(row, result)
            if outcome in ("applied", "duplicate"):
                report.sent += 1
            elif outcome == "conflict":
                report.conflict += 1
                blocked.add(key)
            else:
                report.rejected += 1
                blocked.add(key)
        return report

    def _waits_for_another(self, seq: int) -> bool:
        """True while a document this one depends on is not on the server (SYNC-24).

        Asked at send time, so a dependency uploaded earlier in this same run already counts.
        """
        found = self.conn.execute(
            "SELECT 1 FROM outbox AS o, json_each(o.depends_on) AS needed "
            "JOIN outbox AS d ON d.client_doc_id = needed.value "
            "WHERE o.seq = ? AND d.status != 'done' LIMIT 1",
            (seq,),
        ).fetchone()
        return found is not None

    def _schedule_retry(self, row: sqlite3.Row, error: str, now: datetime) -> None:
        attempts = row["attempts"] + 1
        when = now + timedelta(seconds=backoff_seconds(attempts, self.rng))
        with transaction(self.conn):
            self.conn.execute(
                "UPDATE outbox SET status='retry', attempts=?, next_attempt_at=?, last_error=? WHERE seq=?",
                (attempts, when.isoformat(timespec="milliseconds"), error[:500], row["seq"]),
            )
        log.warning("sync retry #%s for %s %s in %s", attempts, row["rpc"], row["client_doc_id"], when)

    def _server_fault(self, row: sqlite3.Row, error: str, now: datetime) -> bool:
        """Schedule another try, or park the entry in Sync Conflicts. True when parked."""
        mark = "server fault "
        last = str(row["last_error"] or "")
        count = int(last[len(mark) :].split(":")[0]) + 1 if last.startswith(mark) else 1
        if count < SERVER_FAULT_TRIES:
            self._schedule_retry(row, f"{mark}{count}: {error}", now)
            return False
        self._apply(row, {"status": "rejected", "reason": f"the server failed {count} times: {error}"[:500]})
        return True

    def _apply(self, row: sqlite3.Row, result: dict[str, Any]) -> str:
        """Record the server answer locally and return the outcome that was acted on."""
        outcome = result.get("status")
        if outcome == "duplicate" and result.get("original_status") != "applied":
            # a resend after a lost reply: a refused document must not be marked as saved (SYNC-08)
            outcome = result.get("original_status")
        if outcome not in ("applied", "duplicate", "conflict", "rejected"):
            outcome = "rejected"
            result = {"status": "rejected", "reason": f"unexpected server answer: {result!r}"[:500]}
        status = "done" if outcome in ("applied", "duplicate") else outcome
        with transaction(self.conn):  # outbox mark + local update in one transaction
            self.conn.execute(
                "UPDATE outbox SET status=?, server_result=?, attempts=attempts+1, last_error=?, done_at=? WHERE seq=?",
                (status, json.dumps(result), result.get("reason"), utc_now() if status == "done" else None, row["seq"]),
            )
            applier = self.appliers.get(row["entity"])
            if applier:
                applier(self.conn, row["entity_id"], outcome, result)
        return outcome
