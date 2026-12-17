"""Supabase gateway: RPC error mapping and the keyring session (P0-10), with a fake client."""

import os

import httpx
import pytest
from postgrest.exceptions import APIError, APIErrorFromJSON, generate_default_error_message
from supabase_auth.errors import AuthApiError, AuthRetryableError

from stockflow.config import AppConfig
from stockflow.domain.errors import SignInError, WrongPassword
from stockflow.infrastructure.supabase_gateway import SupabaseGateway
from stockflow.sync.engine import AuthRequired, PullRefused, TransientError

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

    def _session(self, token, user_id="u-1"):
        session = type("Session", (), {"refresh_token": token})
        return type("Auth", (), {"session": session, "user": type("User", (), {"id": user_id})})

    def sign_in_with_password(self, credentials):
        return self._session("token-1")

    def set_session(self, access_token, refresh_token):
        return self._session(refresh_token, "u-named")

    def refresh_session(self, token):
        if self.error:
            raise self.error
        self.refreshed_with = token
        return self._session("token-2")

    def sign_out(self, options=None):
        self.signed_out_with = options


def gateway(client, live=True):
    g = SupabaseGateway(CONFIG)
    g._client = client
    g._live, g.user_id = live, "u-1" if live else None
    return g


def api_error(status, body):
    """Build the error exactly as postgrest does for this HTTP answer."""
    response = httpx.Response(status, content=body)
    try:
        return APIError(dict(APIErrorFromJSON.model_validate_json(body)))
    except ValueError:
        return APIError(generate_default_error_message(response))


def tokens(vault):
    """Saved refresh tokens by user id."""
    return {key.rsplit(":", 1)[1]: value for (_, key), value in vault.items() if ":refresh_token:" in key}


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
    assert tokens(vault) == {"u-1": "token-1"} and "secret-password" not in str(vault)
    assert g.resume_session() and client.refreshed_with == "token-1"
    assert tokens(vault) == {"u-1": "token-2"}  # refresh tokens are single use
    client.error = RuntimeError("refused")
    assert not g.resume_session() and tokens(vault) == {}


def test_a_queued_write_is_never_sent_without_a_session():
    client = FakeClient(data={"status": "applied"})
    with pytest.raises(AuthRequired):
        gateway(client, live=False).call_rpc("f", {})


def test_an_expired_token_is_refreshed_once_and_the_call_repeated(vault):
    class Expiring(FakeClient):
        calls = 0

        def execute(self):
            Expiring.calls += 1
            if Expiring.calls == 1:
                raise APIError({"code": "PGRST301", "message": "JWT expired"})
            return super().execute()

    g = gateway(FakeClient(), live=False)
    g.sign_in("owner@example.com", "pw")
    g._client = client = Expiring(data={"status": "applied"})
    assert g.call_rpc("f", {}) == {"status": "applied"} and client.refreshed_with == "token-1"


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (AuthApiError("Invalid login credentials", 400, "invalid_credentials"), WrongPassword),
        (AuthApiError("too many", 429, "over_request_rate_limit"), SignInError),
        (AuthApiError("boom", 500, "unexpected_failure"), TransientError),
        (AuthRetryableError("bad gateway", 502), TransientError),
        (httpx.ConnectError("no network"), TransientError),
    ],
)
def test_sign_in_failures(error, expected):
    class Refusing(FakeClient):
        def sign_in_with_password(self, credentials):
            raise error

    with pytest.raises(expected):
        gateway(Refusing(), live=False).sign_in("owner@example.com", "pw")


def test_an_outage_during_refresh_keeps_the_saved_session(vault):
    client = FakeClient()
    g = gateway(client, live=False)
    g.sign_in("owner@example.com", "pw")
    client.error = AuthRetryableError("bad gateway", 502)
    with pytest.raises(TransientError):
        g.resume_session()
    assert tokens(vault) == {"u-1": "token-1"}


def test_sign_out_ends_only_this_pcs_session(vault):
    client = FakeClient()
    g = gateway(client, live=False)
    g.sign_in("owner@example.com", "pw")
    g.sign_out()
    assert client.signed_out_with == {"scope": "local"} and tokens(vault) == {}
    with pytest.raises(AuthRequired):
        g.call_rpc("f", {})


