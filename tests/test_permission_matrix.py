"""P12-07 (PERM-E1, PERM-E6): the matrix generated over every screen, role, document type, report, field rule and
feature switch. Everything is read from the tables the app itself uses, so a new screen or field is covered at once.
The server side is supabase/tests/permissions_test.sql and zz_permission_matrix_test.sql.
"""

from __future__ import annotations

import pytest

from stockflow.domain import permissions as perms
from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.features import DOC_SWITCHES, MENU_SWITCHES, SWITCHES
from stockflow.domain.fields import FIELDS
from stockflow.domain.menu import MENU
from stockflow.domain.session import Session
from stockflow.services import reports
from stockflow.services.feature_service import FeatureService, menu_on
from stockflow.services.field_service import FieldService
from stockflow.services.ops import TYPES, DocumentService
from stockflow.services.reports import base
from stockflow.services.settings_service import SettingsService

SCREENS = tuple(sub.key for module in MENU for sub in module.subs)
OTHERS = tuple(r for r in perms.ROLES if r != "owner")


def test_every_screen_of_the_menu_has_a_permission_key():
    assert [k for k in SCREENS if k not in perms.ALL_KEYS] == []


@pytest.mark.parametrize("role", perms.ROLES)
@pytest.mark.parametrize("row", perms.TABLE, ids=lambda r: r.label)
def test_every_cell_of_the_table(role, row):
    granted = perms.cell_actions(row.cells[perms.ROLES.index(role)])
    for key in row.keys:
        assert {a for a in perms.ACTIONS if perms.builtin(role).can(key, a)} >= granted


@pytest.mark.parametrize("role", perms.ROLES)
@pytest.mark.parametrize("doc_type", [t for t, k in TYPES.items() if not k.child_only])
def test_a_role_without_add_cannot_save(conn, role, doc_type):
    session = Session.builtin(role, "u1")
    if session.permissions.can(TYPES[doc_type].menu, "add"):
        pytest.skip("this role may add")
    # a switched-off document is refused before the role is looked at
    refused = (PermissionDenied, ValidationError) if doc_type in DOC_SWITCHES else PermissionDenied
    with pytest.raises(refused):
        DocumentService(conn, session).save(doc_type, {})
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


@pytest.mark.parametrize("role", perms.ROLES)
@pytest.mark.parametrize("report", reports.REPORTS, ids=lambda r: r.key)
def test_a_report_follows_its_group_and_flags(conn, role, report):
    session = Session.builtin(role, "u1")
    allowed = session.permissions.can(f"reports.{report.group}", "view") and all(
        session.permissions.has_flag(f) for f in report.flags
    )
    if not allowed:
        assert not base.available(conn, session, report)
    shown = base.visible_columns(conn, session, report)
    assert all(not c.flag or session.permissions.has_flag(c.flag) for c in shown)


@pytest.mark.parametrize("role", OTHERS)
def test_only_the_owner_writes_rules_switches_and_settings(conn, role):
    session = Session.builtin(role, "u1")
    for key in FIELDS:
        with pytest.raises(PermissionDenied):
            FieldService(conn, session).set(key, "hidden", role="viewer")
    for key in SWITCHES:
        with pytest.raises(PermissionDenied):
            FeatureService(conn, session).set(key, False)
    with pytest.raises(PermissionDenied):
        SettingsService(conn, session).set("factory_name", "x")


@pytest.mark.parametrize("menu_key, switch", MENU_SWITCHES.items())
def test_a_switched_off_feature_hides_its_screen(conn, menu_key, switch):
    conn.execute(
        "INSERT INTO feature_switch (key, enabled, version, sync_state, updated_at) VALUES (?,0,2,'synced','') "
        "ON CONFLICT (key) DO UPDATE SET enabled=0",
        (switch,),
    )
    assert not menu_on(conn, menu_key)
