"""domain/formulas.py against the PRD oracle, F-01 to F-35."""

import importlib.util
from datetime import date
from pathlib import Path

import pytest

from stockflow.domain import formulas as f
from stockflow.domain.errors import ValidationError

PATH = Path(__file__).parents[1] / ".claude/skills/stockflow-domain-expert/scripts/formula_oracle.py"
_spec = importlib.util.spec_from_file_location("oracle", PATH)
o = importlib.util.module_from_spec(_spec)
_spec.loader.exec_module(o)

# app function, oracle function, two sets of arguments (the PRD example and another)
CASES = [
    (f.total_ends, o.f01_total_ends, (76, 63), (52, 48)),
    (f.reed_width, o.f02_reed_width, (63, "0.05"), (48, "0.07")),
    (f.tana_lbs_per_m, o.f03_tana_lbs_per_m, (4788, "0.08", 30), (3000, "0.1", 20)),
    (f.bana_lbs_per_m, o.f04_bana_lbs_per_m, (68, "66.15", 30), (48, "51", 20)),
    (f.yarn_for_order, o.f05_yarn_for_order, ("0.2244", "0.1952", 1000, "0.03"), ("0.1", "0.3", 55, "0")),
    (f.gsm, o.f06_gsm, ("0.2244", "0.1952", 63), ("0.3", "0.2", 48)),
    (f.yarn_in_beam, o.f07_yarn_in_beam, (4788, 1080, 30), (3000, 900, 20)),
    (f.sizing_wastage, o.f08_sizing_wastage, (500, "448.8", 38), (1000, "950", 0)),
    (f.size_pickup_pct, o.f09_size_pickup_pct, (238, "224.4"), (500, "450")),
    (f.cloth_from_beam, o.f10_cloth_from_beam, (1080, "0.08"), (900, "0.1")),
    (f.bora_total_lbs, o.f11_bora_total_lbs, (5, 100), ("2.5", "99")),
    (f.bora_amount, o.f12_bora_amount, (500, 3000), ("247.5", "3125")),
    (f.meters_from_picks, o.f13_meters_from_picks, (80315, 68), (1000, 48)),
    (f.max_meters_per_hour, o.f14_max_m_per_hour, (140, 68), (600, 52)),
    (f.efficiency_pct, o.f15_efficiency_pct, (30, 140, 68, 12), (25, 210, 48, 8)),
    (f.running_efficiency_pct, o.f16_running_efficiency_pct, (30, 140, 68, 720, 60), (10, 144, 52, 480, 0)),
    (f.beam_meters_left, o.f17_beam_meters_left, (1080, 300, "0.08"), (900, 900, "0")),
    (f.bana_wastage_pct, o.f18_bana_wastage_pct, (205, 1000, "0.1952"), ("6.2", 30, "0.1952")),
    (f.conversion_bill, o.f21_conversion_bill, (1000, 68, "0.30"), ("12.5", 48, "0.5")),
    (f.weaver_wage, o.f20_weaver_wage, (24480, "0.12"), (100, "1.5")),
    (f.party_balance, o.f25_party_balance, (["180000"], ["100000"]), ([], ["5"])),
    (f.available_credit, o.f26_available_credit, (300000, 80000), (0, "-5")),
    (f.advance, o.f28_advance, (200000, [200000]), ("10", ["1", "2"])),
    (f.account_balance, o.f29_account_balance, (550000, [], [200000]), (0, ["5", "6"], ["1"])),
    (f.bill_balance, o.f24_bill_balance, (300000, [200000]), (10, [])),
    (f.earned_salary, o.f30_earned_salary, (40000, 28, 30), (31000, 31, 26)),
    (f.net_salary, o.f31_net_salary, ("37333.33", "1666.67", 0, 5000, 0), (10, 0, 5, 1, 1)),
    (f.cost_per_meter, o.f32_cost_per_meter, (754460, 3000), (10, 3)),
    (f.profit_estimate, o.f33_profit_estimate, (600012, 2800, "251.49"), (10, 1, 2, 3)),
    (f.jobwork_wastage, o.f35_jobwork_wastage, (660, "419.6", 0, 220), (100, 90, 5, 0)),
]


@pytest.mark.parametrize(("ours", "theirs", "first", "second"), CASES, ids=[c[0].__name__ for c in CASES])
def test_matches_the_oracle(ours, theirs, first, second):
    for args in (first, second):
        assert ours(*args) == theirs(*args)


@pytest.mark.parametrize("unit", ["meter", "yard"])  # OQ-02
def test_picks_for_pay_in_both_units(unit):
    assert f.picks_for_pay(30, 68, unit) == o.f19_picks_for_pay(30, 68, per_yard=unit == "yard")


@pytest.mark.parametrize(("basis", "expected"), [("beam", 40000), ("lb", 10000)])  # OQ-01
def test_expected_sizing_bill_in_both_bases(basis, expected):
    assert f.expected_sizing_bill(20000 if basis == "beam" else 20, basis, beams=2, total_lbs=500) == expected


def test_money_and_dates():
    assert f.invoice_total(900, 200, "500", "100") == o.f22_invoice_total(900, 200, "500", "100")
    assert f.due_date(date(2026, 12, 20), 30) == o.f23_due_date(date(2026, 12, 20), 30)
    for balance, total, now, limit in [(180000, 150000, 0, 300000), (0, 10, 10, 0)]:
        assert f.credit_check(balance, total, now, limit) == o.f27_credit_ok(balance, total, now, limit)
    for days in (0, 30, 31, 60, 61, 90, 91):
        today, then = date(2027, 6, 30), date.fromordinal(date(2027, 6, 30).toordinal() - days)
        assert f.aging_bucket(today, then) == o.f34_aging_bucket(today, then)


@pytest.mark.parametrize(
    "call",
    [
        lambda: f.total_ends(76.0, 63),
        lambda: f.cost_per_meter(10, 0),
        lambda: f.bana_wastage_pct(0, 10, "0.1"),
        lambda: f.picks_for_pay(30, 68, "inch"),
        lambda: f.earned_salary(1, 1, 0),
    ],
)
def test_bad_input_is_refused_not_computed(call):
    with pytest.raises(ValidationError):
        call()
