"""P6R-02: without a server, replay the v2 seed and the v3 row changes, then compare with the Python table."""

import re
from pathlib import Path

from stockflow.domain import permissions as perms

MIGRATIONS = Path(__file__).resolve().parents[1] / "supabase" / "migrations"
V2 = (MIGRATIONS / "20261218000000_permissions.sql").read_text(encoding="utf-8")
V3 = (MIGRATIONS / "20270115000000_permissions_v3.sql").read_text(encoding="utf-8")
PAYMENTS = (MIGRATIONS / "20270197000000_payment_authorization.sql").read_text(encoding="utf-8")
PAYMENT_ROW = re.compile(r"^    \('(\w+)', '(finance\.payment_\w+)', " + ", ".join(["(true|false)"] * 4) + r"\)", re.M)
CELLS = ", ".join(["(true|false)"] * 5)
ROW = re.compile(rf"^    \('(\w+)', '([\w.]+)', {CELLS}\)", re.M)


def _rows(sql):
    return {(r[0], r[1]): tuple(v == "true" for v in r[2:]) for r in ROW.findall(sql)}


def _items(sql):
    return set(re.findall(r"^    \('([a-z_.]+)'\)[,;]$", sql, re.M))


def _expected():
    return {
        (role, key): (
            *(perms.builtin(role).can(key, a) for a in perms.ACTIONS),
            perms.is_setting_cell(role, key),
        )
        for role in perms.ROLES
        for key in perms.ALL_KEYS
    }


def test_a_migrated_database_holds_the_v3_table():
    dropped = re.search(r"delete from public\.permission_item where sub_menu in \((.*)\);", V3)[1]
    retired = set(re.findall(r"'([\w.]+)'", dropped))
    later = set(re.findall(r"\('(finance\.payment_\w+)'\)", PAYMENTS))
    assert (_items(V2) - retired) | _items(V3) | later == set(perms.ALL_KEYS)
    assert not _items(V3) & _items(V2)

    rows = {k: v for k, v in _rows(V2).items() if k[1] not in retired}
    update = "set can_view = false, is_setting = true\nwhere role = 'manager' and sub_menu = 'dashboard.money_cards'"
    assert update in V3
    rows["manager", "dashboard.money_cards"] = (False, False, False, False, True)
    for key, value in _rows(V3).items():
        rows.setdefault(key, value)  # on conflict do nothing
    for key in [
        ("owner", "finance.payables"),
        ("accountant", "finance.payables"),
        ("owner", "finance.cash_bank_book"),
        ("accountant", "finance.cash_bank_book"),
    ]:
        rows[key] = (True, True, True, True, False)  # 20270172: purchase bills and cash entries (PD-26)
    rows["owner", "finance.cost_sheet"] = (True, True, False, False, False)  # 20270172: the month lock
    for role, key, *cells in PAYMENT_ROW.findall(PAYMENTS):  # 20270197, no is_setting cell
        rows.setdefault((role, key), (*(v == "true" for v in cells), False))
    assert rows == _expected()


def test_the_migration_adds_and_returns_every_flag():
    old = ("override_credit_limit", "view_costs_profit", "view_salaries", "approve_large_expense", "lock_month")
    new = tuple(f for f in perms.FLAGS if f not in old)
    assert tuple(re.findall(r"add column (\w+) boolean not null default false", V3)) == new
    assert f"update public.role_flag set {', '.join(f'{f} = true' for f in new)}\nwhere role = 'owner';" in V3
    for flag in perms.FLAGS:
        assert f"when '{flag}' then f.{flag}" in V3  # has_flag
        assert f"('{flag}', r.{flag})" in V3  # sf_my_profile
    for role in perms.ROLES:
        held = {f for f in new if perms.builtin(role).has_flag(f)}
        assert held == (set(new) if role == "owner" else set())
