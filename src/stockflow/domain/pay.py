"""Pay rules (PRD Part 11 §7.1, §7.2): pay types with their history, and the Contract Rate Card lookup."""

from __future__ import annotations

from collections.abc import Iterable, Mapping
from datetime import date
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal

PAY_TYPES = ("Salary", "Contract")
OLD_PAY_TYPES = ("Monthly salary", "Per pick", "Per meter", "Daily")  # v2: readable, not chosen again (BR-85)
SALARY_TYPES = ("Salary", "Monthly salary")
PAY_CYCLES = ("Weekly", "Fortnightly", "Monthly", "On demand")
# entries that are nothing but pay: without view_salaries they are not made, read or downloaded (PERM-09, FIN-42)
PAY_DOCS = (
    "salary_sheet", "contract_sheet", "pay_worker", "advance", "advance_write_off", "earning_adjustment",
    "final_settlement",
)  # fmt: skip
PAY_CASH = ("advance", "wages", "salary")  # cash book types that are pay
ATTENDANCE_STATUSES = ("Present", "Absent", "Leave", "Half day", "Holiday")
ADVANCE_TYPES = ("Advance", "Loan")
RECOVERY_PLANS = (("full", "Full at next pay"), ("instalment", "Fixed instalment per pay"), ("manual", "Manual"))
CYCLE_DAYS = {"Weekly": 7, "Fortnightly": 14, "Monthly": 30}  # calendar lengths; "On demand" counts as a month
BASES = (
    ("meter", "Per meter of cloth"),
    ("piece", "Per piece packed"),
    ("beam", "Per beam fitted"),
    ("day", "Per day"),
)


def is_contract(pay_type: str | None) -> bool:
    return bool(pay_type) and pay_type not in SALARY_TYPES


def changed_history(
    history: list[dict[str, Any]], *, pay_type: str, rate: str | None, effective: str | None, today: str
) -> list[dict[str, Any]]:
    """The history after a change of pay type or salary. Each entry runs from its `from` date to the day before
    the next one, so a worker has exactly one pay type on any date (FIN-61). `history` is not empty."""
    last = history[-1]
    start = last["from"]
    typed = pay_type != last["pay_type"]
    if typed and not effective:
        raise ValidationError("effective_date", "say from which date the pay type changes")
    on = effective or today
    # a salary may be corrected on the day its period started; a pay type may not overlap the one before it
    if start and (on < start or (typed and on == start)):
        raise ValidationError("effective_date", f"must be after {date.fromisoformat(start):%d-%m-%Y}")
    keep = history[:-1] if start == on else history
    return [*keep, {"from": on, "pay_type": pay_type, "rate": rate}]


def pay_on(history: Iterable[Mapping[str, Any]], on: date) -> Mapping[str, Any] | None:
    """The pay type and salary that hold on a date; None before the first entry."""
    day = on.isoformat()
    found = [h for h in history if not h["from"] or h["from"] <= day]
    return found[-1] if found else None


def pick_rate(
    rows: Iterable[Mapping[str, Any]],
    *,
    job: str,
    basis: str,
    on: date,
    quality_id: str | None = None,
    grade: str | None = None,
    loom_type: str | None = None,
) -> Mapping[str, Any] | None:
    """The Rate Card row for one earning (FIN-65): valid on the earning date, the most specific wins (quality,
    then grade, then loom type), and among equals the one that started last (CC-54). A blank cell means "All"."""
    day = on.isoformat()
    wanted = (("quality_id", quality_id, 4), ("grade", grade, 2), ("loom_type", loom_type, 1))
    best: Mapping[str, Any] | None = None
    rank: tuple[int, str] = (-1, "")
    for row in rows:
        if not row.get("active", 1) or row["job"] != job or row["basis"] != basis or row["rate"] in (None, ""):
            continue
        if row["effective_from"] > day or (row.get("effective_to") or day) < day:
            continue
        if any(row.get(key) and row[key] != value for key, value, _ in wanted):
            continue
        found = (sum(weight for key, _, weight in wanted if row.get(key)), row["effective_from"])
        if found > rank:
            best, rank = row, found
    return None if best is None else {**best, "rate": to_decimal(best["rate"], "rate")}
