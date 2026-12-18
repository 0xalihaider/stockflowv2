"""PRD Part 14 formulas F-01 to F-35. Pure and exact: no database, no floats, no rounding (EQ-01: round to show).

Values come from masters and Settings (BR-14). Percentages here are results (2.6 = 2.6 %); crimp and wastage
arguments are fractions (8 % = "0.08"), as in the PRD formulas. Checked against the oracle in
.claude/skills/stockflow-domain-expert/scripts/formula_oracle.py (tests/test_formulas.py).
"""

from __future__ import annotations

from collections.abc import Iterable
from datetime import date, timedelta
from decimal import Decimal

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal

YARDS_PER_HANK = Decimal("840")
YARDS_PER_METER = Decimal("1.0936")
INCHES_PER_METER = Decimal("39.37")
INCHES_PER_YARD = Decimal("36")
GRAMS_PER_LB = Decimal("453.59")
METERS_PER_INCH = Decimal("0.0254")

Number = Decimal | int | str


def _d(value: Number) -> Decimal:
    return to_decimal(value)


def _over(value: Decimal, divisor: Decimal, what: str) -> Decimal:
    if divisor == 0:
        raise ValidationError(what, "cannot be zero")
    return value / divisor


def _total(values: Iterable[Number]) -> Decimal:
    return sum((_d(v) for v in values), Decimal(0))


# -- cloth recipe -----------------------------------------------------------
def total_ends(epi: Number, width_in: Number) -> Decimal:  # F-01
    return _d(epi) * _d(width_in)


def reed_width(width_in: Number, bana_crimp: Number) -> Decimal:  # F-02
    return _d(width_in) * (1 + _d(bana_crimp))


def tana_lbs_per_m(ends: Number, tana_crimp: Number, tana_count: Number) -> Decimal:  # F-03
    yarn = _d(ends) * YARDS_PER_METER * (1 + _d(tana_crimp))
    return _over(yarn, YARDS_PER_HANK * _d(tana_count), "tana_count")


def bana_lbs_per_m(ppi: Number, reed_width_in: Number, bana_count: Number) -> Decimal:  # F-04
    yards = _d(ppi) * INCHES_PER_METER * _d(reed_width_in) / INCHES_PER_YARD
    return _over(yards, YARDS_PER_HANK * _d(bana_count), "bana_count")


def yarn_for_order(tana_lbs_m: Number, bana_lbs_m: Number, meters: Number, wastage: Number) -> Decimal:  # F-05
    return (_d(tana_lbs_m) + _d(bana_lbs_m)) * _d(meters) * (1 + _d(wastage))


def gsm(tana_lbs_m: Number, bana_lbs_m: Number, width_in: Number) -> Decimal:  # F-06
    grams = (_d(tana_lbs_m) + _d(bana_lbs_m)) * GRAMS_PER_LB
    return _over(grams, _d(width_in) * METERS_PER_INCH, "width")


# -- sizing and beams -------------------------------------------------------
def yarn_in_beam(ends: Number, beam_length_m: Number, count: Number) -> Decimal:  # F-07
    yards = _d(ends) * _d(beam_length_m) * YARDS_PER_METER
    return _over(yards, YARDS_PER_HANK * _d(count), "count")


def sizing_wastage(sent: Number, in_beams: Number, returned: Number) -> tuple[Decimal, Decimal]:  # F-08
    """(lbs wasted, percent of what was sent)."""
    wasted = _d(sent) - _d(in_beams) - _d(returned)
    return wasted, _over(wasted, _d(sent), "sent") * 100


def size_pickup_pct(beam_weight: Number, yarn_in_beam_lbs: Number) -> Decimal:  # F-09
    yarn = _d(yarn_in_beam_lbs)
    return _over(_d(beam_weight) - yarn, yarn, "yarn_in_beam") * 100


def cloth_from_beam(beam_length_m: Number, tana_crimp: Number) -> Decimal:  # F-10
    return _over(_d(beam_length_m), 1 + _d(tana_crimp), "tana_crimp")


def expected_sizing_bill(rate: Number, basis: str, *, beams: Number, total_lbs: Number) -> Decimal:
    """OQ-01: the sizing unit charges per beam or per lb."""
    if basis not in ("beam", "lb"):
        raise ValidationError("basis", "must be 'beam' or 'lb'")
    return _d(rate) * _d(beams if basis == "beam" else total_lbs)


# -- bora entry -------------------------------------------------------------
def bora_total_lbs(bags: Number, lbs_per_bag: Number) -> Decimal:  # F-11
    return _d(bags) * _d(lbs_per_bag)


def bora_amount(total_lbs: Number, rate_per_10_lbs: Number) -> Decimal:  # F-12
    return _d(total_lbs) / 10 * _d(rate_per_10_lbs)


# -- production -------------------------------------------------------------
def _picks_per_meter(ppi: Number) -> Decimal:
    return _d(ppi) * INCHES_PER_METER


