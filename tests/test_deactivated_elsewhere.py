"""An online PC removes a deactivated user's offline sign-in and saved session (SYNC-20, PERM-04)."""

import pytest
from test_auth_service import profile
from test_offline_login import FakeAuth

from stockflow.domain.errors import SignInError
from stockflow.services.auth_service import AuthService


def test_a_user_deactivated_elsewhere_loses_offline_sign_in_on_this_pc(db_path, conn, vault):
    accounts = {
        "manager@x.pk": ("pw", profile("manager", user_id="u2")),
        "owner@x.pk": ("pw", profile("owner", user_id="u1")),
    }
    inactive: list[str] = []
    forgotten: list[str] = []

    class Server(FakeAuth):
        def use_user(self, user_id):
            pass

        def forget_user(self, user_id):
            forgotten.append(user_id)

        def call_rpc(self, rpc, params, *, as_user=None):
            if rpc == "sf_inactive_users":
                return {"status": "ok", "inactive": [u for u in params["p_ids"] if u in inactive]}
            return super().call_rpc(rpc, params, as_user=as_user)

    auth = AuthService(db_path, Server(accounts))
    auth.sign_in("manager@x.pk", "pw")
    auth.sign_in("owner@x.pk", "pw")
    assert auth.check_current_user() and forgotten == []

    inactive.append("u2")  # done by the Owner on another PC
    assert auth.check_current_user()
    assert forgotten == ["u2"]
    flags = dict(conn.execute("SELECT user_id, inactive FROM session_profile").fetchall())
    assert flags == {"u1": 0, "u2": 1}

    offline = AuthService(db_path, Server(accounts, offline=True))
    with pytest.raises(SignInError):
        offline.sign_in("manager@x.pk", "pw")
    assert offline.sign_in("owner@x.pk", "pw").user_id == "u1"
