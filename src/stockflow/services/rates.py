"""Which contract rate applies (PRD Part 11 §7.2). Earnings store the rate they used, so a later change of the
card never rewrites them (CC-54)."""

from __future__ import annotations

import sqlite3
from datetime import date
from decimal import Decimal

from stockflow.domain.money import to_decimal
from stockflow.domain.pay import pick_rate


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
