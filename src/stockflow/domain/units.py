"""The weight units a Bora Entry line can be typed in (client, 30 Dec 2026). A fixed list, not a master.

Stock, price and every calculation stay in Pounds (PRD): a line typed in another unit is converted once, from the
typed number, and keeps that number and its unit beside the Pounds.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

POUND = "lb"
WEIGHT_UNITS = (
    (POUND, "Pounds (lbs)"),
    ("kg", "Kilograms (kg)"),
    ("g", "Grams (g)"),
    ("oz", "Ounces (oz)"),
    ("t", "Metric Tonnes (t)"),
)
_KG = {  # exact by definition
    "kg": Decimal("1"),
    "g": Decimal("0.001"),
    POUND: Decimal("0.45359237"),
    "oz": Decimal("0.028349523125"),
    "t": Decimal("1000"),
}
# the typed value kept beside each Pounds value; whatever hides or locks the first does the same to the second
TYPED = {"lbs_per_bag": "unit_per_bag", "weighed_lbs": "unit_weighed"}


def to_lbs(value: Decimal, unit: str) -> Decimal:
    return (value * _KG[unit] / _KG[POUND]).quantize(Decimal("0.000001"), ROUND_HALF_UP)
