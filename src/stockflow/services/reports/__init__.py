"""Every report of PRD Part 13, by the menu group that shows it."""

from __future__ import annotations

from stockflow.services.reports import cost, finance, payroll, processing, production, stock, wastage
from stockflow.services.reports.base import Report

REPORTS: tuple[Report, ...] = (
    *production.REPORTS,
    *stock.REPORTS,
    *wastage.REPORTS,
    *processing.REPORTS,
    *finance.REPORTS,
    *payroll.REPORTS,
    *cost.REPORTS,
)


def in_group(group: str) -> tuple[Report, ...]:
    return tuple(r for r in REPORTS if r.group == group)
