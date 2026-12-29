"""Thin Supabase adapter: sign-in, session in the OS keyring, RPC calls with error mapping.

- Publishable key only (config.assert_client_safe_key). All writes go through RPC functions that
  re-check permissions and business rules on the server (PERM-02, SYNC-04, SYNC-12).
- Refresh tokens are single use: the newest one is saved after every refresh.
- Retries happen in one layer only (the sync engine), so the client's own retry is turned off.
NOTE: written against supabase-py 2.34 signatures; test against a staging project before release.
"""

from __future__ import annotations

import logging
import threading
from collections.abc import Callable
from typing import Any

import httpx
import keyring
from keyring.errors import KeyringError

from stockflow.config import AppConfig, assert_client_safe_key
from stockflow.domain.errors import SignInError, WrongPassword
from stockflow.sync.engine import (
    AuthRequired,
    OtherUser,
    PullRefused,
    ReceiptUnavailable,
    ServerFault,
    TransientError,
    UploadRefused,
)

log = logging.getLogger(__name__)
KEYRING_SERVICE = "StockFlow"
_TRANSIENT_PG_CODES = {"57014", "40001", "40P01", "53300", "57P01", "08006", "08001"}
# PostgREST could not reach the database (HTTP 503 and 504) or the server lacks the function (a migration not yet
# applied): the entry was never looked at, so it is kept and sent again
_TRANSIENT_PG_CODES |= {"PGRST000", "PGRST001", "PGRST002", "PGRST003", "PGRST202"}

# two PCs numbered entries while offline (EQ-02)
_NUMBER_USED = "another PC already used this entry number. Give each PC its own PC code in Settings."


def _status_of(answer: Any) -> str:
    try:
        return str(answer.json().get("status"))
    except ValueError, AttributeError:
        return ""


