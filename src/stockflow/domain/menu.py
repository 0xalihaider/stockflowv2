"""PRD v3 Part 3 §3.1 menu tree. The keys are permanent: permissions and saved roles refer to them."""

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


def _subs(module: str, *subs: tuple[str, str]) -> tuple[SubMenu, ...]:
    return tuple(SubMenu(f"{module}.{sub}", text) for sub, text in subs)


def _module(key: str, label: str, *subs: tuple[str, str]) -> Module:
    return Module(key, label, _subs(key, *subs))


MENU: tuple[Module, ...] = (
    _module("dashboard", "Dashboard"),
    _module(
        "operations",
        "Operations",
        ("bora_entry", "Bora Entry"),
        ("purchase_return", "Yarn Purchase Return"),
        ("sizing_input", "Sizing Input"),
        ("sizing_output", "Sizing Output"),
        ("direct_beam_receipt", "Direct Beam Receipt"),
        ("beam_loading", "Beam Loading"),
        ("daily_production", "Daily Production"),
        ("doffing", "Doffing"),
        ("loom_status", "Loom Status Board"),
        ("job_work_orders", "Job Work Orders"),
    ),
    _module(
        "processing",
        "Processing",
        ("process_issue", "Send for Processing"),
        ("process_receipt", "Receive from Processing"),
        ("inhouse_packing", "In-house Packing"),
        ("unpack", "Unpack / Re-process"),
        ("processor_stock", "Stock at Processors and Reconciliation"),
    ),
    _module(
        "inventory",
        "Inventory",
        ("stock_summary", "Stock Summary"),
        ("yarn_stock", "Yarn Stock"),
        ("beam_stock", "Beam Stock"),
        ("grey_cloth_stock", "Cloth Stock"),
        ("waste", "Waste Stock and Waste Disposal"),
        ("than_tools", "Than Tools"),
        ("yarn_use_change", "Yarn Use Change"),
        ("stock_adjustment", "Stock Adjustment"),
        ("opening_stock", "Opening Stock"),
        ("movement_history", "Stock Movement History"),
    ),
    _module(
        "sales",
        "Sales",
        ("invoice", "Sales Invoice"),
        ("dispatch_gatepass", "Dispatch Gatepass"),
        ("gatepass_register", "Gatepass Register"),
        ("return", "Sales Return"),
        ("job_work_delivery", "Job Work Delivery and Conversion Bill"),
        ("other_sales", "Other Sales"),
    ),
    _module(
        "finance",
        "Finance",
        ("payables", "Payables"),
        ("payment_invoices", "Payment Invoices"),
        ("payment_approval", "Payment Approval"),
        ("make_payment", "Make Payment"),
        ("receivables", "Receivables"),
        ("receive_payment", "Receive Payment"),
        ("party_ledger", "Party Ledger"),
        ("cheque_register", "Cheque Register"),
        ("cash_bank_book", "Cash and Bank Book"),
        ("daily_expenses", "Daily Expenses"),
        ("cost_sheet", "Monthly Cost Sheet"),
    ),
    Module(
        "payroll",
        "Workers and Payroll",
        (
            # v3 moved Employees here from Masters; the key is permanent, so it keeps its old prefix
            SubMenu("masters.employees", "Employees"),
            *_subs(
                "payroll",
                ("rate_card", "Contract Rate Card"),
                ("attendance", "Attendance"),
                ("earnings", "Contract Earnings"),
                ("advances", "Advances and Loans"),
                ("salary_sheet", "Salary Sheet"),
                ("contract_sheet", "Contract Pay Sheet"),
                ("pay_worker", "Pay Worker"),
                ("worker_ledger", "Worker Ledger"),
            ),
        ),
    ),
    _module(
        "masters",
        "Masters",
        ("parties", "Parties"),
        ("qualities", "Quality Master"),
        ("looms", "Looms"),
        ("process_types", "Process Types and Designs"),
        ("expense_heads", "Expense Heads"),
        ("accounts", "Cash and Bank Accounts"),
        ("lists", "Lists"),
    ),
    _module(
        "reports",
        "Reports",
        ("production", "Production"),
        ("stock", "Stock"),
        ("wastage", "Wastage"),
        ("processing", "Processing"),
        ("finance", "Finance"),
        ("payroll", "Payroll"),
        ("cost_profit", "Cost and Profit"),
    ),
    _module(
        "admin",
        "Admin",
        ("users", "Users"),
        ("roles", "Roles and Permissions"),
        ("field_visibility", "Field Visibility"),
        ("feature_control", "Feature Control"),
        ("field_help", "Field Help"),
        ("audit_log", "Audit Log"),
        ("integrity_check", "Integrity Check"),
        ("settings", "Settings"),
    ),
)
