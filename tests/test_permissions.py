"""The permission matrix is the PRD table (Part 12 §9.2), and the server SQL test is generated from it."""

import re
import subprocess
import sys
from pathlib import Path

import pytest

from stockflow.domain import permissions as perms
from stockflow.domain.errors import PermissionDenied
from stockflow.domain.menu import MENU

ROOT = Path(__file__).resolve().parents[1]


def reference_table(number: int = 2) -> list[tuple[str, ...]]:
    text = (ROOT / "PERMISSIONS_REFERENCE.md").read_text(encoding="utf-8")
    section = text.split(f"\n## {number}. ")[1].split("\n## ")[0]
    rows = [tuple(c.strip() for c in line.strip("|").split("|")) for line in section.splitlines() if line[:1] == "|"]
    return rows[2:]  # header and separator


def test_code_table_is_the_prd_table_verbatim():
    assert [(r.label, *r.cells) for r in perms.PRD_TABLE] == reference_table()


def test_as_v2_rows_are_the_reference_rows_verbatim():
    assert [(r.label, *r.cells) for r in perms.AS_V2_TABLE] == reference_table(3)


def test_rows_v3_does_not_cover_are_owner_only():  # PD-51
    for row in perms.UNCOVERED_TABLE:
        assert row.cells[1:] == ("—", "—", "—")


def test_every_menu_page_has_exactly_one_row():
    keys = [k for r in perms.TABLE for k in r.keys]
    pages = [s.key for m in MENU for s in m.subs] + [m.key for m in MENU if not m.subs]
    # Payables has the PRD's view row and the Purchase Bill row that adds to it (PD-26)
    assert sorted(k for k in set(keys) if keys.count(k) > 1) == ["finance.payables"]
    assert set(keys) == set(pages) | set(perms.EXTRA_KEYS) == set(perms.ALL_KEYS)


@pytest.mark.parametrize(
    ("role", "key", "allowed"),
    [
        ("owner", "operations.bora_entry", "view add edit cancel"),
        ("manager", "operations.bora_entry", "view add"),
        ("accountant", "operations.bora_entry", "view"),
        ("viewer", "inventory.stock_adjustment", ""),
        ("manager", "finance.make_payment", ""),  # (setting) cells start Off (OQ-04)
        ("viewer", "dashboard.money_cards", ""),  # (setting) cells start Off (OQ-05)
        ("manager", "finance.party_ledger", ""),
        ("accountant", "finance.daily_expenses", "view add edit"),
        ("owner", "masters.credit_limits", "edit"),
        ("manager", "masters.employees", "view"),
        ("manager", "dashboard.money_cards", ""),  # v3: now a (setting) cell
        ("manager", "processing.process_issue", "view add"),
        ("viewer", "inventory.than_tools", ""),
        ("accountant", "inventory.opening_stock", "view"),
        ("manager", "sales.dispatch_gatepass", "view add"),
        ("manager", "payroll.pay_worker", ""),
        ("accountant", "payroll.pay_worker", "view add edit"),
        ("accountant", "payroll.rate_card", "view"),
        ("accountant", "admin.integrity_check", "view"),
        ("owner", "sales.gatepass_register", "view"),
        ("manager", "sales.gatepass_register", ""),
        ("manager", "payroll.attendance", ""),
        ("accountant", "masters.lists", ""),
    ],
)
def test_built_in_defaults(role, key, allowed):
    p = perms.builtin(role)
    assert " ".join(a for a in perms.ACTIONS if p.can(key, a)) == allowed


def test_flags():
    assert len(perms.FLAGS) == 9
    assert {"approve_advance", "manage_features", "manage_fields", "edit_field_help"} <= set(perms.FLAGS)
    held = {role: {f for f in perms.FLAGS if perms.builtin(role).has_flag(f)} for role in perms.ROLES}
    assert held == {
        "owner": set(perms.FLAGS),
        "manager": set(),
        "accountant": {"view_costs_profit", "view_salaries"},
        "viewer": set(),
    }


def test_require_and_unknown_names():
    p = perms.builtin("viewer")
    p.require("masters.parties", "view")
    with pytest.raises(PermissionDenied):
        p.require("masters.parties", "add")
    with pytest.raises(ValueError):
        p.can("masters.partys")
    with pytest.raises(ValueError):
        p.can("masters.parties", "delete")
    assert not perms.NOTHING.can("masters.parties")


def test_generated_server_test_is_current():
    done = subprocess.run(
        [sys.executable, str(ROOT / "tools" / "gen_permission_sql.py"), "--check"], capture_output=True, text=True
    )
    assert done.returncode == 0, done.stdout + done.stderr
    assert re.search(r"masters\.parties", (ROOT / "supabase/tests/permissions_test.sql").read_text(encoding="utf-8"))
