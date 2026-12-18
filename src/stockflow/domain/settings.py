"""Every setting, its PRD default and what it accepts (PRD Part 12 §9.4, BR-14).

Values are JSON. Decimals are text so that nothing is ever read as a float. The server seeds the same defaults and
repeats the checks (supabase/migrations/20270102000000_settings.sql); a test keeps the defaults identical. A new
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
}

DEFAULTS: dict[str, Any] = {
    "factory_name": "",
    "factory_address": "",
    "factory_ntn": "",
    "factory_logo": "",  # the attachment path, filled by the Settings screen (P12-01)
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
    "manager_edit_own_same_day": False,
    "overhead_sharing": "meters",
    "number_prefixes": PREFIXES,
    "offline_login_days": 3,  # EQ-06
    "pc_duties_mode": "offline",  # off, offline, always (SYNC-23)
    "pc_duties": {},  # document type -> the PC code that enters it
    "bana_wastage_posting": "beam_finished",  # PD-06: entry, doffing or beam_finished
    "day_start_hour": 6,  # EQ-10: before this hour a new entry is dated yesterday; 0 = calendar date
    "paid_now_needs_payment_permission": True,  # PD-07
    "supplier_limit_warn_at_pct": "",  # PD-13: warn earlier than the limit; blank = only over it
    "gsm_alert_pct": "5",  # PRD §2.6
    "label_width_mm": "50",  # PD-23
    "label_height_mm": "30",
    "over_limit_action": "warn",  # OQ-06: the value a new party starts with
    "loom_rpm_defaults": {"Normal Power Loom": "144", "Automatic Loom": "144"},  # BR-84; none given for Air Jet
    # PD-39: keys removed from documents sent to a role without view_costs_profit (PERM-E3); the Owner may edit the list
    "cost_fields": [
        "rate",
        "rate_per_lb",
        "rate_per_10",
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
    ],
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


def _prefixes(key: str, value: Any) -> dict[str, str]:
    if not isinstance(value, dict) or set(value) != set(PREFIXES):
        raise ValidationError(key, "every document type needs a prefix")
    if not all(isinstance(p, str) and _PREFIX.fullmatch(p) for p in value.values()):
        raise ValidationError(key, "a prefix is capital letters ending in '-', at most 12 characters")
    if len(set(value.values())) != len(value):
        raise ValidationError(key, "two documents cannot share a prefix")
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


_FIELD_NAME = re.compile(r"[a-z][a-z0-9_]{0,40}")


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
    "large_expense_approval_above": _number,
    "manager_edit_own_same_day": _yes_no,
    "overhead_sharing": _one_of("meters", "picks"),
    "number_prefixes": _prefixes,
    "offline_login_days": _whole(0, 365),
    "pc_duties_mode": _one_of("off", "offline", "always"),
    "pc_duties": _duties,
    "over_limit_action": _one_of("warn", "block"),
    "bana_wastage_posting": _one_of("entry", "doffing", "beam_finished"),
    "day_start_hour": _whole(0, 23),
    "paid_now_needs_payment_permission": _yes_no,
    "supplier_limit_warn_at_pct": lambda k, v: "" if v == "" else _number(k, v, top=100, above_zero=True),
    "gsm_alert_pct": _percent,
    "label_width_mm": lambda k, v: _number(k, v, top=300, above_zero=True),
    "label_height_mm": lambda k, v: _number(k, v, top=300, above_zero=True),
    "loom_rpm_defaults": _rpms,
    "cost_fields": _cost_fields,
}
_DECIMALS = {k for k, v in DEFAULTS.items() if isinstance(v, str) and _NUMBER.fullmatch(v)}


def check(key: str, value: Any) -> Any:
    """The value as it is stored, or ValidationError."""
    if key not in _CHECKS:
        raise ValidationError(key, "no such setting")
    return _CHECKS[key](key, value)


def typed(key: str, stored: Any) -> Any:
    return Decimal(stored) if key in _DECIMALS else stored
