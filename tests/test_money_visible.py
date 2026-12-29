"""PD-91 temporary policy: no rule hides money from Manager or Accountant (owner, 29 December 2026)."""

from __future__ import annotations

import re
from pathlib import Path

import pytest

from stockflow.domain.errors import ValidationError
from stockflow.domain.fields import FIELDS, MONEY_NAMES, is_money
from stockflow.domain.session import Session
from stockflow.services.field_service import INCOMPLETE, FieldService, books_warning, effective

OWNER = Session.builtin("owner", "o")
SQL = Path(__file__).parents[1] / "supabase/migrations/20270203000000_money_visible.sql"


def stored(conn, key, role):
    conn.execute(
        "INSERT INTO field_rule (id, field_key, role, level, version, sync_state, updated_at) "
        "VALUES (?,?,?,'hidden',1,'synced','2026-12-29')",
        (f"{key}|role:{role}", key, role),
    )


@pytest.mark.parametrize("role", ["manager", "accountant"])
def test_a_money_rule_cannot_be_set(conn, role):
    with pytest.raises(ValidationError, match="money is not hidden"):
        FieldService(conn, OWNER).set("bora_entry.amount", "hidden", role=role)


@pytest.mark.parametrize("role", ["manager", "accountant"])
def test_a_saved_money_rule_is_ignored_but_kept(conn, role):
    stored(conn, "party.credit_limit", role)
    assert effective(conn, Session.builtin(role, "u"), "party.credit_limit").visible
    assert conn.execute("SELECT level FROM field_rule").fetchone()[0] == "hidden"


def test_other_fields_and_other_roles_are_still_hidden(conn):
    FieldService(conn, OWNER).set("bora_entry.vehicle_no", "hidden", role="manager")
    stored(conn, "party.credit_limit", "viewer")
    assert not effective(conn, Session.builtin("manager", "u"), "bora_entry.vehicle_no").visible
    assert not effective(conn, Session.builtin("viewer", "u"), "party.credit_limit").visible


def test_the_warning_stays_until_the_server_says_nothing_is_held_back(conn):
    """A server without 20270203 still holds lines back for the saved rule."""
    manager = Session.builtin("manager", "u")
    stored(conn, "bora_entry.amount", "manager")
    assert books_warning(conn, manager) == INCOMPLETE
    conn.execute("INSERT INTO app_setting (key, value) VALUES ('hidden_fields', '[]')")
    assert books_warning(conn, manager) == ""


def test_no_other_field_reveals_money_and_the_server_has_the_same_list():
    assert not [
        k
        for k, f in FIELDS.items()
        if not is_money(k) and any(is_money(r) for r in f.reveals) and k.rsplit(".", 1)[1] != "balance"
    ]
    array = re.search(r"array\[(.*?)\]\)", SQL.read_text(encoding="utf-8"), re.S)
    assert array and set(re.findall(r"'(\w+)'", array.group(1))) == MONEY_NAMES
