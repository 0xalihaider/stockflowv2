"""Save and load the signed-in user's permission set in the local database (PERM-E5)."""

from __future__ import annotations

import sqlite3

from stockflow.domain.permissions import ACTIONS, Permissions
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.outbox import utc_now


def save_session(conn: sqlite3.Connection, session: Session) -> None:
    """Replace everything cached for this user in one transaction."""
    if session.user_id is None:
        raise ValueError("only a signed-in user can be cached")
    keys = sorted({key for key, _ in session.permissions.grants})
    with transaction(conn):
        conn.execute("DELETE FROM session_profile WHERE user_id=?", (session.user_id,))  # cascades
        conn.execute(
            "INSERT INTO session_profile (user_id, full_name, role, must_change_password, synced_at, "
            "label_language, help_order) VALUES (?,?,?,?,?,?,?)",
            (
                session.user_id,
                session.full_name,
                session.role,
                int(session.must_change_password),
                utc_now(),
                session.label_language,
                session.help_order,
            ),
        )
        conn.executemany(
            "INSERT INTO perm_cache (user_id, sub_menu, can_view, can_add, can_edit, can_cancel) VALUES (?,?,?,?,?,?)",
            [(session.user_id, key, *(int((key, a) in session.permissions.grants) for a in ACTIONS)) for key in keys],
        )
        conn.executemany(
            "INSERT INTO flag_cache (user_id, flag) VALUES (?,?)",
            [(session.user_id, flag) for flag in sorted(session.permissions.flags)],
        )


def load_session(conn: sqlite3.Connection, user_id: str, *, offline: bool = False) -> Session | None:
    profile = conn.execute("SELECT * FROM session_profile WHERE user_id=?", (user_id,)).fetchone()
    if profile is None:
        return None
    grants = [
        (row["sub_menu"], action)
        for row in conn.execute("SELECT * FROM perm_cache WHERE user_id=?", (user_id,))
        for action in ACTIONS
        if row[f"can_{action}"]
    ]
    flags = [r["flag"] for r in conn.execute("SELECT flag FROM flag_cache WHERE user_id=?", (user_id,))]
    return Session(
        user_id=user_id,
        full_name=profile["full_name"],
        role=profile["role"],
        permissions=Permissions.of(grants, flags),
        must_change_password=bool(profile["must_change_password"]),
        offline=offline,
        label_language=profile["label_language"],
        help_order=profile["help_order"],
    )