class SupabaseGateway:
    def __init__(self, config: AppConfig) -> None:
        if not config.online_configured:
            raise ValueError("Supabase URL / publishable key not configured: running offline only")
        assert_client_safe_key(config.supabase_publishable_key)
        self.config = config
        self._client: Any = None
        # one client is shared by the sync thread and the UI's background tasks
        self._lock = threading.RLock()
        self.user_id: str | None = None
        self._live = False  # True while the client holds a session

    # -- client ---------------------------------------------------------------
    def _get_client(self) -> Any:
        if self._client is None:
            from supabase import ClientOptions, create_client  # imported lazily: keeps start-up fast

            options = ClientOptions(
                auto_refresh_token=False,
                persist_session=False,
                postgrest_client_timeout=15,
                postgrest_client_retry=False,
            )
            self._client = create_client(self.config.supabase_url, self.config.supabase_publishable_key, options)
        return self._client

    # -- session --------------------------------------------------------------
    # one saved session per user, so one person's entries are never sent with another's (SYNC-22)
    def _token_key(self, user_id: str) -> str:
        return f"{self.config.supabase_url}:refresh_token:{user_id}"

    def _last_user_key(self) -> str:
        return f"{self.config.supabase_url}:last_user"

    def _read(self, key: str) -> str | None:
        try:
            return keyring.get_password(KEYRING_SERVICE, key)
        except KeyringError as exc:
            log.warning("keyring unavailable: %s", type(exc).__name__)
            return None

    def _write(self, key: str, value: str | None) -> None:
        try:
            if value:
                keyring.set_password(KEYRING_SERVICE, key, value)
            else:
                keyring.delete_password(KEYRING_SERVICE, key)
        except KeyringError as exc:
            log.warning("keyring unavailable: %s", type(exc).__name__)

    def sign_in(self, identifier: str, password: str) -> str:
        """By email, or by User Name (PD-21). Returns the user id. The password is never stored (SYNC-20)."""
        with self._lock:
            res = self._password_sign_in(identifier, password) if "@" in identifier else None
            if res is None:
                res = self._name_sign_in(identifier, password)
            self.user_id, self._live = str(res.user.id), res.session is not None
            self._write(self._token_key(self.user_id), res.session.refresh_token if res.session else None)
            self._write(self._last_user_key(), self.user_id)
            return self.user_id

    def _password_sign_in(self, email: str, password: str) -> Any:
        from supabase_auth.errors import AuthApiError, AuthRetryableError

        try:
            return self._get_client().auth.sign_in_with_password({"email": email, "password": password})
        except (httpx.TransportError, AuthRetryableError) as exc:
            raise TransientError("cannot reach server") from exc
        except AuthApiError as exc:
            if exc.status >= 500:
                raise TransientError("server error") from exc
            if exc.status == 429:
                raise SignInError("Too many attempts. Wait a few minutes and try again.") from exc
            raise WrongPassword from exc

    def _name_sign_in(self, user_name: str, password: str) -> Any:
        """The name-sign-in Edge Function knows the email behind a name; this PC never learns it."""
        try:
            answer = httpx.post(
                f"{self.config.supabase_url}/functions/v1/name-sign-in",
                json={"user_name": user_name, "password": password},
                headers={"apikey": self.config.supabase_publishable_key},
                timeout=15,
            )
        except httpx.TransportError as exc:
            raise TransientError("cannot reach server") from exc
        if answer.status_code >= 500:
            raise TransientError("server error")
        if answer.status_code == 401:
            # The function says "rejected" for a wrong password. Any other 401 comes from the gateway in front of
            # it (deployed without --no-verify-jwt, or a wrong key): calling that a wrong password misleads.
            if _status_of(answer) == "rejected":
                raise WrongPassword
            raise SignInError("User name sign-in is not set up on the server. Sign in with your email.")
        if answer.status_code == 429:
            raise SignInError("Too many attempts. Wait a few minutes and try again.")
        if answer.status_code != 200:
            raise SignInError("User name sign-in is not set up on the server. Sign in with your email.")
        tokens = answer.json()
        return self._get_client().auth.set_session(tokens["access_token"], tokens["refresh_token"])

    def download(self, path: str, *, as_user: str | None = None) -> bytes:
        """One file of the private bucket; the storage policy decides who may read it."""
        with self._lock:
            self._require_user(as_user)
            return self._refreshing(lambda: self._read_file(path))

    def attachment_paths(self, record_id: str, *, as_user: str) -> list[str]:
        """The files of one record that the server's row policy lets this user see."""
        with self._lock:
            self._require_user(as_user)
            return self._refreshing(lambda: self._read_paths(record_id))

    def _require_user(self, as_user: str | None) -> None:
        """Signed in, and as the person at the screen: never with another user's saved token."""
        if as_user is not None and self.user_id is not None and as_user != self.user_id:
            raise OtherUser
        self._require_session()
        if as_user is not None and as_user != self.user_id:
            raise OtherUser

    def _read_file(self, path: str) -> bytes:
        from storage3.exceptions import StorageApiError

        try:
            return bytes(self._get_client().storage.from_("attachments").download(path))
        except httpx.TransportError as exc:
            raise TransientError("cannot reach server") from exc
        except StorageApiError as exc:
            status = str(exc.status)
            if status == "401" or "jwt" in str(exc.message).lower():
                raise AuthRequired(status) from exc
            if status == "429" or status.startswith("5"):
                raise TransientError(status) from exc
            # the policy answers "not found" for a file this user may not read
            raise ReceiptUnavailable from exc

    def _read_paths(self, record_id: str) -> list[str]:
        from postgrest.exceptions import APIError

        try:
            query = self._get_client().table("document_attachment").select("path").eq("entity_id", record_id)
            rows: Any = query.order("created_at").execute().data
        except httpx.TransportError as exc:
            raise TransientError("cannot reach server") from exc
        except APIError as exc:
            if str(exc.code) == "PGRST301" or "jwt" in str(exc.message).lower():
                raise AuthRequired(str(exc.code)) from exc
            raise TransientError(str(exc.code)) from exc
        return [str(row["path"]) for row in rows]

    def resume_session(self, user_id: str | None = None) -> bool:
        """Sign in again from the saved token of this user (default: the current or last one)."""
        from supabase_auth.errors import AuthRetryableError

        with self._lock:
            user_id = user_id or self.user_id or self._read(self._last_user_key())
            token = self._read(self._token_key(user_id)) if user_id else None
            if not user_id or not token:
                if user_id != self.user_id:
                    self.user_id, self._live = user_id, False
                return False
            try:
                res = self._get_client().auth.refresh_session(token)
            except (httpx.TransportError, AuthRetryableError) as exc:  # outage: keep the saved session
                self.user_id, self._live = user_id, False
                raise TransientError("cannot reach server") from exc
            except Exception as exc:  # invalid/expired/reused refresh token
                log.info("session refresh refused: %s", type(exc).__name__)
                self._write(self._token_key(user_id), None)
                self.user_id, self._live = user_id, False
                return False
            self.user_id, self._live = user_id, res.session is not None
            self._write(self._token_key(user_id), res.session.refresh_token if res.session else None)
            return self._live

    def update_password(self, password: str) -> None:
        from supabase_auth.errors import AuthError, AuthRetryableError

        with self._lock:
            if not self._live and not self.resume_session():
                raise AuthRequired("not signed in")
            try:
                self._get_client().auth.update_user({"password": password})
            except (httpx.TransportError, AuthRetryableError) as exc:
                raise TransientError("cannot reach server") from exc
            except AuthError as exc:  # weak or unchanged password: the server's wording says which
                raise SignInError(exc.message) from exc

    def forget_user(self, user_id: str) -> None:
        """Remove another person's saved session from this PC (they were deactivated)."""
        with self._lock:
            self._write(self._token_key(user_id), None)

    def use_user(self, user_id: str) -> None:
        """After an offline sign-in: only this person's saved session may be used from now on."""
        with self._lock:
            if user_id != self.user_id:
                self._live = False  # nothing is sent until this person's own token has been refreshed
            self.user_id = user_id

    def sign_out(self) -> None:
        """Ends this PC's session only; the user's other PCs stay signed in."""
        with self._lock:
            try:
                if self._client is not None:
                    self._client.auth.sign_out({"scope": "local"})
            except Exception as exc:  # offline: the local session is dropped regardless
                log.info("server sign-out not confirmed: %s", type(exc).__name__)
            finally:
                if self.user_id:
                    self._write(self._token_key(self.user_id), None)
                    self._write(self._last_user_key(), None)
                self._client, self.user_id, self._live = None, None, False

    # -- calls ----------------------------------------------------------------
    def reachable(self) -> bool:
        try:
            r = httpx.get(
                f"{self.config.supabase_url}/auth/v1/health",
                timeout=5,
                headers={"apikey": self.config.supabase_publishable_key},
            )
            return r.status_code < 500
        except httpx.HTTPError:
            return False

    def record_failed_login(self, identifier: str) -> None:
        """The one call made without a session (the server limits what it records)."""
        with self._lock:
            try:
                self._get_client().rpc("sf_record_failed_login", {"identifier": identifier}).execute()
            except Exception as exc:  # best effort: it must never change what the person is told
                log.info("failed login not recorded: %s", type(exc).__name__)

    def call_function(self, name: str, body: dict[str, Any]) -> dict[str, Any]:
        """Call an Edge Function as the signed-in user. Returns its {"status": ...} answer."""
        with self._lock:
            if not self._live and not self.resume_session():
                raise AuthRequired("not signed in")
            session = self._get_client().auth.get_session()  # refreshes an expired access token
            if session is None:
                raise AuthRequired("not signed in")
            try:
                answer = httpx.post(
                    f"{self.config.supabase_url}/functions/v1/{name}",
                    json=body,
                    headers={
                        "apikey": self.config.supabase_publishable_key,
                        "Authorization": f"Bearer {session.access_token}",
                    },
                    timeout=20,
                )
            except httpx.TransportError as exc:
                raise TransientError("cannot reach server") from exc
        if answer.status_code >= 500:
            raise TransientError("server error")
        if answer.status_code == 404:
            return {"status": "rejected", "reason": f"the server function {name} is not installed"}
        try:
            data = answer.json()
        except ValueError:
            data = None
        if not isinstance(data, dict) or "status" not in data:
            return {"status": "rejected", "reason": f"unexpected server answer ({answer.status_code})"}
        return data

    def call_rpc(self, rpc: str, params: dict[str, Any], *, as_user: str | None = None) -> dict[str, Any]:
        """Call as the signed-in user. Without a session nothing is sent (it would go up as anonymous).

        `as_user` is checked under the same lock as the send, so a sign-in on another thread cannot slip
        in between (SYNC-22).
        """
        with self._lock:
            if as_user is not None and self.user_id is not None and as_user != self.user_id:
                raise OtherUser
            self._require_session()
            if as_user is not None and as_user != self.user_id:
                raise OtherUser
            return self._refreshing(lambda: self._rpc(rpc, params))

    def pull(self, rpc: str, params: dict[str, Any]) -> list[dict[str, Any]]:
        """Download rows as the signed-in user (SYNC-11). Errors map as for push."""
        from postgrest.exceptions import APIError

        with self._lock:
            self._require_session()
            try:
                data = self._refreshing(lambda: self._execute(rpc, params))
            except APIError as exc:
                raise PullRefused(f"{exc.code}: {exc.message}") from exc
        if not isinstance(data, list) or not all(isinstance(row, dict) for row in data):
            raise PullRefused(f"unexpected {rpc} result type {type(data).__name__}")
        return data

    def upload(self, path: str, data: bytes, content_type: str, *, as_user: str) -> None:
        """Put one file in the private bucket (SYNC-15). "Already there" is success: files are never replaced."""
        with self._lock:
            if self.user_id is not None and as_user != self.user_id:
                raise OtherUser
            self._require_session()
            if as_user != self.user_id:
                raise OtherUser
            self._refreshing(lambda: self._store(path, data, content_type))

    def _store(self, path: str, data: bytes, content_type: str) -> None:
        from storage3.exceptions import StorageApiError

        try:
            self._get_client().storage.from_("attachments").upload(path, data, {"content-type": content_type})
        except httpx.TransportError as exc:
            raise TransientError(type(exc).__name__) from exc
        except StorageApiError as exc:
            status, code = str(exc.status), str(exc.code)
            if status == "409" or code == "Duplicate":
                return
            if status == "401" or "jwt" in str(exc.message).lower():
                raise AuthRequired(status) from exc
            if status == "429" or status.startswith("5"):
                raise TransientError(status) from exc
            raise UploadRefused(f"{status}: {exc.message}") from exc

    def _require_session(self) -> None:
        if not self._live and not self.resume_session():
            raise AuthRequired("not signed in")

    def _refreshing[T](self, send: Callable[[], T]) -> T:
        try:
            return send()
        except AuthRequired:  # expired access token: refresh once, then repeat
            self._live = False
            if not self.resume_session():
                raise
            return send()

    def _rpc(self, rpc: str, params: dict[str, Any]) -> dict[str, Any]:
        from postgrest.exceptions import APIError

        try:
            data = self._execute(rpc, params)
        except APIError as exc:
            if "document_number_idx" in str(exc.message):
                return {"status": "rejected", "reason": _NUMBER_USED}
            if str(exc.code).startswith("XX"):  # PostgreSQL internal error (SYNC-04): not a refusal of the entry
                raise ServerFault(f"{exc.code}: {exc.message}") from exc
            return {"status": "rejected", "reason": f"{exc.code}: {exc.message}"}
        if not isinstance(data, dict):
            return {"status": "rejected", "reason": f"unexpected RPC result type {type(data).__name__}"}
        if "document_number_idx" in str(data.get("reason")):  # the server function catches it itself
            data = data | {"reason": _NUMBER_USED}
        return data

    def _execute(self, rpc: str, params: dict[str, Any]) -> Any:
        """One request. A database refusal is left as APIError; everything uncertain is mapped here."""
        from postgrest.exceptions import APIError

        try:
            return self._get_client().rpc(rpc, params).execute().data
        except httpx.TransportError as exc:  # timeouts, DNS, connection reset
            raise TransientError(type(exc).__name__) from exc
        except APIError as exc:
            code = str(exc.code or "")
            if code.startswith("PGRST3") or code == "401":  # JWT missing/expired
                raise AuthRequired(code) from exc
            # A refusal by the database always carries a code. No code (rate limit or proxy answer) or 429
            # means we do not know the outcome: retry, never park the document (SYNC-07).
            if not code or code == "429" or code in _TRANSIENT_PG_CODES or code.startswith("5"):
                raise TransientError(code or "no error code") from exc
            raise
