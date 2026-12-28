"""Which contract rate applies (PRD Part 11 §7.2). Earnings store the rate they used, so a later change of the
card never rewrites them (CC-54)."""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal

from stockflow.domain.money import to_decimal
from stockflow.domain.pay import BASES, pick_rate


def worker_rate(
    conn: sqlite3.Connection,
    employee_id: str,
    *,
    job: str,
    basis: str,
    on: date,
    quality_id: str | None = None,
    grade: str | None = None,
    loom_type: str | None = None,
) -> Decimal | None:
    """The worker's Personal Rate Override when the basis is theirs, else the Rate Card; None = no rate."""
    own = conn.execute("SELECT contract_basis, rate_override FROM employee_pay WHERE id=?", (employee_id,)).fetchone()
    if own and own["rate_override"] not in (None, "") and own["contract_basis"] in (None, "", basis):
        return to_decimal(own["rate_override"], "rate_override")
    rows = [dict(r) for r in conn.execute("SELECT * FROM rate_card WHERE active=1")]
    found = pick_rate(rows, job=job, basis=basis, on=on, quality_id=quality_id, grade=grade, loom_type=loom_type)
    return None if found is None else found["rate"]


NO_RATE = "No rate for today. Add one in Workers and Payroll → Contract Rate Card."


def quality_rates(conn: sqlite3.Connection, quality_id: str | None, on: date) -> str:
    """The Rate Card as it applies to one quality on a date, one line per job, basis, grade and loom type that the
    card tells apart. Each rate comes from `pick_rate`, so it is the one pay uses. A worker's Personal Rate
    Override belongs to the worker and is not part of this."""
    rows = [
        dict(r)
        for r in conn.execute("SELECT * FROM rate_card WHERE active=1")
        if r["quality_id"] in (None, "", quality_id)
    ]
    jobs, grades = (dict(conn.execute("SELECT code, name FROM list_item WHERE kind=?", (k,))) for k in ("job", "grade"))
    bases = dict(BASES)
    lines = []
    for job, basis in {(r["job"], r["basis"]) for r in rows}:
        mine = [r for r in rows if (r["job"], r["basis"]) == (job, basis)]
        day = on.isoformat()
        live = [r for r in mine if r["effective_from"] <= day <= (r["effective_to"] or day)]
        told_grades = {r["grade"] for r in live if r["grade"]}
        told_looms = {r["loom_type"] for r in live if r["loom_type"]}
        for grade in (None, *told_grades):
            for loom in (None, *told_looms):
                found = pick_rate(mine, job=job, basis=basis, on=on, quality_id=quality_id, grade=grade,
                                  loom_type=loom)  # fmt: skip
                if found is None:
                    continue
                grade_text = f"Grade {grades.get(grade, grade)}" if grade else None
                text = " · ".join(
                    (
                        jobs.get(job, job),
                        bases.get(basis, basis),
                        grade_text or ("Other grades" if told_grades else "All grades"),
                        loom or ("Other loom types" if told_looms else "All loom types"),
                    )
                )
                key = (jobs.get(job, job), bases.get(basis, basis), grade_text or "", loom or "")
                lines.append((key, f"{text}: Rs {found['rate']}"))
    return "\n".join(line for _, line in sorted(lines)) or NO_RATE
