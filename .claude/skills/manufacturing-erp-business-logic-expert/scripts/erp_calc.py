#!/usr/bin/env python3
"""erp_calc.py - worked-example checker for manufacturing-erp-business-logic-expert.

Implements formulas EF-01 ... EF-20 of references/07-formulas.md with Decimal
arithmetic and asserts every worked example in the skill. Also checks that every
example journal entry in references/05-finance-accounting.md balances.

Run:  python3 -I erp_calc.py   -> ends with ALL CHECKS PASSED
"""
from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal as D

_n = 0


def check(label, got, want, places="0.01"):
    global _n
    q = D(places)
    ok = D(got).quantize(q, ROUND_HALF_UP) == D(want).quantize(q, ROUND_HALF_UP)
    print(f"{'OK ' if ok else 'BAD'} {label}: {D(got).quantize(q, ROUND_HALF_UP)} (expected {want})")
    assert ok, label
    _n += 1


# ------------------------------------------------------------------ stock quantities
def stock_balance(opening, receipts, issues, returns_in=0, returns_out=0, adjustments=0):
    """EF-01 on-hand = opening + Σin - Σout (+/- adjustments)."""
    return D(opening) + D(receipts) - D(issues) + D(returns_in) - D(returns_out) + D(adjustments)


def available(on_hand, reserved, blocked=0):
    """EF-02 available to promise now = on hand - reserved - blocked (QC hold, damaged)."""
    return D(on_hand) - D(reserved) - D(blocked)


def projected(actual, ordered, planned, requested, reserved, reserved_prod, reserved_sub=0):
    """EF-03 ERPNext projected qty."""
    return D(actual) + D(ordered) + D(planned) + D(requested) - D(reserved) - D(reserved_prod) - D(reserved_sub)


def reorder_point(daily_usage, lead_days, safety):
    """EF-04 ROP = usage during lead time + safety stock."""
    return D(daily_usage) * D(lead_days) + D(safety)


# ------------------------------------------------------------------ valuation
def moving_average(layers):
    q = sum(D(a) for a, _ in layers)
    v = sum(D(a) * D(r) for a, r in layers)
    return q, v, v / q


def fifo_issue(layers, qty):
    qty = D(qty)
    cost = D(0)
    remaining = []
    for a, r in layers:
        a, r = D(a), D(r)
        take = min(a, qty)
        cost += take * r
        qty -= take
        if a - take > 0:
            remaining.append((a - take, r))
    if qty > 0:
        raise ValueError("issue exceeds stock")
    return cost, remaining


# ------------------------------------------------------------------ manufacturing
def consumption_variance(actual_qty, std_qty_per_unit, good_units, rate):
    std = D(std_qty_per_unit) * D(good_units)
    var_qty = D(actual_qty) - std
    return std, var_qty, var_qty * D(rate), var_qty / std * 100


def yield_pct(good, planned):
    return D(good) / D(planned) * 100


def wastage_pct(input_qty, good_output_equivalent):
    return (D(input_qty) - D(good_output_equivalent)) / D(input_qty) * 100


def journal_balances(lines):
    dr = sum(D(l[1]) for l in lines)
    cr = sum(D(l[2]) for l in lines)
    return dr == cr, dr


