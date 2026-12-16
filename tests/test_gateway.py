"""Supabase gateway: RPC error mapping and the keyring session (P0-10), with a fake client."""

import os

import httpx
import keyring
import pytest
from postgrest.exceptions import APIError, APIErrorFromJSON, generate_default_error_message

from stockflow.config import AppConfig
from stockflow.infrastructure.supabase_gateway import SupabaseGateway
from stockflow.sync.engine import AuthRequired, TransientError

CONFIG = AppConfig(supabase_url="https://example.supabase.co", supabase_publishable_key="sb_publishable_test")


class FakeClient:
    """Stands in for both `client.rpc(...).execute()` and `client.auth`."""

    def __init__(self, data=None, error=None):
        self.data, self.error = data, error
        self.auth = self
        self.refreshed_with = None

    def rpc(self, name, params):
        return self

    def execute(self):
        if self.error:
            raise self.error
        return type("Response", (), {"data": self.data})

    def _session(self, token):
        session = type("Session", (), {"refresh_token": token})
        return type("Auth", (), {"session": session, "user": type("User", (), {"id": "u-1"})})

    def sign_in_with_password(self, credentials):
        return self._session("token-1")

    def refresh_session(self, token):
        if self.error:
            raise self.error
        self.refreshed_with = token
        return self._session("token-2")

    def sign_out(self):
        pass


def gateway(client):
    g = SupabaseGateway(CONFIG)
    g._client = client
    return g


def api_error(status, body):
    """Build the error exactly as postgrest does for this HTTP answer."""
    response = httpx.Response(status, content=body)
    try:
        return APIError(dict(APIErrorFromJSON.model_validate_json(body)))
    except ValueError:
        return APIError(generate_default_error_message(response))


@pytest.fixture
def vault(monkeypatch):
    store: dict[tuple[str, str], str] = {}
    monkeypatch.setattr(keyring, "get_password", lambda s, k: store.get((s, k)))
    monkeypatch.setattr(keyring, "set_password", lambda s, k, v: store.__setitem__((s, k), v))
    monkeypatch.setattr(keyring, "delete_password", lambda s, k: store.pop((s, k), None))
    return store


def test_result_is_returned():
    assert gateway(FakeClient(data={"status": "applied"})).call_rpc("f", {}) == {"status": "applied"}
    assert gateway(FakeClient(data=[1])).call_rpc("f", {})["status"] == "rejected"


@pytest.mark.parametrize(
    "error",
    [
        httpx.ConnectError("no network"),
        httpx.ReadTimeout("slow"),
        api_error(429, b'{"message":"API rate limit exceeded"}'),
        api_error(429, b"<html>slow down</html>"),
        api_error(503, b'{"message":"unavailable"}'),
        api_error(502, b"<html>bad gateway</html>"),
        APIError({"code": "40001", "message": "serialization failure"}),
    ],
)
def test_temporary_failures_are_retried_never_rejected(error):
    with pytest.raises(TransientError):
        gateway(FakeClient(error=error)).call_rpc("f", {})


@pytest.mark.parametrize(
    "error", [APIError({"code": "PGRST301", "message": "JWT expired"}), api_error(401, b"<html>no</html>")]
)
def test_expired_session_asks_for_sign_in(error):
    with pytest.raises(AuthRequired):
        gateway(FakeClient(error=error)).call_rpc("f", {})


def test_database_refusal_is_rejected_with_reason():
    error = APIError({"code": "23505", "message": "lot number already used"})
    result = gateway(FakeClient(error=error)).call_rpc("f", {})
    assert result == {"status": "rejected", "reason": "23505: lot number already used"}


def test_session_is_kept_in_the_keyring_and_password_is_not(vault):
    client = FakeClient()
    g = gateway(client)
    assert g.sign_in("owner@example.com", "secret-password") == "u-1"
    assert list(vault.values()) == ["token-1"]
    assert g.resume_session() and client.refreshed_with == "token-1"
    assert list(vault.values()) == ["token-2"]  # refresh tokens are single use
    client.error = RuntimeError("refused")
    assert not g.resume_session() and vault == {}


@pytest.mark.skipif(not os.environ.get("STOCKFLOW_STAGING_EMAIL"), reason="no staging Supabase project configured")
def test_staging_sign_in_and_one_rpc():
    """Set STOCKFLOW_STAGING_URL, _KEY, _EMAIL and _PASSWORD (a staging project, never production)."""
    env = os.environ
    g = SupabaseGateway(
        AppConfig(supabase_url=env["STOCKFLOW_STAGING_URL"], supabase_publishable_key=env["STOCKFLOW_STAGING_KEY"])
    )
    g.sign_in(env["STOCKFLOW_STAGING_EMAIL"], env["STOCKFLOW_STAGING_PASSWORD"])
    try:
        # this exact reason means: migration applied, function callable, and the user has an active role
        assert g.call_rpc("sf_upsert_party", {"payload": {}}) == {
            "status": "rejected",
            "reason": "client_doc_id and id are required",
        }
    finally:
        g.sign_out()
