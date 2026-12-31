"""Every setting, its PRD default and what it accepts (PRD Part 14 §10.8, BR-14).

Values are JSON. Decimals are text so that nothing is ever read as a float. The server seeds the same defaults and
repeats the checks (private.setting_ok, newest in supabase/migrations/20270139000000_audit_v3.sql); a test keeps
the defaults identical. A new
setting needs an entry here and a new server migration.
"""

from __future__ import annotations

import re
from collections.abc import Callable
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError

_NUMBER = re.compile(r"[0-9]+(\.[0-9]+)?")
_PREFIX = re.compile(r"[A-Z][A-Z0-9-]{0,10}-")
DEVICE_CODE = "[A-Z][A-Z0-9]{0,3}"  # starts with a letter so it never looks like a year or a number

PREFIXES = {
    "bora_entry": "BE-",
    "sizing_input": "SI-",
    "sizing_output": "SO-",
    "beam_loading": "BL-",
    "production": "PR-",
    "than": "TH-",
    "sales_invoice": "SA-",
    "sales_return": "SR-",
    "job_work_order": "JW-",
    "job_work_delivery": "JD-",
    "purchase_bill": "PB-",
    "payment": "PAY-",
    "receipt": "RCV-",
    "expense": "EX-",
    "salary_sheet": "SAL-",
    "wage_sheet": "WG-",
    "advance": "ADV-",
    "gatepass_in": "GP-IN-",
    "gatepass_out": "GP-OUT-",
    "waste_sale": "WS-",  # PD-31: used in the field tables, missing from the §9.4 list
    "stock_adjustment": "ADJ-",  # PD-31
    # PRD v3 Part 14 §10.8
    "yarn_return": "YR-",
    "direct_beam": "DB-",
    "process_issue": "PI-",
    "process_receipt": "PR-P-",
    "packing": "IP-",
    "dispatch_gatepass": "GP-",
    "other_sale": "OS-",
    "waste_disposal": "WD-",
    "contract_sheet": "CPS-",
    "pay_worker": "PW-",
    # used in PRD v3 but missing from the §10.8 list (PD-50); the Owner may change them
    "rate_card": "RC-",
    "printed_lot": "PL-",
    "packed_lot": "PK-",
    "beam_transfer": "BT-",
    "loom_status": "LS-",
    "bana_issue": "BI-",
    "yarn_use_change": "YU-",
    "than_tool": "TT-",
    "repack": "UR-",
    "client_yarn_return": "CYR-",
    "earning_adjustment": "EA-",
    "debit_note": "DN-",
    "account_transfer": "AT-",
    "cash_closing": "DCC-",
    "final_settlement": "FS-",
    "cheque_status": "CS-",
    "ledger_entry": "LE-",
    "month_lock": "ML-",
    "opening_stock": "OPN-",
}
# PRD v3 drops these series (ADR-0004 §3). Their saved numbers stay valid, so their prefixes are fixed.
RETIRED = ("wage_sheet", "gatepass_in", "gatepass_out", "waste_sale")

