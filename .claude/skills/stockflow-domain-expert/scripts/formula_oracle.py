"""StockFlow formula oracle: F-01 to F-50 from PRD v3 Part 16, with every PRD example asserted.

This is a reference oracle for tests and reviews, NOT application code. It uses Decimal only.
Run:  python -I formula_oracle.py        -> prints ALL FORMULA CHECKS PASSED or raises AssertionError.
Import from tests to compare the application's results against the PRD formulas.

v2 -> v3 compatibility: the v2 function names and argument orders are kept (tests/test_formulas.py
calls them). Where v3 changed a formula, the v2 call is the v3 formula with the new input left at its
neutral value (F-01 selvedge 0, F-22 other charges 0) or a documented special case (F-33: cost of
goods sold = meters sold x cost per meter, which v3 allows only for grey thans at one cost).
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
def f01_total_ends(epi, width_in, selvedge_ends=0):
    # v3 F-01: Total Ends = EPI x Width (+ Selvedge Ends). Selvedge 0 gives the v2 figure.
    return D(epi) * D(width_in) + D(selvedge_ends)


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
def f11_bora_bill_lbs(bags, lbs_per_bag):
    # v3 F-11 "Bill lbs" (v2 "Total lbs"). Stock is added at Weighed lbs (F-36), not at Bill lbs.
    return D(bags) * D(lbs_per_bag)


f11_bora_total_lbs = f11_bora_bill_lbs  # v2 name


def f12_bora_amount(bill_lbs, rate_per_10_lbs):
    # v3 F-12: the bill amount uses Bill lbs, never Weighed lbs.
    return D(bill_lbs) / 10 * D(rate_per_10_lbs)


def lot_cost_per_lb(bill_amount, weighed_lbs):
    # PRD v3 Part 6 sec 2.1 After Submit 1: lot cost per lb = bill amount / weighed lbs when they differ.
    return D(bill_amount) / D(weighed_lbs)


def f36_short_excess(weighed_lbs, bill_lbs):
    # negative = short (CC-01), positive = excess
    return D(weighed_lbs) - D(bill_lbs)


def short_excess_warns(weighed_lbs, bill_lbs, tolerance_pct):
    # Part 6 sec 2.1 Checks: warn when Weighed differs from Bill by more than the Settings tolerance (1%).
    return abs(f36_short_excess(weighed_lbs, bill_lbs)) / D(bill_lbs) * 100 > D(tolerance_pct)


def debit_note_amount(short_lbs, rate_per_lb):
    # Part 6 sec 2.1 After Submit 5: claim = Short lbs x rate (ledger Debit to supplier).
    return D(short_lbs) * D(rate_per_lb)


def f37_purchase_return_amount(lbs, lot_rate_per_lb):
    return D(lbs) * D(lot_rate_per_lb)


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


def f18_bana_wastage_lbs(issued_on_beam, doffed_meters, bana_lbs_m):
    # v3 F-18: per beam, at Beam Finished, on DOFFED meters (v2: production meters, per entry).
    return D(issued_on_beam) - D(doffed_meters) * D(bana_lbs_m)


def f18_bana_wastage_pct(issued, meters, bana_lbs_m):
    return f18_bana_wastage_lbs(issued, meters, bana_lbs_m) / D(issued) * 100


def f19_picks(meters, ppi, per_yard=False):
    # v3 F-19 "Picks" (v2 "Picks for pay"); used for conversion bills only. Unit: OQ-02 (Settings).
    m = D(meters) * (YARDS_PER_METER if per_yard else 1)
    return m * D(ppi)


f19_picks_for_pay = f19_picks  # v2 name


# ---------------------------------------------------------------- E. wages / job work
def f20_weaver_wage(picks_for_pay, rate):
    # v3: the v2 per-pick wage survives only as an optional Contract Rate Card basis (Part 16 F-20).
    return D(picks_for_pay) * D(rate)


def f21_conversion_bill(meters, ppi, conversion_rate):
    return D(meters) * D(ppi) * D(conversion_rate)


def f35_jobwork_wastage(received, in_cloth, returned, held):
    wastage = D(received) - D(in_cloth) - D(returned) - D(held)
    used = D(received) - D(held)
    return wastage, wastage / used * 100


# ---------------------------------------------------------------- F. sales / finance
def f22_invoice_total(quantity, rate, discount=0, freight=0, other=0):
    # v3 F-22: Amount = Quantity x Rate (meters, pieces or lbs by Sale Type);
    # Total = sum Amount - Discount + Freight + Other. One-line form; see f22_invoice_total_lines.
    amount = D(quantity) * D(rate)
    return amount, amount - D(discount) + D(freight) + D(other)


def f22_invoice_total_lines(lines, discount=0, freight=0, other=0):
    # lines: [(quantity, rate), ...] of any Sale Type (Grey m, Printed m, Packed pcs, Fent m)
    amount = sum((D(q) * D(r) for q, r in lines), D(0))
    return amount, amount - D(discount) + D(freight) + D(other)


def f23_due_date(bill_date, credit_days):
    return bill_date + timedelta(days=int(credit_days))


def f24_bill_balance(total, allocations):
    return D(total) - sum((D(a) for a in allocations), D(0))


def f25_party_balance(debits, credits):
    return sum((D(x) for x in debits), D(0)) - sum((D(x) for x in credits), D(0))


def f26_available_credit(limit, party_balance):
    return D(limit) - abs(D(party_balance))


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
    # v3 F-32: GREY cost per meter = total weaving cost / meters produced (doffed, own).
    return D(total_cost) / D(meters)


def f33_profit(sales, cost_of_goods_sold, other_income=0):
    # v3 F-33: Profit = Sales - Cost of goods sold (sum of item cost of dispatched sales) + Other income.
    return D(sales) - D(cost_of_goods_sold) + D(other_income)


def f33_profit_estimate(sales, meters_sold, cost_per_meter, other_income=0):
    # v2 signature, kept for tests/test_formulas.py: the special case COGS = meters x one cost per meter
    # (grey thans only). New code uses f33_profit with the sum of item costs.
    return f33_profit(sales, D(meters_sold) * D(cost_per_meter), other_income)


# ---------------------------------------------------------------- I. contract pay and worker ledger
def f39_worker_share(worker_meters, all_meters):
    # share by shift meters since the last doff; logged meters are used as a percentage (Part 6 sec 2.8)
    return D(worker_meters) / D(all_meters)


def f38_contract_earning_per_meter(than_meters, share, rate):
    return D(than_meters) * D(share) * D(rate)


def f40_contract_earning_qty(quantity, rate):
    # per piece packed / per beam fitted / per day
    return D(quantity) * D(rate)


def shares_total_ok(shares):
    # Part 6 sec 2.8 Checks: block shares that do not add up to 100%
    return sum((D(x) for x in shares), D(0)) == 1


def f41_worker_balance(earned, adjustments, advances, paid, deductions):
    # positive = we owe the worker. v3 sec 3.4 and sec 7.1 omit adjustments; F-41 and Part 18 include them.
    tot = lambda xs: sum((D(x) for x in xs), D(0))  # noqa: E731
    return tot(earned) + tot(adjustments) - tot(advances) - tot(paid) - tot(deductions)


def f42_net_payable(worker_balance):
    return max(D(0), D(worker_balance))


def f43_advance_outstanding(advance, recovered):
    return D(advance) - sum((D(x) for x in recovered), D(0))


def recover_oldest_first(advances, amount):
    # advances: [(id, outstanding)] oldest first; returns [(id, recovered)] and the unused amount
    out, left = [], D(amount)
    for adv_id, outstanding in advances:
        take = min(left, D(outstanding))
        if take > 0:
            out.append((adv_id, take))
            left -= take
    return out, left


def pay_worker(balance, pay):
    # Part 11 sec 7.8: pay less -> rest stays owed; pay more -> the extra is a new advance
    balance, pay = D(balance), D(pay)
    owed_after = balance - pay
    new_advance = max(D(0), pay - max(D(0), balance))
    return owed_after, new_advance


# ---------------------------------------------------------------- J. processing and dispatch
def f44_process_loss(sent, good, rejected, returned, fents):
    # all in meters (pieces x piece length); computed at close only
    tot = lambda xs: sum((D(x) for x in xs), D(0))  # noqa: E731
    return D(sent) - tot(good) - tot(rejected) - tot(returned) - tot(fents)


def f45_process_loss_pct(loss, sent):
    return D(loss) / D(sent) * 100


def f46_processed_cost_per_unit(cloth_cost, processing_charge, output_units, freight=0, claim=0):
    # (cost of cloth consumed + charge + freight - claim) / (good + rejected units, fents in meters)
    return (D(cloth_cost) + D(processing_charge) + D(freight) - D(claim)) / D(output_units)


def f47_packing_meters_used(pieces, piece_length_m):
    return D(pieces) * D(piece_length_m)


def f48_still_at_processor(sent, receipt_buckets, loss=0):
    return D(sent) - sum((D(x) for x in receipt_buckets), D(0)) - D(loss)


def f49_awaiting_dispatch(invoiced, dispatched):
    return sum((D(x) for x in invoiced), D(0)) - sum((D(x) for x in dispatched), D(0))


def f50_beam_end_yarn_lbs(meters_left, yarn_in_beam, beam_length_m):
    return D(meters_left) * D(yarn_in_beam) / D(beam_length_m)


# ---------------------------------------------------------------- checks
def _close(a, b, tol):
    assert abs(D(a) - D(b)) <= D(tol), f"{a} != {b} (tol {tol})"


def run_checks():
    ends = f01_total_ends(76, 63); assert ends == 4788
    assert f01_total_ends(76, 63, 48) == 4836                          # selvedge ends added (v3)
    reed = f02_reed_width(63, "0.05"); assert reed == D("66.15")
    t = f03_tana_lbs_per_m(ends, "0.08", 30); _close(t, "0.2244", "0.0001")
    b = f04_bana_lbs_per_m(68, reed, 30); _close(b, "0.1952", "0.0001")
    _close(f05_yarn_for_order(t, b, 1000, "0.03"), "432.2", "0.05")
    _close(f06_gsm(t, b, 63), 119, "0.5")
    yib = f07_yarn_in_beam(ends, 1080, 30); _close(yib, "224.4", "0.05")
    w, wp = f08_sizing_wastage(500, 2 * yib, 38); _close(w, "13.2", "0.05"); _close(wp, "2.6", "0.05")
    _close(f09_size_pickup_pct(238, yib), "6.1", "0.05")
    _close(f10_cloth_from_beam(1080, "0.08"), 1000, "0.0001")
    assert f11_bora_bill_lbs(5, 100) == 500 and f11_bora_total_lbs(5, 100) == 500
    assert f12_bora_amount(500, 3000) == 150000
    # Bora: bill vs weighed (Part 6 sec 2.1, CC-01)
    assert f36_short_excess(500, 500) == 0                             # PRD example
    assert f36_short_excess(492, 500) == -8                            # CC-01: 8 lbs short
    assert short_excess_warns(492, 500, 1) and not short_excess_warns(497, 500, 1)
    assert debit_note_amount(8, 300) == 2400
    _close(lot_cost_per_lb(150000, 492), "304.88", "0.005")            # bill / weighed when they differ
    assert lot_cost_per_lb(150000, 500) == 300
    assert f37_purchase_return_amount(100, 300) == 30000               # Part 6 sec 2.2, F-37
    _close(f13_meters_from_picks(80315, 68), 30, "0.05")
    _close(f14_max_m_per_hour(140, 68), "3.14", "0.005")
    _close(f15_efficiency_pct(30, 140, 68, 12), "79.7", "0.05")
    _close(f16_running_efficiency_pct(30, 140, 68, 720, 60), "86.9", "0.05")
    assert f17_beam_meters_left(1080, 300, "0.08") == 756
    _close(f18_bana_wastage_lbs(205, 1000, b), "9.8", "0.05")          # per beam, doffed meters
    _close(f18_bana_wastage_pct(205, 1000, b), "4.8", "0.05")
    _close(f18_bana_wastage_pct("6.2", 30, b), "5.54", "0.01")       # a single shift row (information only)
    assert f19_picks(30, 68) == 2040 and f19_picks_for_pay(30, 68) == 2040
    assert f20_weaver_wage(f19_picks(360, 68), "0.12") == D("2937.60")
    assert f21_conversion_bill(1000, 68, "0.30") == 20400
    in_cloth = 1000 * (t + b); _close(in_cloth, "419.6", "0.05")
    jw, jwp = f35_jobwork_wastage(660, "419.6", 0, 220); _close(jw, "20.4", "0.001"); _close(jwp, "4.6", "0.05")
    assert jwp > 3, "job-work order must be flagged above 3% allowed"
    # Sales Invoice SA-0033 (Part 9 sec 5.1): 900 m grey @ 200 + 78 pcs packed @ 950
    amount, total = f22_invoice_total_lines([(900, 200), (78, 950)]); assert total == 254100
    assert f22_invoice_total(900, 200)[1] == 180000                    # one grey line (v2 example)
    assert f22_invoice_total(900, 200, 500, 100, 50)[1] == 179650      # - discount + freight + other
    assert f23_due_date(date(2026, 12, 1), 30) == date(2026, 12, 31)
    assert f23_due_date(date(2026, 12, 20), 30) == date(2027, 1, 19)
    assert f24_bill_balance(300000, [200000]) == 100000
    assert f25_party_balance([254100], [100000]) == 154100             # Part 15 Example Textiles
    assert f25_party_balance([200000], [300000]) == -100000
    assert f26_available_credit(300000, 154100) == 145900
    ok, nb = f27_credit_ok(154100, 150000, 0, 300000); assert not ok and nb == 304100
    assert f28_advance(200000, [200000]) == 0
    assert f29_account_balance(550000, [], [200000]) == 350000
    assert [bill_status(5000, 0), bill_status(5000, 2500), bill_status(5000, 5000)] == ["Unpaid", "Partly Paid", "Paid"]
    earned = f30_earned_salary(40000, 28, 30); _close(earned, "37333.33", "0.01")
    ot = overtime_amount(10, 40000, 30); _close(ot, "1666.67", "0.01")
    _close(f31_net_salary(earned, ot, 0, 5000, 0), 34000, "0.01")
    # Cost Sheet December 2026 (Part 10 sec 6.9): weaving labour is contract earnings 3,000 m x 20
    total_cost = 208020 + 180960 + 60000 + 3000 * 20 + 90000 + 120000 + 50000 + 21000
    assert total_cost == 789980
    grey = f32_cost_per_meter(total_cost, 3000); _close(grey, "263.33", "0.005")
    _close(f32_cost_per_meter(208020 + 180960, 3000), "129.66", "0.005")        # yarn cost per meter
    _close(f32_cost_per_meter(789980 - 388980, 3000), "133.67", "0.005")        # conversion cost per meter
    # sec 6.9 screen: (214.29 - 263.33) x 2,800 = -137,312 uses the cost per meter ROUNDED to 263.33.
    # Full precision (the v3 rounding rule, sec 10.8) gives -137,302.67. The example is illustrative.
    _close(f33_profit(D("214.29") * 2800, 2800 * D("263.33")), -137312, "0.01")
    _close(f33_profit(D("214.29") * 2800, 2800 * grey), "-137302.67", "0.01")
    _close(f33_profit_estimate(D("214.29") * 2800, 2800, grey), "-137302.67", "0.01")  # v2 form, same case
    # Processing section: printed (F-46) and packed cost
    cloth_sent = 500 * grey; _close(cloth_sent, 131663, "1")
    printed = f46_processed_cost_per_unit(cloth_sent, 480 * 30, 474 + 6); _close(printed, "304.30", "0.005")
    packed_m = f46_processed_cost_per_unit(200 * printed, 78 * 15, f47_packing_meters_used(78, "2.5") + 4)
    _close(packed_m, "311.71", "0.005"); _close(packed_m * D("2.5"), "779.27", "0.005")
    # Sales Invoice cost of goods and gross profit (Part 9 sec 5.1)
    cogs = 900 * grey + 78 * packed_m * D("2.5"); _close(cogs, 297777, "1")
    _close(254100 - cogs, -43677, "1")
    assert f34_aging_bucket(date(2027, 3, 1), date(2026, 12, 20)) == "61-90"
    assert 24480 == 3000 * 68 * D("0.12")
    # Contract pay (Part 6 sec 2.8, Part 11 sec 7.0)
    share = f39_worker_share(55, 100); assert share == D("0.55")
    assert f38_contract_earning_per_meter(100, share, 20) == 1100
    assert f38_contract_earning_per_meter(100, f39_worker_share(45, 100), 20) == 900
    assert shares_total_ok([D("0.55"), D("0.45")]) and not shares_total_ok([D("0.55"), D("0.40")])
    assert f40_contract_earning_qty(78, 15) == 1170                    # IP-0004, Bilal
    assert f38_contract_earning_per_meter(1000, 1, 20) == 20000        # Part 15 step 6 (all shares)
    bal = f41_worker_balance([10000], [], [2000], [], []); assert bal == 8000
    assert f42_net_payable(bal) == 8000
    assert f41_worker_balance([10000], [], [2000], [8000], []) == 0    # Akram after PW-0102
    assert f42_net_payable(-2000) == 0                                 # CC-52: nothing negative is paid
    assert f43_advance_outstanding(2000, [2000]) == 0
    assert recover_oldest_first([("ADV-020", 500), ("ADV-021", 2000)], 1500) == ([("ADV-020", 500), ("ADV-021", 1000)], 0)
    assert pay_worker(8000, 6000) == (2000, 0)                         # pay less: rest stays owed
    assert pay_worker(8000, 9000) == (-1000, 1000)                     # pay more: 1,000 new advance
    # Processing issue PI-0007 (Part 7 sec 3.2, Part 15 step 9)
    loss = f44_process_loss(500, [300, 174], [6], [0], [0]); assert loss == 20
    assert f45_process_loss_pct(loss, 500) == 4
    assert f48_still_at_processor(500, [300], 0) == 200                # before PR-P-0011
    assert f48_still_at_processor(500, [300, 174, 6, 0, 0], loss) == 0  # closed
    assert f47_packing_meters_used(78, "2.5") == 195
    assert 200 - f47_packing_meters_used(78, "2.5") - 4 == 1           # IP-0004 loss 1 m
    assert f49_awaiting_dispatch([900, 78], [900, 78]) == 0            # after GP-0205
    _close(f50_beam_end_yarn_lbs(756, yib, 1080), "157.08", "0.01")    # illustrative (no PRD example)
    assert f50_beam_end_yarn_lbs(0, yib, 1080) == 0
    # Part 15 golden balances
    _close(2 * yib + 38 + w, 500, "0.0001")                            # lot T-031
    _close(1000 * b + f18_bana_wastage_lbs(205, 1000, b) + 295, 500, "0.0001")  # lot B-032
    assert 474 + 6 + 0 + loss == 500                                   # PI-0007
    assert f47_packing_meters_used(78, "2.5") + 4 + 1 == 200           # IP-0004
    assert -2000 + 10000 - 8000 == 0                                   # Akram, week of 14-12
    return True


if __name__ == "__main__":
    run_checks()
    print("ALL FORMULA CHECKS PASSED")
