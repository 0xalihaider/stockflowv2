"""PRD v3 Part 16 formulas F-01 to F-50. Pure and exact: no database, no floats, no rounding (EQ-01: round to show).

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
def total_ends(epi: Number, width_in: Number, selvedge_ends: Number = 0) -> Decimal:  # F-01
    return _d(epi) * _d(width_in) + _d(selvedge_ends)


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
        raise ValidationError("basis", "must be 'beam' or 'Pound'")
    return _d(rate) * _d(beams if basis == "beam" else total_lbs)


# -- bora entry -------------------------------------------------------------
def bora_bill_lbs(bags: Number, lbs_per_bag: Number) -> Decimal:  # F-11
    return _d(bags) * _d(lbs_per_bag)


def bora_amount(bill_lbs: Number, rate_per_10_lbs: Number) -> Decimal:  # F-12: Bill lbs, never Weighed lbs
    return _d(bill_lbs) / 10 * _d(rate_per_10_lbs)


def short_excess(weighed_lbs: Number, bill_lbs: Number) -> Decimal:  # F-36: negative = short
    return _d(weighed_lbs) - _d(bill_lbs)


def purchase_return_amount(lbs: Number, lot_rate_per_lb: Number) -> Decimal:  # F-37
    return _d(lbs) * _d(lot_rate_per_lb)


# -- production -------------------------------------------------------------
def _picks_per_meter(ppi: Number) -> Decimal:
    return _d(ppi) * INCHES_PER_METER


def picks_per_meter(ppi: Number) -> Decimal:
    return _picks_per_meter(ppi)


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


def bana_wastage_lbs(issued: Number, doffed_meters: Number, bana_lbs_m: Number) -> Decimal:  # F-18
    """Per beam, at Beam Finished: yarn issued on the beam against doffed (not production) meters."""
    return _d(issued) - _d(doffed_meters) * _d(bana_lbs_m)


def bana_wastage_pct(issued: Number, doffed_meters: Number, bana_lbs_m: Number) -> Decimal:  # F-18
    return _over(bana_wastage_lbs(issued, doffed_meters, bana_lbs_m), _d(issued), "issued") * 100


def picks(meters: Number, ppi: Number, unit: str = "meter") -> Decimal:  # F-19
    """For conversion bills. `unit` is the pick_rate_unit setting (OQ-02)."""
    if unit not in ("meter", "yard"):
        raise ValidationError("pick_rate_unit", "must be 'meter' or 'yard'")
    return _d(meters) * (YARDS_PER_METER if unit == "yard" else 1) * _d(ppi)


# -- wages, job work, sales, finance ----------------------------------------
def weaver_wage(pick_count: Number, rate: Number) -> Decimal:  # F-20: optional rate-card basis only
    return _d(pick_count) * _d(rate)


def conversion_bill(meters: Number, ppi: Number, rate: Number, unit: str = "meter") -> Decimal:  # F-21
    return picks(meters, ppi, unit) * _d(rate)


def conversion_amount(meters: Number, ppi: Number, rate: Number, basis: str) -> Decimal:  # F-21, PD-70
    """`basis` is the order's: per pick per meter, per pick per yard, or per meter (meters x rate)."""
    if basis == "meter":
        return _d(meters) * _d(rate)
    return conversion_bill(meters, ppi, rate, "yard" if basis == "pick_yard" else "meter")


def invoice_total(
    lines: Iterable[tuple[Number, Number]], discount: Number = 0, freight: Number = 0, other: Number = 0
) -> tuple[Decimal, Decimal]:
    """F-22: (amount, invoice total). Each line is (quantity, rate): meters, pieces or lbs by Sale Type."""
    amount = _total(_d(quantity) * _d(rate) for quantity, rate in lines)
    return amount, amount - _d(discount) + _d(freight) + _d(other)


def due_date(bill_date: date, credit_days: int) -> date:  # F-23
    return bill_date + timedelta(days=int(credit_days))


def bill_balance(total: Number, allocations: Iterable[Number]) -> Decimal:  # F-24
    return _d(total) - _total(allocations)


def party_balance(debits: Iterable[Number], credits: Iterable[Number]) -> Decimal:  # F-25
    return _total(debits) - _total(credits)


def available_credit(limit: Number, balance: Number) -> Decimal:  # F-26
    return _d(limit) - abs(_d(balance))  # what is payable uses the limit too (PD-100)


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