DEFAULTS: dict[str, Any] = {
    "factory_name": "",
    "factory_address": "",
    "factory_ntn": "",
    "factory_logo": "",  # a small PNG as a data: URL, set on the Settings screen (P12-01)
    "weight_per_bag_lbs": "100",
    "tana_crimp_pct": "8",
    "bana_crimp_pct": "5",
    "wastage_pct": "3",
    "sizing_wastage_alert_pct": "3",
    "bana_wastage_alert_pct": "5",
    "shifts": [{"name": "Morning", "hours": "12"}, {"name": "Night", "hours": "12"}],
    "efficiency_targets": {},  # loom type -> percent, set by the Owner
    "pick_rate_unit": "meter",
    "working_days_per_month": 30,
    "overdue_block_days": 60,
    "large_expense_approval_above": "50000",
    "large_expense_action": "approve",  # PD-17: or "warn" (warn only, no approval)
    "unsold_stock_days": 30,  # Dashboard: Unsold Stock
    "dashboard_pending_exits": False,  # PD-57: the Pending Exits card
    "cost_include_beam_day": True,  # PD-71: per-beam and per-day earnings in the Cost Sheet
    "manager_edit_own_same_day": False,
    "opening_stock_closed": False,  # PD-79: the Owner closes it by hand; a locked month closes it too
    "overhead_sharing": "meters",
    "number_prefixes": PREFIXES,
    "offline_login_days": 3,  # EQ-06
    "pc_duties_mode": "offline",  # off, offline, always (SYNC-23)
    "pc_duties": {},  # document type -> the PC code that enters it
    "bana_wastage_posting": "beam_finished",  # PD-06: entry, doffing or beam_finished
    "reused_yarn_cost": "source_lot",  # PD-74: cost per lb of a BE-yarn lot; or zero
    "day_start_hour": 6,  # EQ-10: before this hour a new entry is dated yesterday; 0 = calendar date
    "paid_now_needs_payment_permission": True,  # PD-07
    "supplier_limit_warn_at_pct": "",  # PD-13: warn earlier than the limit; blank = only over it
    "gsm_alert_pct": "5",  # PRD §2.6
    "beam_pickup_alert_pct": "20",  # a sized beam this much heavier than its yarn is asked about
    "beam_unwoven_alert_pct": "5",  # Beam Finished with this much of the beam unwoven is asked about
    "pick_counter_tolerance_pct": "1",  # typed meters against the pick counter
    "doffing_over_length_pct": "3",  # CC-16: above the beam's cloth left
    "label_width_mm": "50",  # PD-23
    "label_height_mm": "30",
    "over_limit_action": "warn",  # OQ-06: the value a new party starts with
    "offline_over_limit": "follow_party",  # EQ-05: or "block"
    "sales_tax_pct": "0",  # OQ-08: 0 = no sales tax
    "return_charged_to_weaver": False,  # FIN-73, OQ-19
    "loom_rpm_defaults": {"Normal Power Loom": "144", "Automatic Loom": "144"},  # BR-84; none given for Air Jet
    # PD-39: keys removed from documents sent to a role without view_costs_profit (PERM-E3); the Owner may edit the list
    "cost_fields": [
        "claim_amount",
        "claim_expected",
        "rate",
        "rate_per_lb",
        "rate_per_10",
        "cost_per_lb",
        "amount",
        "bill_total",
        "paid_now",
        "received_now",
        "expected_bill",
        "bill",
        "cost",
        "than_cost",
        "beam_cost",
        "value",
        "conversion_amount",
        "cost_sent",
        "cost_per_unit",
        "cost_per_meter",
        "cloth_cost",
        "charge",
        "issue_cost_per_unit",
        "issue_cost_per_meter",
        "material_cost",
    ],
    # PRD v3 Part 14 §10.8
    "weight_tolerance_pct": "1",
    "sizing_open_alert_days": 15,
    "earning_split_method": "shift_meters",
    "earning_event": "doffing",  # OQ-11
    "minimum_wage_monthly": "40000",
    "advance_approval_above": "20000",
    # days a mark counts towards Days Present on the Salary Sheet (FIN-71); the PRD gives no weights
    "attendance_day_values": {"Present": "1", "Absent": "0", "Leave": "0", "Half day": "0.5", "Holiday": "1"},
    "advance_limit_per_worker": "50000",
    "overtime_rate_factor": "1.0",
    "processing_alert_days": 15,
    "over_receipt_allowance_pct": "3",
    "processing_bill_per": "issue",
    "awaiting_dispatch_alert_days": 3,
    "rounding": {"money": 2, "lbs": 2, "meters": 1, "pieces": 0},  # decimal places at display and final totals
    "label_language": "en",  # OQ-18
    "help_order": "en_first",
    "log_sensitive_views": True,  # "viewed by" on salary sheets and the cost sheet (§4.1)
    "min_bag_stock": {},  # client, 30 Dec 2026: {yarn type code: bags}; set on Yarn Stock > Minimum Bags
}


def _number(key: str, value: object, top: int | None = None, above_zero: bool = False) -> str:
    text = str(value).strip() if isinstance(value, str | int | Decimal) and not isinstance(value, bool) else ""
    if not _NUMBER.fullmatch(text) or (above_zero and Decimal(text) == 0) or (top is not None and Decimal(text) > top):
        limit = f" up to {top}" if top is not None else ""
        raise ValidationError(key, f"enter a {'number above 0' if above_zero else 'number, 0 or more'}{limit}")
    return text