def main():
    print("== Stock")
    check("EF-01 stock balance", stock_balance(100, 500, 350, 20, 10, -5), 255)
    check("EF-02 available", available(255, 80, 15), 160)
    check("EF-03 projected", projected(255, 200, 0, 50, 80, 60), 365)
    check("EF-04 reorder point", reorder_point(50, 7, 100), 450)

    print("== Valuation")
    q, v, avg = moving_average([(100, 50), (500, 56)])
    check("EF-05 moving average rate", avg, 55)
    check("EF-05 issue 350 @ avg", 350 * avg, 19250)
    check("EF-05 closing value avg", (q - 350) * avg, 13750)
    cost, rem = fifo_issue([(100, 50), (500, 56)], 350)
    check("EF-06 FIFO issue cost", cost, 19000)
    check("EF-06 FIFO closing value", sum(a * r for a, r in rem), 14000)
    check("EF-07 inventory valuation 3 items", D(250) * 55 + D(40) * 10 + D(16) * D("205.1041667"), 17431.67)

    print("== Manufacturing")
    std, vq, vc, vp = consumption_variance(210, 2, 100, 55)
    check("EF-08 standard qty for 100 planned", std, 200)
    check("EF-08 variance qty (planned basis)", vq, 10)
    check("EF-08 variance cost", vc, 550)
    check("EF-08 variance %", vp, 5)
    std2, vq2, vc2, vp2 = consumption_variance(210, 2, 96, 55)
    check("EF-08 variance qty (good-output basis)", vq2, 18)
    check("EF-09 yield", yield_pct(96, 100), 96)
    check("EF-10 material yield", D(96 * 2) / D(210) * 100, 91.43)
    check("EF-11 wastage %", wastage_pct(210, 192), 8.57)
    material = D(210) * 55 + D(100) * 10
    labour = D(8) * 400
    overhead = D(8) * 500
    scrap_credit = D(3) * 20
    total = material + labour + overhead - scrap_credit
    check("EF-12 manufacturing cost", total, 19690)
    unit = total / 96
    check("EF-13 unit cost", unit, 205.10)

    print("== Profit")
    revenue = D(80) * 300
    cogs = D(80) * unit
    gp = revenue - cogs
    check("EF-14 COGS", cogs, 16408.33)
    check("EF-15 gross profit", gp, 7591.67)
    check("EF-15 GP margin %", gp / revenue * 100, 31.63)
    check("EF-16 net profit", gp - 3000 - 500 + 200, 4291.67)

    print("== Receivables / payables")
    check("EF-17 AR balance", D(50000) + 120000 - 90000 - 5000, 75000)
    check("EF-18 AP balance", D(30000) + 80000 - 60000 - 2000, 48000)
    check("EF-19 invoice outstanding", D(50000) - 30000 - 5000, 15000)
    check("EF-20 DSO (75,000 AR, 120,000 credit sales, 30 days)", D(75000) / D(120000) * 30, 18.75)

    print("== Journal entries balance")
    entries = {
        "GRN": [("Stock", 28000, 0), ("GRNI", 0, 28000)],
        "Bill with price variance": [("GRNI", 28000, 0), ("Price difference", 500, 0), ("AP", 0, 28500)],
        "Payment": [("AP", 28500, 0), ("Bank", 0, 28500)],
        "Issue to WIP": [("WIP", 12550, 0), ("Stock RM", 0, 12550)],
        "Labour+OH absorbed": [("WIP", 7200, 0), ("Wages absorbed", 0, 3200), ("OH absorbed", 0, 4000)],
        "Scrap to stock": [("Scrap stock", 60, 0), ("WIP", 0, 60)],
        "FG receipt": [("FG stock", 19690, 0), ("WIP", 0, 19690)],
        "Delivery": [("COGS", D("16408.33"), 0), ("FG stock", 0, D("16408.33"))],
        "Invoice": [("AR", 24000, 0), ("Sales", 0, 24000)],
        "Receipt 2 invoices": [("Bank", 70000, 0), ("AR", 0, 70000)],
        "Count loss": [("Inventory adjustment", 275, 0), ("Stock", 0, 275)],
    }
    for name, lines in entries.items():
        ok, amt = journal_balances(lines)
        print(f"{'OK ' if ok else 'BAD'} journal {name}: {amt}")
        assert ok, name
    check("WIP clears to zero", D(12550) + 7200 - 60 - 19690, 0)
    print(f"\nALL CHECKS PASSED ({_n} checks + {len(entries)} balanced journals)")


if __name__ == "__main__":
    main()
