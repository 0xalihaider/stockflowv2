"""PRD v2 Part 3 §3.1 menu tree. The keys are permanent: permissions and saved roles refer to them."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class SubMenu:
    key: str  # "<module>.<sub menu>"
    label: str


@dataclass(frozen=True)
class Module:
    key: str
    label: str
    subs: tuple[SubMenu, ...]


def _module(key: str, label: str, *subs: tuple[str, str]) -> Module:
    return Module(key, label, tuple(SubMenu(f"{key}.{sub}", text) for sub, text in subs))


MENU: tuple[Module, ...] = (
    _module("dashboard", "Dashboard"),
    _module(
        "operations",
        "Operations",
        ("bora_entry", "Bora Entry"),
        ("sizing_input", "Sizing Input"),
        ("sizing_output", "Sizing Output"),
        ("beam_loading", "Beam Loading"),
        ("daily_production", "Daily Production"),
        ("doffing", "Doffing"),
        ("loom_status", "Loom Status Board"),
        ("job_work_orders", "Job Work Orders"),
    ),
    _module(
        "inventory",
        "Inventory",
        ("stock_summary", "Stock Summary"),
        ("yarn_stock", "Yarn Stock"),
        ("beam_stock", "Beam Stock"),
        ("grey_cloth_stock", "Grey Cloth Stock"),
        ("waste", "Waste Stock and Waste Sale"),
        ("stock_adjustment", "Stock Adjustment"),
        ("movement_history", "Stock Movement History"),
    ),
    _module(
        "sales",
        "Sales",
        ("invoice", "Sales Invoice"),
        ("return", "Sales Return"),
        ("job_work_delivery", "Job Work Delivery and Conversion Bill"),
    ),
    _module(
        "finance",
        "Finance",
        ("payables", "Payables"),
        ("make_payment", "Make Payment"),
        ("receivables", "Receivables"),
        ("receive_payment", "Receive Payment"),
        ("party_ledger", "Party Ledger"),
        ("cheque_register", "Cheque Register"),
        ("cash_bank_book", "Cash and Bank Book"),
        ("daily_expenses", "Daily Expenses"),
        ("staff_salaries", "Staff Salaries"),
        ("weaver_wages", "Weaver Wages"),
        ("advances", "Advances"),
        ("cost_sheet", "Monthly Cost Sheet"),
    ),
    _module(
        "gate",
        "Gate",
        ("inward", "Gatepass Inward"),
        ("outward", "Gatepass Outward"),
        ("register", "Gatepass Register"),
    ),
    _module(
        "masters",
        "Masters",
        ("parties", "Parties"),
        ("qualities", "Quality Master"),
        ("looms", "Looms"),
        ("employees", "Employees"),
        ("expense_heads", "Expense Heads"),
        ("accounts", "Cash and Bank Accounts"),
    ),
    _module(
        "reports",
        "Reports",
        ("production", "Production"),
        ("stock", "Stock"),
        ("wastage", "Wastage"),
        ("finance", "Finance"),
        ("cost_profit", "Cost and Profit"),
    ),
    _module(
        "admin",
        "Admin",
        ("users", "Users"),
        ("roles", "Roles and Permissions"),
        ("audit_log", "Audit Log"),
        ("settings", "Settings"),
    ),
)