def _whole(low: int, high: int) -> Callable[[str, Any], int]:
    def check(key: str, value: Any) -> int:
        if type(value) is not int or not low <= value <= high:
            raise ValidationError(key, f"enter a whole number from {low} to {high}")
        return value

    return check


def _one_of(*choices: str) -> Callable[[str, Any], str]:
    def check(key: str, value: Any) -> str:
        if value not in choices:
            raise ValidationError(key, f"must be one of {choices}")
        return str(value)

    return check


def _text(key: str, value: Any) -> str:
    if not isinstance(value, str):
        raise ValidationError(key, "must be text")
    return value.strip()


def _yes_no(key: str, value: Any) -> bool:
    if type(value) is not bool:
        raise ValidationError(key, "must be on or off")
    return value


def _percent(key: str, value: Any) -> str:
    return _number(key, value, top=100)


def _shifts(key: str, value: Any) -> list[dict[str, str]]:
    if not isinstance(value, list) or not value:
        raise ValidationError(key, "at least one shift is needed")
    shifts = []
    for shift in value:
        if not isinstance(shift, dict) or set(shift) != {"name", "hours"} or not str(shift["name"]).strip():
            raise ValidationError(key, "every shift needs a name and hours")
        hours = _number(key, shift["hours"], top=24, above_zero=True)
        shifts.append({"name": str(shift["name"]).strip(), "hours": hours})
    if len({s["name"] for s in shifts}) != len(shifts):
        raise ValidationError(key, "shift names must differ")
    return shifts


