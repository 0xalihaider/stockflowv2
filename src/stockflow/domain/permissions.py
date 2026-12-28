"""Roles and permissions (PRD v3 Part 14 §10.2, PERM-01..19). Pure data; the database re-checks (PERM-02).

PRD_TABLE is the PRD table cell for cell; AS_V2_TABLE holds the rows v3 leaves "as v2" and UNCOVERED_TABLE the
pages no row covers, which are Owner only (PERMISSIONS_REFERENCE §3, PD-51). The built-in roles are read from these
tables, never typed twice.
"(setting)" cells start Off and are switched on by the Owner (PERM-12, OQ-04, OQ-05).
"""

from __future__ import annotations

from collections.abc import Iterable
from dataclasses import dataclass

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.menu import MENU

ROLES = ("owner", "manager", "accountant", "viewer")
ACTIONS = ("view", "add", "edit", "cancel")
FLAGS = (
    "override_credit_limit",
    "view_costs_profit",
    "view_salaries",
    "approve_large_expense",
    "lock_month",
    "approve_advance",
    "manage_features",
    "manage_fields",
    "edit_field_help",
)
_LETTERS = {"V": "view", "A": "add", "E": "edit", "C": "cancel"}

# permissions that are not a page of their own
EXTRA_KEYS = {
    "dashboard.money_cards": "Dashboard: money cards",
    "dashboard.cost_cards": "Dashboard: cost, salary, worker cards",
    "finance.manual_ledger": "Manual ledger entry",
    "masters.credit_limits": "Credit limits",
}


@dataclass(frozen=True)
class TableRow:
    label: str
    keys: tuple[str, ...]
    cells: tuple[str, str, str, str]  # Owner, Manager, Accountant, Viewer


def _menu_keys(module: str) -> tuple[str, ...]:
    return tuple(s.key for m in MENU if m.key == module for s in m.subs)


def _keys(module: str, *names: str) -> tuple[str, ...]:
    return tuple(f"{module}.{n}" for n in names)


def _row(label: str, keys: str | tuple[str, ...], *cells: str) -> TableRow:
    owner, manager, accountant, viewer = cells
    return TableRow(label, (keys,) if isinstance(keys, str) else keys, (owner, manager, accountant, viewer))


_PAY = _keys("payroll", "earnings", "advances", "salary_sheet", "contract_sheet", "pay_worker", "worker_ledger")
_BOOK_VIEWS = _keys("finance", "payables", "receivables", "party_ledger")

PRD_TABLE: tuple[TableRow, ...] = (
    _row("Dashboard: operations cards", "dashboard", "V", "V", "V", "V"),
    _row("Dashboard: money cards", "dashboard.money_cards", "V", "V (setting)", "V", "V (setting)"),
    _row("Dashboard: cost, salary, worker cards", "dashboard.cost_cards", "V", "—", "V", "—"),
    _row("Operations: all sub-menus", _menu_keys("operations"), "A V E C", "A V", "V", "V"),
    _row("Processing: all sub-menus", _menu_keys("processing"), "A V E C", "A V", "V", "V"),
    _row(
        "Inventory: views",
        _keys("inventory", "stock_summary", "yarn_stock", "beam_stock", "grey_cloth_stock", "movement_history"),
        *("V", "V", "V", "V"),
    ),
    _row(
        "Inventory: Than Tools, Yarn Use Change",
        _keys("inventory", "than_tools", "yarn_use_change"),
        *("A V E C", "A V", "V", "—"),
    ),
    _row(
        "Inventory: Stock Adjustment, Opening Stock",
        _keys("inventory", "stock_adjustment", "opening_stock"),
        *("A V E C", "—", "V", "—"),
    ),
    _row("Inventory: Waste Disposal", "inventory.waste", "A V E C", "A V", "A V E", "V"),
    _row(
        "Sales: Invoice, Return, Job Work Delivery, Other Sales",
        _keys("sales", "invoice", "return", "job_work_delivery", "other_sales"),
        *("A V E C", "A V", "V", "V"),
    ),
    _row("Sales: Dispatch Gatepass", "sales.dispatch_gatepass", "A V E C", "A V", "V", "V"),
    _row("Sales: override credit limit", (), "Yes", "No", "No", "No"),
    _row("Finance: Payables, Receivables, Ledger (view)", _BOOK_VIEWS, "V", "V (setting)", "V", "V (setting)"),
    _row(
        "Finance: Make / Receive Payment",
        _keys("finance", "make_payment", "receive_payment"),
        *("A V E C", "A V (setting)", "A V E", "—"),
    ),
    # its pages are granted by AS_V2_TABLE
    _row("Finance: Cheques, Cash and Bank, Expenses, Cost Sheet, Manual ledger", (), *("as v2",) * 4),
    _row("Payroll: Employees (names, jobs, looms)", "masters.employees", "A V E", "V", "A V E", "—"),
    _row(
        "Payroll: pay rates, earnings, advances, sheets, Pay Worker, Worker Ledger",
        _PAY,
        *("A V E C", "— (setting)", "A V E", "—"),
    ),
    _row("Payroll: Contract Rate Card", "payroll.rate_card", "A V E", "—", "V", "—"),
    _row(
        "Masters: Parties, Qualities, Looms, Process Types, Designs",
        _keys("masters", "parties", "qualities", "looms", "process_types"),
        *("A V E", "A V", "V", "V"),
    ),
    _row("Masters: credit limits, rates", "masters.credit_limits", "E", "—", "—", "—"),
    _row(
        "Reports: production, stock, wastage, processing",
        _keys("reports", "production", "stock", "wastage", "processing"),
        *("V", "V", "V", "V"),
    ),
    _row("Reports: finance", "reports.finance", "V", "— (setting)", "V", "— (setting)"),
    _row("Reports: payroll, cost and profit", _keys("reports", "payroll", "cost_profit"), "V", "—", "V", "—"),
    _row(
        "Admin: Users, Roles, Field Visibility, Feature Control, Field Help, Settings",
        _keys("admin", "users", "roles", "field_visibility", "feature_control", "field_help", "settings"),
        *("A V E", "—", "—", "—"),
    ),
    _row("Admin: Audit Log, Integrity Check", _keys("admin", "audit_log", "integrity_check"), "V", "—", "V", "—"),
)

