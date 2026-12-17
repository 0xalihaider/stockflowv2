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
from stockflow.infrastructure.db.connection import connect
from stockflow.services import permission_service

log = logging.getLogger(__name__)


class AuthGateway(Protocol):
    def sign_in(self, identifier: str, password: str) -> str: ...
    def sign_out(self) -> None: ...
    def record_failed_login(self, identifier: str) -> None: ...
    def update_password(self, password: str) -> None: ...
    def call_rpc(self, rpc: str, params: dict[str, Any]) -> dict[str, Any]: ...


def session_from_profile(profile: dict[str, Any]) -> Session:
    grants = [(row["sub_menu"], a) for row in profile["permissions"] for a in ACTIONS if row[f"can_{a}"]]
    return Session(
        user_id=str(profile["user_id"]),
        full_name=str(profile["full_name"]),
        role=str(profile["role"]),
        permissions=Permissions.of(grants, profile["flags"]),
        must_change_password=bool(profile["must_change_password"]),
    )


class AuthService:
    def __init__(self, db_path: Path, gateway: AuthGateway | None) -> None:
        self.db_path, self.gateway = db_path, gateway

    @contextmanager
    def _db(self) -> Iterator[sqlite3.Connection]:
        conn = connect(self.db_path)  # these methods run off the UI thread: never share its connection
        try:
            yield conn
        finally:
            conn.close()

    def sign_in(self, identifier: str, password: str) -> Session:
        identifier = identifier.strip()
        if not identifier or not password:
            raise SignInError("Enter your user name and password")
        if self.gateway is None:
            raise SignInError("No server is configured on this PC, so it cannot sign you in")
        try:
            self.gateway.sign_in(identifier, password)
        except WrongPassword:
            if "@" in identifier:  # failures by user name are recorded by the server function
                with suppress(Exception):
                    self.gateway.record_failed_login(identifier)
            raise
        profile = self.gateway.call_rpc("sf_my_profile", {})
        if profile.get("status") != "ok":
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
        with self._db() as conn:
            permission_service.save_session(conn, session)
        return session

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
        with self._db() as conn:
            permission_service.save_session(conn, session)
        return session

    def sign_out(self) -> None:
        if self.gateway is not None:
            self.gateway.sign_out()
