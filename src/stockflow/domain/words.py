"""An amount in words for a printed paper, in the lakh and crore system."""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal

_ONES = (  # noqa: SIM905
    "Zero One Two Three Four Five Six Seven Eight Nine Ten Eleven Twelve Thirteen Fourteen Fifteen Sixteen "
    "Seventeen Eighteen Nineteen"
).split()
_TENS = "Twenty Thirty Forty Fifty Sixty Seventy Eighty Ninety".split()  # noqa: SIM905


def _number(n: int) -> str:
    if n < 20:
        return _ONES[n]
    if n < 100:
        return _TENS[n // 10 - 2] + (f"-{_ONES[n % 10]}" if n % 10 else "")
    for size, name in ((10_000_000, "Crore"), (100_000, "Lakh"), (1000, "Thousand"), (100, "Hundred")):
        if n >= size:
            rest = n % size
            return f"{_number(n // size)} {name}" + (f" {_number(rest)}" if rest else "")
    raise AssertionError(n)


def rupees_in_words(amount: Decimal) -> str:
    rupees, paisa = divmod(int((amount * 100).to_integral_value(ROUND_HALF_UP)), 100)
    tail = f" and {_number(paisa)} Paisa" if paisa else ""
    return f"Rupees {_number(rupees)}{tail} Only"