AS_V2_TABLE: tuple[TableRow, ...] = (
    _row("Finance: Cheque Register status", "finance.cheque_register", "A V E", "V", "A V E", "V"),
    _row("Finance: Payment Invoices", "finance.payment_invoices", "A V E C", "A V", "A V E", "—"),
    _row("Finance: Payment Approval", "finance.payment_approval", "V E", "—", "—", "—"),
    _row("Finance: Cash and Bank Book", "finance.cash_bank_book", "A V E C", "—", "A V E C", "—"),
    _row("Finance: Daily Expenses", "finance.daily_expenses", "A V E C", "A V", "A V E", "V"),
    _row("Finance: Monthly Cost Sheet", "finance.cost_sheet", "A V", "—", "V", "—"),
    _row("Finance: Purchase Bill", "finance.payables", "A V E C", "—", "A V E C", "—"),
    _row("Finance: Manual ledger entry", "finance.manual_ledger", "A V E C", "—", "A V", "—"),
    _row(
        "Masters: Expense Heads, Accounts (dropped from v3)",
        _keys("masters", "expense_heads", "accounts"),
        "A V E",
        "—",
        "A V E",
        "—",
    ),
)

UNCOVERED_TABLE: tuple[TableRow, ...] = (
    _row("Sales: Gatepass Register", "sales.gatepass_register", "V", "—", "—", "—"),
    _row("Payroll: Attendance", "payroll.attendance", "A V E C", "—", "—", "—"),
    _row("Masters: Lists", "masters.lists", "A V E", "—", "—", "—"),
)

TABLE = PRD_TABLE + AS_V2_TABLE + UNCOVERED_TABLE
ALL_KEYS: tuple[str, ...] = tuple(k for r in TABLE for k in r.keys)

# Flags are not columns of the table (PERM-07, PERM-09, FIN-55): which built-in roles hold each one
_FLAG_ROLES = {
    "override_credit_limit": ("owner",),
    "view_costs_profit": ("owner", "accountant"),
    "view_salaries": ("owner", "accountant"),
    "approve_large_expense": ("owner",),
    "lock_month": ("owner",),
    "approve_advance": ("owner",),
    "manage_features": ("owner",),
    "manage_fields": ("owner",),
    "edit_field_help": ("owner",),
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
    return any("(setting)" in r.cells[ROLES.index(role)] for r in TABLE if key in r.keys)


def builtin(role: str) -> Permissions:
    column = ROLES.index(role)
    return Permissions.of(
        ((key, action) for r in TABLE for key in r.keys for action in cell_actions(r.cells[column])),
        (flag for flag, roles in _FLAG_ROLES.items() if role in roles),
    )