def test_two_users_on_one_pc_each_keep_their_own_session(vault):
    class TwoUsers(FakeClient):
        def sign_in_with_password(self, credentials):
            return self._session(f"token-{credentials['email']}", credentials["email"])

        def refresh_session(self, token):
            self.refreshed_with = token
            return self._session(token + "+", token.removeprefix("token-").rstrip("+"))

    client = TwoUsers()
    g = gateway(client, live=False)
    g.sign_in("ali@x", "pw")
    g.sign_in("sana@x", "pw")
    assert tokens(vault) == {"ali@x": "token-ali@x", "sana@x": "token-sana@x"}
    assert g.resume_session("ali@x") and (g.user_id, client.refreshed_with) == ("ali@x", "token-ali@x")
    assert g.resume_session("sana@x") and (g.user_id, client.refreshed_with) == ("sana@x", "token-sana@x")
    fresh = gateway(client, live=False)  # application restarted: the last user's session is the default
    assert fresh.resume_session() and fresh.user_id == "sana@x"
    fresh.sign_out()
    assert list(tokens(vault)) == ["ali@x"]


def test_a_failed_login_is_reported_without_a_session():
    sent = []

    class Recording(FakeClient):
        def rpc(self, name, params):
            sent.append((name, params))
            return self

    gateway(Recording(), live=False).record_failed_login("ghost@x.pk")
    assert sent == [("sf_record_failed_login", {"identifier": "ghost@x.pk"})]


def name_function(monkeypatch, status, body):
    """Answer the name-sign-in Edge Function."""
    sent = []

    def post(url, **kwargs):
        sent.append((url, kwargs["json"]))
        return httpx.Response(status, json=body, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    return sent


def test_a_user_name_signs_in_through_the_server_function(monkeypatch, vault):
    sent = name_function(monkeypatch, 200, {"status": "ok", "access_token": "a", "refresh_token": "token-n"})
    g = gateway(FakeClient(), live=False)
    assert g.sign_in("ali", "pw") == "u-named"
    assert sent == [("https://example.supabase.co/functions/v1/name-sign-in", {"user_name": "ali", "password": "pw"})]
    assert tokens(vault) == {"u-named": "token-n"}


@pytest.mark.parametrize(
    ("status", "body", "expected", "message"),
    [
        (401, {"status": "rejected", "reason": "Wrong user name or password"}, WrongPassword, "Wrong user name"),
        (429, {"status": "rejected", "reason": "Too many attempts."}, SignInError, "Too many"),
        (404, {"message": "not found"}, SignInError, "email"),
        (503, {}, TransientError, "server"),
    ],
)
def test_user_name_sign_in_failures(monkeypatch, status, body, expected, message):
    name_function(monkeypatch, status, body)
    with pytest.raises(expected, match=message):
        gateway(FakeClient(), live=False).sign_in("ali", "pw")


def test_after_an_offline_sign_in_only_that_persons_saved_session_is_used(vault):
    client = FakeClient(data={"status": "applied"})
    g = gateway(client, live=False)
    g.sign_in("owner@example.com", "pw")  # saves token-1 for u-1
    g.use_user("someone-else")
    with pytest.raises(AuthRequired):
        g.call_rpc("f", {})
    g.use_user("u-1")
    assert g.call_rpc("f", {}) == {"status": "applied"} and client.refreshed_with == "token-1"


def test_a_server_function_is_called_as_the_signed_in_user(monkeypatch, vault):
    class WithToken(FakeClient):
        def get_session(self):
            return type("Session", (), {"access_token": "access-1"})

    sent = []

    def post(url, **kwargs):
        sent.append((url, kwargs["headers"]["Authorization"], kwargs["json"]))
        return httpx.Response(200, json={"status": "applied"}, request=httpx.Request("POST", url))

    monkeypatch.setattr(httpx, "post", post)
    assert gateway(WithToken()).call_function("admin-users", {"action": "x"}) == {"status": "applied"}
    assert sent == [("https://example.supabase.co/functions/v1/admin-users", "Bearer access-1", {"action": "x"})]
    with pytest.raises(AuthRequired):
        gateway(WithToken(), live=False).call_function("admin-users", {})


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


def test_pull_returns_the_list():
    rows = [{"id": "a", "change_id": 7}]
    assert gateway(FakeClient(data=rows)).pull("sf_pull_parties", {"since": 0}) == rows
    assert gateway(FakeClient(data=[])).pull("f", {}) == []


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (httpx.ReadTimeout("slow"), TransientError),
        (api_error(503, b'{"message":"unavailable"}'), TransientError),
        (APIError({"code": "PGRST301", "message": "JWT expired"}), AuthRequired),
        (APIError({"code": "42501", "message": "permission denied"}), PullRefused),
    ],
)
def test_pull_errors_are_mapped_like_push(error, expected):
    with pytest.raises(expected):
        gateway(FakeClient(error=error)).pull("f", {})


def test_pull_refuses_an_answer_that_is_not_a_list_of_rows():
    for data in ({"status": "applied"}, None, [1]):
        with pytest.raises(PullRefused):
            gateway(FakeClient(data=data)).pull("f", {})


def test_pull_needs_a_session():
    with pytest.raises(AuthRequired):
        gateway(FakeClient(data=[]), live=False).pull("f", {})
