"""StockFlow formula oracle: F-01 to F-35 from PRD v2 Part 14, with every PRD example asserted.

This is a reference oracle for tests and reviews, NOT application code. It uses Decimal only.
Run:  python -I formula_oracle.py        -> prints ALL FORMULA CHECKS PASSED or raises AssertionError.
Import from tests to compare the application's results against the PRD formulas.
"""
from datetime import date, timedelta
from decimal import Decimal as D, getcontext

getcontext().prec = 28

YARDS_PER_HANK = D("840")
YARDS_PER_METER = D("1.0936")
INCHES_PER_METER = D("39.37")
INCHES_PER_YARD = D("36")
GRAMS_PER_LB = D("453.59")
METERS_PER_INCH = D("0.0254")


# ---------------------------------------------------------------- A. recipe
def f01_total_ends(epi, width_in):
    return D(epi) * D(width_in)


def f02_reed_width(width_in, bana_crimp):
    return D(width_in) * (1 + D(bana_crimp))


def f03_tana_lbs_per_m(ends, tana_crimp, tana_count):
    return D(ends) * YARDS_PER_METER * (1 + D(tana_crimp)) / (YARDS_PER_HANK * D(tana_count))


def f04_bana_lbs_per_m(ppi, reed_width_in, bana_count):
    return D(ppi) * INCHES_PER_METER * D(reed_width_in) / INCHES_PER_YARD / (YARDS_PER_HANK * D(bana_count))


def f05_yarn_for_order(tana_lbs_m, bana_lbs_m, meters, wastage):
    return (D(tana_lbs_m) + D(bana_lbs_m)) * D(meters) * (1 + D(wastage))


def f06_gsm(tana_lbs_m, bana_lbs_m, width_in):
    return (D(tana_lbs_m) + D(bana_lbs_m)) * GRAMS_PER_LB / (D(width_in) * METERS_PER_INCH)


# ---------------------------------------------------------------- B. sizing
def f07_yarn_in_beam(ends, beam_length_m, count):
    return D(ends) * D(beam_length_m) * YARDS_PER_METER / (YARDS_PER_HANK * D(count))


def f08_sizing_wastage(sent, in_beams, returned):
    w = D(sent) - D(in_beams) - D(returned)
    return w, w / D(sent) * 100


def f09_size_pickup_pct(beam_weight, yarn_in_beam):
    return (D(beam_weight) - D(yarn_in_beam)) / D(yarn_in_beam) * 100


def f10_cloth_from_beam(beam_length_m, tana_crimp):
    return D(beam_length_m) / (1 + D(tana_crimp))


# ---------------------------------------------------------------- C. bora
def f11_bora_total_lbs(bags, lbs_per_bag):
    return D(bags) * D(lbs_per_bag)


def f12_bora_amount(total_lbs, rate_per_10_lbs):
    return D(total_lbs) / 10 * D(rate_per_10_lbs)


# ---------------------------------------------------------------- D. production
def picks_per_meter(ppi):
    return D(ppi) * INCHES_PER_METER


def f13_meters_from_picks(picks, ppi):
    return D(picks) / picks_per_meter(ppi)


def f14_max_m_per_hour(rpm, ppi):
    return D(rpm) * 60 / picks_per_meter(ppi)


def f15_efficiency_pct(meters, rpm, ppi, shift_hours):
    return D(meters) / (f14_max_m_per_hour(rpm, ppi) * D(shift_hours)) * 100


def f16_running_efficiency_pct(meters, rpm, ppi, shift_minutes, stop_minutes):
    return D(meters) / (D(rpm) * (D(shift_minutes) - D(stop_minutes)) / picks_per_meter(ppi)) * 100


def f17_beam_meters_left(beam_length_m, sum_meters, tana_crimp):
    return D(beam_length_m) - D(sum_meters) * (1 + D(tana_crimp))


