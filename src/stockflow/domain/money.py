"""Exact decimals for money and quantities. Floats are refused (CLAUDE.md rule 6).

Stored precision and rounding are open (EQ-01). Until the client decides, values are stored at full
precision as TEXT and only display rounding happens here.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from stockflow.domain.errors import ValidationError


def to_decimal(value: object, field: str = "value") -> Decimal:
    if isinstance(value, (bool, float)):
        raise ValidationError(field, "use Decimal or text, never float")
    if isinstance(value, Decimal):
        result = value
    elif isinstance(value, int):
        result = Decimal(value)
    elif isinstance(value, str):
        try:
            result = Decimal(value.replace(",", "").strip())
        except InvalidOperation:
            raise ValidationError(field, f"not a number: {value!r}") from None
    else:
        raise ValidationError(field, f"unsupported type {type(value).__name__}")
    if not result.is_finite():
        raise ValidationError(field, "must be a finite number")
    return result


def display(value: Decimal, places: int = 2) -> str:
    """Display only. Rounding mode for stored totals is EQ-01 (open)."""
    q = Decimal(1).scaleb(-places)
    return f"{value.quantize(q, rounding=ROUND_HALF_UP):,}"
