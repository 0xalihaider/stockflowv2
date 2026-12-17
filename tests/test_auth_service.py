"""Sign-in: who the server says you are becomes the session and the local cache (PRD Part 12 §9.1)."""

import pytest

from stockflow.domain import permissions as perms
from stockflow.domain.errors import SignInError, WrongPassword
from stockflow.services import permission_service
from stockflow.services.auth_service import AuthService
from stockflow.sync.engine import TransientError


def profile(role="owner", status="ok", user_id="u1", **extra):
    p = perms.builtin(role)
    keys = sorted({k for k, _ in p.grants})
    return {
        "status": status,
        "user_id": user_id,
        "full_name": "Ali",
        "role": role,
        "must_change_password": False,
        "permissions": [{"sub_menu": k, **{f"can_{a}": (k, a) in p.grants for a in perms.ACTIONS}} for k in keys],
        "flags": sorted(p.flags),
        **extra,
    }


class FakeAuth:
    """Stands in for SupabaseGateway: accounts are {identifier: (password, profile)}."""

    def __init__(self, accounts=None, offline=False):
        self.accounts, self.offline = accounts or {"owner@x.pk": ("pw", profile())}, offline
        self.signed_in: dict | None = None
        self.signed_out = 0
        self.logins = 0
        self.failed: list[str] = []
        self.audit_down = False

    def sign_in(self, identifier, password):
        if self.offline:
            raise TransientError("cannot reach server")
        known = self.accounts.get(identifier)
        if known is None or known[0] != password:
            raise WrongPassword
        self.signed_in = known[1]
        return known[1].get("user_id", "u1")

    def call_rpc(self, rpc, params, *, as_user=None):
        if rpc == "sf_record_login":
            if self.audit_down:
                raise TransientError("audit down")
            self.logins += 1
            return {"status": "ok"}
        if rpc == "sf_inactive_users":
            return {"status": "ok", "inactive": []}
        assert rpc == "sf_my_profile" and self.signed_in is not None
        return self.signed_in

    def record_failed_login(self, identifier):
        if self.audit_down:
            raise TransientError("audit down")
        self.failed.append(identifier)

    def sign_out(self):
        self.signed_in = None
        self.signed_out += 1


def test_owner_signs_in_and_the_permissions_are_cached(conn, db_path):
    session = AuthService(db_path, FakeAuth()).sign_in(" owner@x.pk ", "pw")
    assert (session.user_id, session.role, session.offline) == ("u1", "owner", False)
    assert session.permissions == perms.builtin("owner")
    assert permission_service.load_session(conn, "u1") == session


def test_inactive_user_is_refused_and_signed_out(conn, db_path):
    gateway = FakeAuth({"old@x.pk": ("pw", {"status": "inactive"})})
    with pytest.raises(SignInError, match="inactive"):
        AuthService(db_path, gateway).sign_in("old@x.pk", "pw")
    assert gateway.signed_out == 1


def test_a_sign_in_without_a_stockflow_user_is_refused(conn, db_path):
    gateway = FakeAuth({"new@x.pk": ("pw", {"status": "unknown"})})
    with pytest.raises(SignInError, match="Owner"):
        AuthService(db_path, gateway).sign_in("new@x.pk", "pw")
    assert gateway.signed_out == 1


def test_wrong_password_and_empty_fields(conn, db_path):
    service = AuthService(db_path, FakeAuth())
    for identifier, password in (("owner@x.pk", "nope"), ("", "pw"), ("owner@x.pk", "")):
        with pytest.raises(SignInError):
            service.sign_in(identifier, password)
    assert conn.execute("SELECT count(*) FROM session_profile").fetchone()[0] == 0


def test_no_server_configured(db_path, conn):
    with pytest.raises(SignInError, match="server"):
        AuthService(db_path, None).sign_in("owner@x.pk", "pw")


def test_logins_and_wrong_passwords_are_reported_to_the_audit_log(conn, db_path):
    gateway = FakeAuth()
    service = AuthService(db_path, gateway)
    service.sign_in("owner@x.pk", "pw")
    with pytest.raises(SignInError):
        service.sign_in("owner@x.pk", "nope")
    assert gateway.logins == 1 and gateway.failed == ["owner@x.pk"]


def test_an_audit_problem_never_blocks_or_changes_the_answer(conn, db_path):
    gateway = FakeAuth()
    gateway.audit_down = True
    service = AuthService(db_path, gateway)
    assert service.sign_in("owner@x.pk", "pw").role == "owner"
    with pytest.raises(WrongPassword):
        service.sign_in("owner@x.pk", "nope")


def test_both_identifiers_sign_in_and_give_the_same_error(conn, db_path):
    gateway = FakeAuth({"owner@x.pk": ("pw", profile()), "ali": ("pw", profile())})
    service = AuthService(db_path, gateway)
    for identifier in ("owner@x.pk", "ali"):
        assert service.sign_in(identifier, "pw").role == "owner"
    errors = []
    for identifier in ("ghost", "ali", "owner@x.pk"):
        with pytest.raises(WrongPassword) as caught:
            service.sign_in(identifier, "nope")
        errors.append(str(caught.value))
    assert len(set(errors)) == 1
    assert gateway.failed == ["owner@x.pk"]  # the server function records failures of user names itself