def f18_bana_wastage_pct(issued, meters, bana_lbs_m):
    return (D(issued) - D(meters) * D(bana_lbs_m)) / D(issued) * 100


def f19_picks_for_pay(meters, ppi, per_yard=False):
    # Unit (per meter vs per yard) is OPEN QUESTION OQ-02; caller must pass the configured unit.
    m = D(meters) * (YARDS_PER_METER if per_yard else 1)
    return m * D(ppi)


# ---------------------------------------------------------------- E. wages / job work
def f20_weaver_wage(picks_for_pay, rate):
    return D(picks_for_pay) * D(rate)


def f21_conversion_bill(meters, ppi, conversion_rate):
    return D(meters) * D(ppi) * D(conversion_rate)


def f35_jobwork_wastage(received, in_cloth, returned, held):
    wastage = D(received) - D(in_cloth) - D(returned) - D(held)
    used = D(received) - D(held)
    return wastage, wastage / used * 100


# ---------------------------------------------------------------- F. sales / finance
def f22_invoice_total(meters, rate, discount=0, freight=0):
    amount = D(meters) * D(rate)
    return amount, amount - D(discount) + D(freight)


def f23_due_date(bill_date, credit_days):
    return bill_date + timedelta(days=int(credit_days))


def f24_bill_balance(total, allocations):
    return D(total) - sum((D(a) for a in allocations), D(0))


def f25_party_balance(debits, credits):
    return sum((D(x) for x in debits), D(0)) - sum((D(x) for x in credits), D(0))


def f26_available_credit(limit, party_balance):
    return D(limit) - D(party_balance)


def f27_credit_ok(party_balance, invoice_total, received_now, limit):
    new_balance = D(party_balance) + D(invoice_total) - D(received_now)
    return new_balance <= D(limit), new_balance


def f28_advance(payment, allocations):
    return D(payment) - sum((D(a) for a in allocations), D(0))


def f29_account_balance(opening, ins, outs):
    return D(opening) + sum((D(x) for x in ins), D(0)) - sum((D(x) for x in outs), D(0))


def f34_aging_bucket(today, ref_date):
    days = (today - ref_date).days
    if days <= 30:
        return "0-30"
    if days <= 60:
        return "31-60"
    if days <= 90:
        return "61-90"
    return "90+"


def bill_status(total, paid):
    total, paid = D(total), D(paid)
    if paid == 0:
        return "Unpaid"
    if paid < total:
        return "Partly Paid"
    return "Paid"


# ---------------------------------------------------------------- G. salaries
def f30_earned_salary(monthly, days_present, working_days):
    return D(monthly) * D(days_present) / D(working_days)


def overtime_amount(ot_hours, monthly, working_days, ot_factor=1):
    return D(ot_hours) * (D(monthly) / D(working_days) / 8) * D(ot_factor)


def f31_net_salary(earned, overtime, bonus, advance, other):
    return D(earned) + D(overtime) + D(bonus) - D(advance) - D(other)


# ---------------------------------------------------------------- H. cost sheet
def f32_cost_per_meter(total_cost, meters):
    return D(total_cost) / D(meters)


def f33_profit_estimate(sales, meters_sold, cost_per_meter, other_income=0):
    return D(sales) - D(meters_sold) * D(cost_per_meter) + D(other_income)


# ---------------------------------------------------------------- checks
def _close(a, b, tol):
    assert abs(D(a) - D(b)) <= D(tol), f"{a} != {b} (tol {tol})"


