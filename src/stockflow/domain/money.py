"""Exact decimals for money and quantities. Floats are refused (CLAUDE.md rule 6).

Stored precision and rounding are open (EQ-01). Until the client decides, values are stored at full
precision as TEXT and only display rounding happens here.
"""

from __future__ import annotations

from decimal import ROUND_HALF_UP, Decimal, InvalidOperation

from stockflow.domain.errors import ValidationError

_LIMIT = Decimal("1e18")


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
    if abs(result) >= _LIMIT:  # BUG-06: a typing slip, and arithmetic on it would fail
        raise ValidationError(field, "is too large")
    return result


PLACES = {"money": 2, "lbs": 2, "meters": 1, "pieces": 0}  # the `rounding` setting; set by the window
_PIECES = frozenset({"thans", "pieces", "entries", "receipts", "items", "packages", "days", "minutes"})


def set_places(places: dict[str, int]) -> None:
    PLACES.update(places)


def places_of(column: str) -> int:
    """Decimal places of a list column, by what its name says it holds."""
    if column in _PIECES:
        return PLACES["pieces"]
    if "lbs" in column or "weight" in column:
        return PLACES["lbs"]
    if "meters" in column or column.endswith("_m") or column in ("length", "woven", "cloth_expected", "meters_left"):
        return PLACES["meters"]
    return PLACES["money"]


def unit_label(unit: object) -> str:
    """The unit as a person reads it. Saved entries keep the short code "lbs"; it is never shown."""
    return "Pounds" if unit == "lbs" else str(unit or "")


def display(value: Decimal, places: int | None = None) -> str:
    """Display only: stored values keep full precision. Rounding mode for stored totals is EQ-01 (open)."""
    places = PLACES["money"] if places is None else places
    q = Decimal(1).scaleb(-places)
    return f"{value.quantize(q, rounding=ROUND_HALF_UP):,}"
