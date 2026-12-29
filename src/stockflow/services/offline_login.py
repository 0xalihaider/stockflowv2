"""Offline sign-in (SYNC-20, EQ-06, ADR-0002).

After an online sign-in, a salted scrypt verifier of the password is kept in the OS keyring. Without internet the
same person can sign in on the same PC for a limited number of days. The password itself is never stored.
"""

from __future__ import annotations

import hashlib
import hmac
import json
import logging
import secrets
from collections.abc import Callable
from datetime import UTC, datetime, timedelta

import keyring
from keyring.errors import KeyringError

from stockflow.domain.errors import SignInError, WrongPassword
from stockflow.domain.settings import DEFAULTS

log = logging.getLogger(__name__)
SERVICE = "StockFlow"
DEFAULT_DAYS: int = DEFAULTS["offline_login_days"]  # the Owner can change it in Settings
TRIES, LOCKED_FOR = 5, timedelta(minutes=15)  # SEC-05: the server's limit, applied on the PC too
NEVER_HERE = "No internet. The first sign-in on this PC needs internet."


def _hash(password: str, salt: bytes) -> str:
    return hashlib.scrypt(password.encode(), salt=salt, n=2**14, r=8, p=1).hex()


class OfflineLogin:
    def __init__(self, scope: str = "", now: Callable[[], datetime] = lambda: datetime.now(UTC)) -> None:
        self.scope, self._now = scope, now  # scope: the server, so test and live projects never mix

    def _user_key(self, user_id: str) -> str:
        return f"{self.scope}:offline:{user_id}"

    def _name_key(self, identifier: str) -> str:
        return f"{self.scope}:offline_name:{identifier.strip().lower()}"

    def remember(self, identifier: str, password: str, user_id: str) -> None:
        """Call only after the server accepted this password."""
        salt = secrets.token_bytes(16)
        record = {"salt": salt.hex(), "hash": _hash(password, salt), "at": self._now().isoformat()}
        try:
            keyring.set_password(SERVICE, self._user_key(user_id), json.dumps(record))
            keyring.set_password(SERVICE, self._name_key(identifier), user_id)
        except KeyringError as exc:
            log.warning("keyring unavailable, offline sign-in will not work: %s", type(exc).__name__)

    def _store(self, user_id: str, record: dict[str, object]) -> None:
        try:
            keyring.set_password(SERVICE, self._user_key(user_id), json.dumps(record))
        except KeyringError as exc:
            log.warning("keyring unavailable, the attempt was not counted: %s", type(exc).__name__)

    def forget(self, user_id: str) -> None:
        try:
            keyring.delete_password(SERVICE, self._user_key(user_id))
        except KeyringError as exc:  # includes "there was nothing to delete"
            log.info("no offline login removed: %s", type(exc).__name__)

    def verify(self, identifier: str, password: str, days: int = DEFAULT_DAYS) -> str:
        """The user id, or SignInError saying why this PC cannot sign the person in."""
        try:
            user_id = keyring.get_password(SERVICE, self._name_key(identifier))
            stored = keyring.get_password(SERVICE, self._user_key(user_id)) if user_id else None
        except KeyringError as exc:
            raise SignInError(f"No internet, and the OS keyring cannot be read ({type(exc).__name__}).") from exc
        if not user_id or not stored:
            raise SignInError(NEVER_HERE)
        record = json.loads(stored)
        until = record.get("locked_until")
        if until and self._now() < datetime.fromisoformat(until):
            raise SignInError("Too many attempts. Wait a few minutes and try again.")
        if not hmac.compare_digest(_hash(password, bytes.fromhex(record["salt"])), record["hash"]):
            fails = record.get("fails", 0) + 1
            locked = (self._now() + LOCKED_FOR).isoformat() if fails >= TRIES else None
            self._store(user_id, record | {"fails": 0 if locked else fails, "locked_until": locked})
            raise WrongPassword
        if record.get("fails") or until:
            self._store(user_id, record | {"fails": 0, "locked_until": None})
        age = self._now() - datetime.fromisoformat(record["at"])
        if age < timedelta(0):
            raise SignInError("No internet, and this PC's date is earlier than the last sign-in. Correct the date.")
        if age > timedelta(days=days):
            raise SignInError(f"Offline sign-in ran out after {days} days. Connect to the internet to sign in.")
        return user_id
