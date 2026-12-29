"""Offline sign-in (SYNC-20, EQ-06, ADR-0002): only for people who signed in online on this PC, for a few days."""

from datetime import UTC, datetime, timedelta

import pytest
from test_auth_service import FakeAuth, profile

from stockflow.domain.errors import SignInError, WrongPassword
from stockflow.domain.session import Session
from stockflow.services.auth_service import AuthService
from stockflow.services.offline_login import OfflineLogin
from stockflow.services.settings_service import SettingsService

NOW = datetime(2026, 12, 17, 9, 0, tzinfo=UTC)


class Clock:
    now = NOW

    def __call__(self):
        return self.now


class Server(FakeAuth):
    def __init__(self, **accounts):
        super().__init__(accounts or {"owner@x.pk": ("pw", profile())})
        self.user_id = None
        self.profile_override = None

    def use_user(self, user_id):
        self.user_id = user_id

    def call_rpc(self, rpc, params, *, as_user=None):
        if self.offline:
            from stockflow.sync.engine import TransientError

            raise TransientError("offline")
        if rpc == "sf_my_profile" and self.profile_override is not None:
            return self.profile_override
        return super().call_rpc(rpc, params, as_user=as_user)


@pytest.fixture
def setup(conn, db_path):
    server, clock = Server(), Clock()
    service = AuthService(db_path, server, OfflineLogin("test", now=clock))
    return server, clock, service


def test_right_and_wrong_password_offline(setup, vault):
    server, _, service = setup
    online = service.sign_in("owner@x.pk", "pw")
    service.sign_out()
    server.offline = True
    offline = service.sign_in("OWNER@x.pk", "pw")
    assert offline.offline and (offline.user_id, offline.permissions) == (online.user_id, online.permissions)
    assert server.user_id == "u1"  # the sync thread will resume this person's server session, nobody else's
    with pytest.raises(WrongPassword):
        service.sign_in("owner@x.pk", "nope")
    assert "pw" not in [v for v in vault.values()] and all('"pw"' not in v for v in vault.values())


def test_expires_after_the_day_limit_and_a_clock_set_back_is_refused(setup, conn):
    server, clock, service = setup
    service.sign_in("owner@x.pk", "pw")
    server.offline = True
    clock.now = NOW + timedelta(days=3) - timedelta(minutes=1)
    assert service.sign_in("owner@x.pk", "pw").offline
    clock.now = NOW + timedelta(days=3, minutes=1)
    with pytest.raises(SignInError, match="internet"):
        service.sign_in("owner@x.pk", "pw")
    clock.now = NOW - timedelta(days=1)
    with pytest.raises(SignInError, match="date"):
        service.sign_in("owner@x.pk", "pw")
    SettingsService(conn, Session.builtin("owner", "u1")).set("offline_login_days", 10)
    clock.now = NOW + timedelta(days=9)
    assert service.sign_in("owner@x.pk", "pw").offline


def test_never_signed_in_here_is_refused(setup):
    server, _, service = setup
    server.offline = True
    with pytest.raises(SignInError, match="first sign-in"):
        service.sign_in("owner@x.pk", "pw")


def test_deactivation_applies_at_the_next_sync(setup):
    server, _, service = setup
    service.sign_in("owner@x.pk", "pw")
    assert service.check_current_user()
    server.profile_override = {"status": "inactive"}
    assert not service.check_current_user()
    server.offline = True
    with pytest.raises(SignInError, match="first sign-in"):
        service.sign_in("owner@x.pk", "pw")


def test_an_online_refusal_of_an_inactive_user_removes_the_offline_login(setup):
    server, _, service = setup
    service.sign_in("owner@x.pk", "pw")
    server.profile_override = {"status": "inactive"}
    with pytest.raises(SignInError, match="inactive"):
        service.sign_in("owner@x.pk", "pw")
    server.offline = True
    with pytest.raises(SignInError, match="first sign-in"):
        service.sign_in("owner@x.pk", "pw")


def test_no_offline_login_until_the_owner_password_has_been_changed(conn, db_path):
    server = Server(**{"new@x.pk": ("temp", profile("manager", must_change_password=True))})
    service = AuthService(db_path, server, OfflineLogin("test"))
    service.sign_in("new@x.pk", "temp")
    server.offline = True
    with pytest.raises(SignInError, match="first sign-in"):
        service.sign_in("new@x.pk", "temp")


def test_sec05_five_wrong_passwords_offline_lock_this_pc_for_a_while(vault):
    clock = Clock()
    offline = OfflineLogin("test", now=clock)
    offline.remember("ali", "right", "u1")
    for _ in range(4):
        with pytest.raises(WrongPassword):
            offline.verify("ali", "wrong")
    assert offline.verify("ali", "right") == "u1"  # four mistakes, then in: the count starts again
    for _ in range(5):
        with pytest.raises(WrongPassword):
            offline.verify("ali", "wrong")
    with pytest.raises(SignInError, match="Too many attempts"):
        offline.verify("ali", "right")
    clock.now += timedelta(minutes=16)
    assert offline.verify("ali", "right") == "u1"