def meters_from_picks(picks: Number, ppi: Number) -> Decimal:  # F-13
    return _over(_d(picks), _picks_per_meter(ppi), "ppi")


def max_meters_per_hour(rpm: Number, ppi: Number) -> Decimal:  # F-14
    return _over(_d(rpm) * 60, _picks_per_meter(ppi), "ppi")


def efficiency_pct(meters: Number, rpm: Number, ppi: Number, shift_hours: Number) -> Decimal:  # F-15
    return _over(_d(meters), max_meters_per_hour(rpm, ppi) * _d(shift_hours), "shift_hours") * 100


def running_efficiency_pct(
    meters: Number, rpm: Number, ppi: Number, shift_minutes: Number, stop_minutes: Number
) -> Decimal:  # F-16
    running = _d(rpm) * (_d(shift_minutes) - _d(stop_minutes))
    return _over(_d(meters), _over(running, _picks_per_meter(ppi), "ppi"), "stop_minutes") * 100


def beam_meters_left(beam_length_m: Number, sum_meters: Number, tana_crimp: Number) -> Decimal:  # F-17
    return _d(beam_length_m) - _d(sum_meters) * (1 + _d(tana_crimp))


def bana_wastage_pct(issued: Number, meters: Number, bana_lbs_m: Number) -> Decimal:  # F-18
    return _over(_d(issued) - _d(meters) * _d(bana_lbs_m), _d(issued), "issued") * 100


def picks_for_pay(meters: Number, ppi: Number, unit: str = "meter") -> Decimal:  # F-19
    """`unit` is the pick_rate_unit setting (OQ-02)."""
    if unit not in ("meter", "yard"):
        raise ValidationError("pick_rate_unit", "must be 'meter' or 'yard'")
    return _d(meters) * (YARDS_PER_METER if unit == "yard" else 1) * _d(ppi)


# -- wages, job work, sales, finance ----------------------------------------
def weaver_wage(picks: Number, rate: Number) -> Decimal:  # F-20
    return _d(picks) * _d(rate)


def conversion_bill(meters: Number, ppi: Number, rate: Number) -> Decimal:  # F-21
    return _d(meters) * _d(ppi) * _d(rate)


def invoice_total(meters: Number, rate: Number, discount: Number = 0, freight: Number = 0) -> tuple[Decimal, Decimal]:
    """F-22: (amount, invoice total)."""
    amount = _d(meters) * _d(rate)
    return amount, amount - _d(discount) + _d(freight)


def due_date(bill_date: date, credit_days: int) -> date:  # F-23
    return bill_date + timedelta(days=int(credit_days))


def bill_balance(total: Number, allocations: Iterable[Number]) -> Decimal:  # F-24
    return _d(total) - _total(allocations)


def party_balance(debits: Iterable[Number], credits: Iterable[Number]) -> Decimal:  # F-25
    return _total(debits) - _total(credits)


def available_credit(limit: Number, balance: Number) -> Decimal:  # F-26
    return _d(limit) - _d(balance)


def credit_check(balance: Number, total: Number, received_now: Number, limit: Number) -> tuple[bool, Decimal]:
    """F-27: (within the limit, balance after this invoice)."""
    after = _d(balance) + _d(total) - _d(received_now)
    return after <= _d(limit), after


def advance(payment: Number, allocations: Iterable[Number]) -> Decimal:  # F-28
    return _d(payment) - _total(allocations)


def account_balance(opening: Number, ins: Iterable[Number], outs: Iterable[Number]) -> Decimal:  # F-29
    return _d(opening) + _total(ins) - _total(outs)


# -- salaries ---------------------------------------------------------------
def earned_salary(monthly: Number, days_present: Number, working_days: Number) -> Decimal:  # F-30
    return _over(_d(monthly) * _d(days_present), _d(working_days), "working_days")


def net_salary(
    earned: Number, overtime: Number, bonus: Number, advance_taken: Number, other: Number
) -> Decimal:  # F-31
    return _d(earned) + _d(overtime) + _d(bonus) - _d(advance_taken) - _d(other)


# -- cost sheet, aging, job work --------------------------------------------
def cost_per_meter(total_cost: Number, meters: Number) -> Decimal:  # F-32
    return _over(_d(total_cost), _d(meters), "meters")


def profit_estimate(sales: Number, meters_sold: Number, per_meter: Number, other_income: Number = 0) -> Decimal:  # F-33
    return _d(sales) - _d(meters_sold) * _d(per_meter) + _d(other_income)


def aging_bucket(today: date, from_date: date) -> str:  # F-34: from the invoice or the due date (EQ-04)
    days = (today - from_date).days
    return "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+"


def jobwork_wastage(received: Number, in_cloth: Number, returned: Number, held: Number) -> tuple[Decimal, Decimal]:
    """F-35: (lbs wasted, percent of the yarn used)."""
    wasted = _d(received) - _d(in_cloth) - _d(returned) - _d(held)
    return wasted, _over(wasted, _d(received) - _d(held), "received") * 100
