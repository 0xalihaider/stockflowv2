"""The cached permission set and the one shared service-level check (PERM-E1, PERM-E5, PERM-E6)."""

import pytest

from stockflow.domain import permissions as perms
from stockflow.domain.errors import PermissionDenied
from stockflow.domain.session import Session
from stockflow.services import permission_service
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.sync.outbox import counts


@pytest.mark.parametrize("role", perms.ROLES)
def test_cache_returns_exactly_what_was_saved_for_every_row_and_action(conn, role):
    permission_service.save_session(conn, Session.builtin(role, "u1"))
    loaded = permission_service.load_session(conn, "u1")
    assert loaded is not None and loaded.role == role
    for key in perms.ALL_KEYS:
        for action in perms.ACTIONS:
            assert loaded.permissions.can(key, action) == perms.builtin(role).can(key, action), (key, action)
    assert loaded.permissions.flags == perms.builtin(role).flags


def test_each_user_has_their_own_cache_and_a_new_save_replaces_it(conn):
    permission_service.save_session(conn, Session.builtin("owner", "u1"))
    permission_service.save_session(conn, Session.builtin("viewer", "u2"))
    permission_service.save_session(conn, Session.builtin("manager", "u1"))  # demoted
    one, two = permission_service.load_session(conn, "u1"), permission_service.load_session(conn, "u2")
    assert one is not None and two is not None
    assert one.permissions == perms.builtin("manager") and two.permissions == perms.builtin("viewer")
    assert permission_service.load_session(conn, "nobody") is None


@pytest.mark.parametrize("role", perms.ROLES)
def test_party_service_follows_the_matrix(conn, role):
    session = Session.builtin(role, "u1")
    service = PartyService(conn, session)
    data = PartyInput("A", "Company", ("Buyer",))
    owner = PartyService(conn, Session.builtin("owner", "u0"))
    existing = owner.create(data)
    for action, call in (("add", lambda: service.create(data)), ("edit", lambda: service.update(existing, data))):
        before = counts(conn)["pending"]
        if session.permissions.can("masters.parties", action):
            call()
        else:
            with pytest.raises(PermissionDenied):
                call()
            assert counts(conn)["pending"] == before


def test_changing_a_credit_limit_needs_its_own_permission(conn):
    """A custom role may edit parties without being allowed to edit credit limits (PERM-07)."""
    grants = perms.Permissions.of([("masters.parties", a) for a in ("view", "add", "edit")])
    clerk = PartyService(conn, Session("u9", "Clerk", "clerk", grants))
    with pytest.raises(PermissionDenied):
        clerk.create(PartyInput("A", "Company", ("Buyer",), credit_limit="5"))
    pid = clerk.create(PartyInput("A", "Company", ("Buyer",)))
    with pytest.raises(PermissionDenied):
        clerk.update(pid, PartyInput("A", "Company", ("Buyer",), credit_limit="5"))
    clerk.update(pid, PartyInput("B", "Company", ("Buyer",)))