def _targets(key: str, value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or not all(str(name).strip() for name in value):
        raise ValidationError(key, "give a percentage for each loom type")
    return {str(name): _percent(key, target) for name, target in value.items()}


def _min_bags(key: str, value: Any) -> dict[str, int]:
    """{yarn type code: whole bags}; a type that is left out has no limit."""
    if not isinstance(value, dict) or not all(str(code).strip() for code in value):
        raise ValidationError(key, "give a number of bags for each yarn type")
    whole = _whole(0, 1_000_000)
    return {str(code): whole(key, bags) for code, bags in value.items()}


def series_stem(prefixes: dict[str, str], doc_type: str, code: str) -> str:
    """The text before the digits. Refused when a PC code makes it another series' prefix (PD-49)."""
    stem = prefixes[doc_type] + (f"{code}-" if code else "")
    if code and stem in prefixes.values():
        raise ValidationError("device_code", f"code {code} would give numbers that start {stem}, like another series")
    return stem


def _prefixes(key: str, value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or set(value) != set(PREFIXES):
        raise ValidationError(key, "every document type needs a prefix")
    if not all(isinstance(p, str) and _PREFIX.fullmatch(p) for p in value.values()):
        raise ValidationError(key, "a prefix is capital letters ending in '-', at most 12 characters")
    if len(set(value.values())) != len(value):
        raise ValidationError(key, "two documents cannot share a prefix")
    if any(value[kind] != PREFIXES[kind] for kind in RETIRED):
        raise ValidationError(key, "the prefix of a retired series cannot be changed")
    return dict(value)


def _duties(key: str, value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or set(value) - set(PREFIXES):
        raise ValidationError(key, "choose a PC for a kind of document")
    if not all(isinstance(code, str) and re.fullmatch(DEVICE_CODE, code) for code in value.values()):
        raise ValidationError(key, "a PC code is 1 to 4 letters or digits, starting with a letter")
    return dict(value)


def _rpms(key: str, value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or not all(str(name).strip() for name in value):
        raise ValidationError(key, "give a speed for each loom type")
    return {str(name): _number(key, rpm, top=2000, above_zero=True) for name, rpm in value.items()}


def _day_values(key: str, value: Any) -> dict[str, str]:
    marks = DEFAULTS["attendance_day_values"]
    if not isinstance(value, dict) or set(value) != set(marks):
        raise ValidationError(key, f"give the days counted for {', '.join(marks)}")
    return {str(name): _number(key, days, top=1) for name, days in value.items()}


_FIELD_NAME = re.compile(r"[a-z][a-z0-9_]{0,40}")


def _rounding(key: str, value: Any) -> dict[str, int]:
    places = DEFAULTS["rounding"]
    if not isinstance(value, dict) or set(value) != set(places):
        raise ValidationError(key, f"give the decimal places for {', '.join(places)}")
    return {name: _whole(0, 6)(key, value[name]) for name in places}


def _cost_fields(key: str, value: Any) -> list[str]:
    if not isinstance(value, list) or not all(isinstance(v, str) and _FIELD_NAME.fullmatch(v) for v in value):
        raise ValidationError(key, "give field names in lower case, such as rate_per_lb")
    if len(set(value)) != len(value):
        raise ValidationError(key, "a field name is listed twice")
    return list(value)


_CHECKS: dict[str, Callable[[str, Any], Any]] = {
    "factory_name": _text,
    "factory_address": _text,
    "factory_ntn": _text,
    "factory_logo": _text,
    "weight_per_bag_lbs": lambda k, v: _number(k, v, above_zero=True),
    "tana_crimp_pct": _percent,
    "bana_crimp_pct": _percent,
    "wastage_pct": _percent,
    "sizing_wastage_alert_pct": _percent,
    "bana_wastage_alert_pct": _percent,
    "shifts": _shifts,
    "efficiency_targets": _targets,
    "pick_rate_unit": _one_of("meter", "yard"),
    "working_days_per_month": _whole(1, 31),
    "overdue_block_days": _whole(0, 3650),
    "offline_over_limit": _one_of("follow_party", "block"),
    "sales_tax_pct": _percent,
    "return_charged_to_weaver": _yes_no,
    "large_expense_approval_above": _number,
    "large_expense_action": _one_of("approve", "warn"),
    "cost_include_beam_day": _yes_no,
    "unsold_stock_days": _whole(1, 3650),
    "dashboard_pending_exits": _yes_no,
    "manager_edit_own_same_day": _yes_no,
    "overhead_sharing": _one_of("meters", "picks"),
    "number_prefixes": _prefixes,
    "offline_login_days": _whole(0, 365),
    "pc_duties_mode": _one_of("off", "offline", "always"),
    "pc_duties": _duties,
    "over_limit_action": _one_of("warn", "block"),
    "bana_wastage_posting": _one_of("entry", "doffing", "beam_finished"),
    "reused_yarn_cost": _one_of("source_lot", "zero"),
    "day_start_hour": _whole(0, 23),
    "paid_now_needs_payment_permission": _yes_no,
    "supplier_limit_warn_at_pct": lambda k, v: "" if v == "" else _number(k, v, top=100, above_zero=True),
    "gsm_alert_pct": _percent,
    "beam_pickup_alert_pct": _percent,
    "beam_unwoven_alert_pct": _percent,
    "pick_counter_tolerance_pct": _percent,
    "doffing_over_length_pct": _percent,
    "label_width_mm": lambda k, v: _number(k, v, top=300, above_zero=True),
    "label_height_mm": lambda k, v: _number(k, v, top=300, above_zero=True),
    "loom_rpm_defaults": _rpms,
    "cost_fields": _cost_fields,
    "weight_tolerance_pct": _percent,
    "sizing_open_alert_days": _whole(0, 3650),
    "earning_split_method": _one_of("shift_meters", "equal", "manual"),
    "earning_event": _one_of("doffing", "production"),
    "minimum_wage_monthly": _number,
    "advance_approval_above": _number,
    "attendance_day_values": _day_values,
    "advance_limit_per_worker": _number,
    "overtime_rate_factor": lambda k, v: _number(k, v, above_zero=True),
    "processing_alert_days": _whole(0, 3650),
    "over_receipt_allowance_pct": _percent,
    "processing_bill_per": _one_of("issue", "receipt"),
    "awaiting_dispatch_alert_days": _whole(0, 3650),
    "rounding": _rounding,
    "label_language": _one_of("en", "ur", "both"),
    "help_order": _one_of("en_first", "ur_first"),
    "log_sensitive_views": _yes_no,
    "opening_stock_closed": _yes_no,
    "min_bag_stock": _min_bags,
}
_DECIMALS = {k for k, v in DEFAULTS.items() if isinstance(v, str) and _NUMBER.fullmatch(v)}


def check(key: str, value: Any) -> Any:
    """The value as it is stored, or ValidationError."""
    if key not in _CHECKS:
        raise ValidationError(key, "no such setting")
    return _CHECKS[key](key, value)


def typed(key: str, stored: Any) -> Any:
    return Decimal(stored) if key in _DECIMALS else stored
