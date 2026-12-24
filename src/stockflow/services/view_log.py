""" "Viewed by" on the sensitive screens (PRD Part 4 §4.1, Part 14 §10.6; PERM-11, PERM-18).

Only the server writes the audit log, so a viewing is queued here (it works offline) and sent with the next sync.
The server has the same screen list (sf_record_view).
"""

from __future__ import annotations

import sqlite3
import uuid

from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.services.settings_service import read
from stockflow.sync.outbox import enqueue, utc_now

# salary sheets and the cost sheet; a page that is not a Detail View calls log_view itself
SENSITIVE = frozenset({"salary_sheet", "contract_sheet", "cost_sheet"})


def log_view(conn: sqlite3.Connection, session: Session, screen: str, record_id: str) -> None:
    """Call once per viewing of a record. Does nothing for other screens or when the setting is off."""
    if screen not in SENSITIVE or not read(conn, "log_sensitive_views"):
        return
    with transaction(conn):
        enqueue(
            conn,
            rpc="sf_record_view",
            entity="view",
            entity_id=str(uuid.uuid4()),  # its own record: no viewing waits for another
            payload={"screen": screen, "record_id": record_id, "viewed_at": utc_now()},
            author_id=session.user_id,
        )