def overtime_amount(hours: Number, monthly: Number, working_days: Number, factor: Number) -> Decimal:
    """Part 11 §7.6: hours × (salary ÷ working days ÷ 8 hours a day) × the employee's factor."""
    return _over(_d(hours) * _d(monthly) * _d(factor), _d(working_days) * 8, "working_days")


def net_salary(
    earned: Number, overtime: Number, bonus: Number, advance_taken: Number, other: Number
) -> Decimal:  # F-31
    return _d(earned) + _d(overtime) + _d(bonus) - _d(advance_taken) - _d(other)


# -- cost sheet, aging, job work --------------------------------------------
def cost_per_meter(total_cost: Number, meters: Number) -> Decimal:  # F-32: grey; meters = doffed, own
    return _over(_d(total_cost), _d(meters), "meters")


def profit_estimate(sales: Number, cost_of_goods_sold: Number, other_income: Number = 0) -> Decimal:  # F-33
    return _d(sales) - _d(cost_of_goods_sold) + _d(other_income)


def aging_bucket(today: date, from_date: date) -> str:  # F-34: from the invoice or the due date (EQ-04)
    days = (today - from_date).days
    return "0-30" if days <= 30 else "31-60" if days <= 60 else "61-90" if days <= 90 else "90+"


def jobwork_wastage(received: Number, in_cloth: Number, returned: Number, held: Number) -> tuple[Decimal, Decimal]:
    """F-35: (lbs wasted, percent of the yarn used)."""
    wasted = _d(received) - _d(in_cloth) - _d(returned) - _d(held)
    return wasted, _over(wasted, _d(received) - _d(held), "received") * 100


# -- contract pay and worker ledger -----------------------------------------
def contract_earning_per_meter(than_meters: Number, share: Number, rate: Number) -> Decimal:  # F-38
    return _d(than_meters) * _d(share) * _d(rate)


def worker_share(worker_meters: Number, all_meters: Number) -> Decimal:  # F-39
    """A fraction (0.55 = 55 %), by production meters on the loom since the last doff."""
    return _over(_d(worker_meters), _d(all_meters), "all_meters")


def contract_earning_qty(quantity: Number, rate: Number) -> Decimal:  # F-40: per piece, per beam, per day
    return _d(quantity) * _d(rate)


def worker_balance(
    earned: Iterable[Number],
    adjustments: Iterable[Number],
    advances: Iterable[Number],
    paid: Iterable[Number],
    deductions: Iterable[Number],
) -> Decimal:  # F-41: positive = we owe the worker
    return _total(earned) + _total(adjustments) - _total(advances) - _total(paid) - _total(deductions)


def net_payable(balance: Number) -> Decimal:  # F-42
    return max(Decimal(0), _d(balance))


def advance_outstanding(advance_amount: Number, recovered: Iterable[Number]) -> Decimal:  # F-43
    return _d(advance_amount) - _total(recovered)


# -- processing and dispatch ------------------------------------------------
def process_loss(
    sent: Number,
    good: Iterable[Number],
    rejected: Iterable[Number],
    returned: Iterable[Number],
    fents: Iterable[Number],
) -> Decimal:  # F-44: all in meters (pieces x piece length), at close only
    return _d(sent) - _total(good) - _total(rejected) - _total(returned) - _total(fents)


def process_loss_pct(loss: Number, sent: Number) -> Decimal:  # F-45
    return _over(_d(loss), _d(sent), "sent") * 100


def processed_cost_per_unit(
    cloth_cost: Number, processing_charge: Number, output_units: Number, freight: Number = 0, claim: Number = 0
) -> Decimal:  # F-46: units = good + rejected output, fents in meters
    total = _d(cloth_cost) + _d(processing_charge) + _d(freight) - _d(claim)
    return _over(total, _d(output_units), "output_units")


def packing_meters_used(pieces: Number, piece_length_m: Number) -> Decimal:  # F-47
    return _d(pieces) * _d(piece_length_m)


def still_at_processor(sent: Number, receipt_buckets: Iterable[Number], loss: Number = 0) -> Decimal:  # F-48
    return _d(sent) - _total(receipt_buckets) - _d(loss)


def awaiting_dispatch(invoiced: Iterable[Number], dispatched: Iterable[Number]) -> Decimal:  # F-49
    return _total(invoiced) - _total(dispatched)


def beam_end_yarn_lbs(meters_left: Number, yarn_in_beam_lbs: Number, beam_length_m: Number) -> Decimal:  # F-50
    return _over(_d(meters_left) * _d(yarn_in_beam_lbs), _d(beam_length_m), "beam_length")
