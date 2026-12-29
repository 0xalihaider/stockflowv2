"""Sign-in and sign-out (PRD Part 12 §9.1). Network calls: run these in a background task, never on the UI thread."""

from __future__ import annotations

import logging
import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager, suppress
from dataclasses import replace
from pathlib import Path
from typing import Any, Protocol

from stockflow.domain.errors import SignInError, WrongPassword
from stockflow.domain.permissions import ACTIONS, Permissions
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.services import permission_service, settings_service
from stockflow.services.offline_login import NEVER_HERE, OfflineLogin
from stockflow.services.user_admin_service import AdminGateway
from stockflow.sync.engine import PasswordChangeRequired, TransientError

log = logging.getLogger(__name__)


class AuthGateway(AdminGateway, Protocol):  # one gateway serves sign-in and the admin screens
    def sign_in(self, identifier: str, password: str) -> str: ...
    def sign_out(self) -> None: ...
    def record_failed_login(self, identifier: str) -> None: ...
    def use_user(self, user_id: str) -> None: ...
    def forget_user(self, user_id: str) -> None: ...
    def update_password(self, password: str) -> None: ...


def session_from_profile(profile: dict[str, Any]) -> Session:
    grants = [(row["sub_menu"], a) for row in profile["permissions"] for a in ACTIONS if row[f"can_{a}"]]
    return Session(
        user_id=str(profile["user_id"]),
        full_name=str(profile["full_name"]),
        role=str(profile["role"]),
        permissions=Permissions.of(grants, profile["flags"]),
        must_change_password=bool(profile["must_change_password"]),
        label_language=str(profile.get("label_language") or "en"),  # absent from an older server
        help_order=str(profile.get("help_order") or "en_first"),
    )


class AuthService:
    def __init__(self, db_path: Path, gateway: AuthGateway | None, offline: OfflineLogin | None = None) -> None:
        self.db_path, self.gateway = db_path, gateway
        self.offline = offline or OfflineLogin()
        self.current_user: str | None = None
        self._identifier = ""

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        conn = connect(self.db_path)  # these methods run off the UI thread: never share its connection
        try:
            yield conn
        finally:
            conn.close()

    def sign_in(self, identifier: str, password: str) -> Session:
        """Online when the server answers; otherwise against this PC's verifier (SYNC-20)."""
        identifier = identifier.strip()
        if not identifier or not password:
            raise SignInError("Enter your user name and password")
        if self.gateway is None:
            raise SignInError("No server is configured on this PC, so it cannot sign you in")
        try:
            return self._sign_in_online(identifier, password)
        except TransientError:
            return self._sign_in_offline(identifier, password)

    def _sign_in_online(self, identifier: str, password: str) -> Session:
        assert self.gateway is not None
        try:
            user_id = self.gateway.sign_in(identifier, password)
        except WrongPassword:
            if "@" in identifier:  # failures by user name are recorded by the server function
                with suppress(Exception):
                    self.gateway.record_failed_login(identifier)
            raise
        profile = self.gateway.call_rpc("sf_my_profile", {})
        if profile.get("status") != "ok":
            if profile.get("status") in ("inactive", "unknown"):
                self.offline.forget(user_id)
            self.gateway.sign_out()
            raise SignInError(
                {
                    "inactive": "This user is inactive. Ask the Owner.",
                    "unknown": "This sign-in has no StockFlow user. Ask the Owner to add you.",
                }.get(str(profile.get("status")), f"Could not load your permissions: {profile.get('reason')}")
            )
        session = session_from_profile(profile)
        try:  # the audit entry is best effort: a sign-in that worked must not fail because of it
            self.gateway.call_rpc("sf_record_login", {})
        except Exception:
            log.warning("login was not recorded in the audit log", exc_info=True)
        self._keep(session)
        self.current_user, self._identifier = session.user_id, identifier
        if session.must_change_password:  # the Owner's password must not become an offline login
            self.offline.forget(user_id)
        else:
            self.offline.remember(identifier, password, user_id)
        return session

    def _sign_in_offline(self, identifier: str, password: str) -> Session:
        assert self.gateway is not None
        with self._db() as conn:
            days = settings_service.read(conn, "offline_login_days")
            user_id = self.offline.verify(identifier, password, days)
            session = permission_service.load_session(conn, user_id, offline=True)
        if session is None:
            raise SignInError(NEVER_HERE)
        self.gateway.use_user(user_id)
        self.current_user, self._identifier = user_id, identifier
        return session

    def _keep(self, session: Session) -> None:
        with self._db() as conn:
            permission_service.save_session(conn, session)

    def check_current_user(self) -> bool:
        """At each sync: apply a deactivation or changed permissions. False = this user may no longer work here."""
        user_id = self.current_user
        if self.gateway is None or user_id is None:
            return True
        profile = self.gateway.call_rpc("sf_my_profile", {})
        if profile.get("status") in ("inactive", "unknown"):
            self.offline.forget(user_id)
            return False
        if profile.get("status") == "ok" and str(profile.get("user_id")) == user_id:
            session = session_from_profile(profile)
            self._keep(session)
            if session.must_change_password:
                self.offline.forget(user_id)
                raise PasswordChangeRequired
            self._drop_deactivated(user_id)
        return True

    def _drop_deactivated(self, current: str) -> None:
        """Others who signed in on this PC and have since been deactivated lose their sign-in here (SYNC-20)."""
        assert self.gateway is not None
        with self._db() as conn:
            others = [r[0] for r in conn.execute("SELECT user_id FROM session_profile WHERE user_id != ?", (current,))]
        if not others:
            return
        answer = self.gateway.call_rpc("sf_inactive_users", {"p_ids": others})
        if answer.get("status") != "ok":
            return
        gone = set(answer.get("inactive", ()))
        for user_id in gone:
            self.offline.forget(user_id)
            self.gateway.forget_user(user_id)
        with self._db() as conn, transaction(conn):
            conn.executemany(
                "UPDATE session_profile SET inactive=? WHERE user_id=?", [(int(u in gone), u) for u in others]
            )

    def change_password(self, session: Session, new: str, again: str) -> Session:
        if self.gateway is None:
            raise SignInError("No server is configured on this PC")
        if not new or new != again:
            raise SignInError("Type the same new password twice")
        self.gateway.update_password(new)
        result = self.gateway.call_rpc("sf_password_changed", {})
        if result.get("status") != "ok":
            raise SignInError(f"Password changed, but the server did not confirm: {result.get('reason')}")
        session = replace(session, must_change_password=False)
        self._keep(session)
        if session.user_id:
            self.offline.remember(self._identifier, new, session.user_id)
        return session

    def sign_out(self) -> None:
        self.current_user = None
        if self.gateway is not None:
            self.gateway.sign_out()
