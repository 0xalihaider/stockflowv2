"""Roles and permissions (PRD Part 12 §9.2, PERM-01..12). Pure data; the database re-checks (PERM-02).

PRD_TABLE is the PRD table cell for cell; the built-in roles are read from it, never typed twice.
"(setting)" cells start Off and are switched on by the Owner (PERM-12, OQ-04, OQ-05).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.menu import MENU

ROLES = ("owner", "manager", "accountant", "viewer")
ACTIONS = ("view", "add", "edit", "cancel")
FLAGS = ("override_credit_limit", "view_costs_profit", "view_salaries", "approve_large_expense", "lock_month")
_LETTERS = {"V": "view", "A": "add", "E": "edit", "C": "cancel"}

# permissions that are not a page of their own
EXTRA_KEYS = {
    "dashboard.money_cards": "Dashboard: money cards",
    "finance.manual_ledger": "Manual ledger entry",
    "masters.credit_limits": "Credit limits",
}


@dataclass(frozen=True)
class TableRow:
    label: str
    keys: tuple[str, ...]
    cells: tuple[str, str, str, str]  # Owner, Manager, Accountant, Viewer


def _subs(module: str) -> tuple[str, ...]:
    return tuple(s.key for m in MENU if m.key == module for s in m.subs)


def _row(label: str, keys: str | tuple[str, ...], *cells: str) -> TableRow:
    owner, manager, accountant, viewer = cells
    return TableRow(label, (keys,) if isinstance(keys, str) else keys, (owner, manager, accountant, viewer))


PRD_TABLE: tuple[TableRow, ...] = (
    _row("Dashboard: operations cards", "dashboard", "V", "V", "V", "V"),
    _row("Dashboard: money cards", "dashboard.money_cards", "V", "V", "V", "V (setting)"),
    _row("Operations: all sub-menus", _subs("operations"), "A V E C", "A V", "V", "V"),
    _row(
        "Inventory: views",
        tuple(
            f"inventory.{k}"
            for k in ("stock_summary", "yarn_stock", "beam_stock", "grey_cloth_stock", "movement_history")
        ),
        *("V", "V", "V", "V"),
    ),
    _row("Inventory: Stock Adjustment", "inventory.stock_adjustment", "A V E C", "—", "V", "—"),
    _row("Inventory: Waste Sale", "inventory.waste", "A V E C", "A V", "A V E", "V"),
    _row("Sales: Sales Invoice, Return, Job Work Delivery", _subs("sales"), "A V E C", "A V", "V", "V"),
    _row("Sales: override credit limit", (), "Yes", "No", "No", "No"),
    _row(
        "Finance: Payables, Receivables, Ledger (view)",
        ("finance.payables", "finance.receivables", "finance.party_ledger"),
        *("V", "V (setting)", "V", "V (setting)"),
    ),
    _row(
        "Finance: Make / Receive Payment",
        ("finance.make_payment", "finance.receive_payment"),
        *("A V E C", "A V (setting)", "A V E", "—"),
    ),
    _row("Finance: Cheque Register status", "finance.cheque_register", "A V E", "V", "A V E", "V"),
    _row("Finance: Cash and Bank Book", "finance.cash_bank_book", "V", "—", "V", "—"),
    _row("Finance: Daily Expenses", "finance.daily_expenses", "A V E C", "A V", "A V E", "V"),
    _row(
        "Finance: Salaries, Wages, Advances",
        ("finance.staff_salaries", "finance.weaver_wages", "finance.advances"),
        *("A V E C", "—", "A V E", "—"),
    ),
    _row("Finance: Monthly Cost Sheet", "finance.cost_sheet", "V, Lock", "—", "V", "—"),
    _row("Finance: Manual ledger entry", "finance.manual_ledger", "A V E C", "—", "A V", "—"),
    _row("Gate", _subs("gate"), "A V E C", "A V", "V", "V"),
    _row(
        "Masters: Parties, Qualities, Looms",
        ("masters.parties", "masters.qualities", "masters.looms"),
        *("A V E", "A V", "V", "V"),
    ),
    _row("Masters: Credit limits (edit)", "masters.credit_limits", "E", "—", "—", "—"),
    _row("Masters: Employees", "masters.employees", "A V E", "V (no pay rates)", "A V E", "—"),
    _row(
        "Masters: Expense Heads, Accounts",
        ("masters.expense_heads", "masters.accounts"),
        *("A V E", "—", "A V E", "—"),
    ),
    _row(
        "Reports: production, stock, wastage",
        ("reports.production", "reports.stock", "reports.wastage"),
        *("V", "V", "V", "V"),
    ),
    _row("Reports: finance", "reports.finance", "V", "— (setting)", "V", "— (setting)"),
    _row("Reports: cost and profit", "reports.cost_profit", "V", "—", "V", "—"),
    _row("Admin: Users, Roles, Settings", ("admin.users", "admin.roles", "admin.settings"), "A V E", "—", "—", "—"),
    _row("Admin: Audit Log", "admin.audit_log", "V", "—", "V", "—"),
)

ALL_KEYS: tuple[str, ...] = tuple(k for r in PRD_TABLE for k in r.keys)

# Flags are not columns of the table (PERM-07, PERM-09, FIN-55): which built-in roles hold each one
_FLAG_ROLES = {
    "override_credit_limit": ("owner",),
    "view_costs_profit": ("owner", "accountant"),
    "view_salaries": ("owner", "accountant"),
    "approve_large_expense": ("owner",),
    "lock_month": ("owner",),
}


@dataclass(frozen=True)
class Permissions:
    """What one signed-in user may do."""

    grants: frozenset[tuple[str, str]] = frozenset()  # (key, action)
    flags: frozenset[str] = frozenset()

    @classmethod
    def of(cls, grants: Iterable[tuple[str, str]], flags: Iterable[str] = ()) -> Permissions:
        return cls(frozenset(grants), frozenset(flags))

    def can(self, key: str, action: str = "view") -> bool:
        if key not in ALL_KEYS or action not in ACTIONS:
            raise ValueError(f"unknown permission {key}:{action}")
        return (key, action) in self.grants

    def require(self, key: str, action: str, message: str = "") -> None:
        if not self.can(key, action):
            raise PermissionDenied(message or f"Your role cannot {action} here")

    def has_flag(self, flag: str) -> bool:
        if flag not in FLAGS:
            raise ValueError(f"unknown flag {flag}")
        return flag in self.flags


NOTHING = Permissions()


def cell_actions(cell: str) -> frozenset[str]:
    """The actions a table cell grants by default; a "(setting)" cell grants none until switched on."""
    if "(setting)" in cell:
        return frozenset()
    letters = cell.split("(")[0].replace(",", " ").split()
    return frozenset(_LETTERS[x] for x in letters if x in _LETTERS)


def is_setting_cell(role: str, key: str) -> bool:
    return any("(setting)" in r.cells[ROLES.index(role)] for r in PRD_TABLE if key in r.keys)


def builtin(role: str) -> Permissions:
    column = ROLES.index(role)
    return Permissions.of(
        ((key, action) for r in PRD_TABLE for key in r.keys for action in cell_actions(r.cells[column])),
        (flag for flag, roles in _FLAG_ROLES.items() if role in roles),
    )