def run_checks():
    ends = f01_total_ends(76, 63); assert ends == 4788
    reed = f02_reed_width(63, "0.05"); assert reed == D("66.15")
    t = f03_tana_lbs_per_m(ends, "0.08", 30); _close(t, "0.2244", "0.0001")
    b = f04_bana_lbs_per_m(68, reed, 30); _close(b, "0.1952", "0.0001")
    _close(f05_yarn_for_order(t, b, 1000, "0.03"), "432.2", "0.05")
    _close(f06_gsm(t, b, 63), 119, "0.5")
    yib = f07_yarn_in_beam(ends, 1080, 30); _close(yib, "224.4", "0.05")
    w, wp = f08_sizing_wastage(500, 2 * yib, 38); _close(w, "13.2", "0.05"); _close(wp, "2.6", "0.05")
    _close(f09_size_pickup_pct(238, yib), "6.1", "0.05")
    _close(f10_cloth_from_beam(1080, "0.08"), 1000, "0.0001")
    assert f11_bora_total_lbs(5, 100) == 500
    assert f12_bora_amount(500, 3000) == 150000
    _close(f13_meters_from_picks(80315, 68), 30, "0.05")
    _close(f14_max_m_per_hour(140, 68), "3.14", "0.005")
    _close(f15_efficiency_pct(30, 140, 68, 12), "79.7", "0.05")
    _close(f16_running_efficiency_pct(30, 140, 68, 720, 60), "86.9", "0.05")
    assert f17_beam_meters_left(1080, 300, "0.08") == 756
    _close(f18_bana_wastage_pct(205, 1000, b), "4.8", "0.05")       # whole-beam basis (PD-01)
    _close(f18_bana_wastage_pct("6.2", 30, b), "5.54", "0.01")       # single shift row
    assert f19_picks_for_pay(30, 68) == 2040
    assert f20_weaver_wage(f19_picks_for_pay(360, 68), "0.12") == D("2937.60")
    assert f21_conversion_bill(1000, 68, "0.30") == 20400
    in_cloth = 1000 * (t + b); _close(in_cloth, "419.6", "0.05")
    jw, jwp = f35_jobwork_wastage(660, "419.6", 0, 220); _close(jw, "20.4", "0.001"); _close(jwp, "4.6", "0.05")
    assert jwp > 3, "job-work order must be flagged above 3% allowed"
    amount, total = f22_invoice_total(900, 200); assert total == 180000
    assert f23_due_date(date(2026, 12, 1), 30) == date(2026, 12, 31)
    assert f23_due_date(date(2026, 12, 20), 30) == date(2027, 1, 19)
    assert f24_bill_balance(300000, [200000]) == 100000
    assert f25_party_balance([180000], [100000]) == 80000
    assert f25_party_balance([200000], [300000]) == -100000
    assert f26_available_credit(300000, 80000) == 220000
    ok, nb = f27_credit_ok(180000, 150000, 0, 300000); assert not ok and nb == 330000
    assert f28_advance(200000, [200000]) == 0
    assert f29_account_balance(550000, [], [200000]) == 350000
    assert [bill_status(5000, 0), bill_status(5000, 2500), bill_status(5000, 5000)] == ["Unpaid", "Partly Paid", "Paid"]
    earned = f30_earned_salary(40000, 28, 30); _close(earned, "37333.33", "0.01")
    ot = overtime_amount(10, 40000, 30); _close(ot, "1666.67", "0.01")
    _close(f31_net_salary(earned, ot, 0, 5000, 0), 34000, "0.01")
    total_cost = 208020 + 180960 + 60000 + 24480 + 90000 + 120000 + 50000 + 21000
    assert total_cost == 754460
    _close(f32_cost_per_meter(total_cost, 3000), "251.49", "0.005")
    _close(f33_profit_estimate(D("214.29") * 2800, 2800, "251.49"), -104160, "0.01")
    assert f34_aging_bucket(date(2027, 3, 1), date(2026, 12, 20)) == "61-90"
    assert 24480 == 3000 * 68 * D("0.12")
    # Part 13 golden balances
    _close(2 * yib + 38 + w, 500, "0.0001")
    _close(1000 * b + (205 - 1000 * b) + 295, 500, "0.0001")
    return True


if __name__ == "__main__":
    run_checks()
    print("ALL FORMULA CHECKS PASSED")
