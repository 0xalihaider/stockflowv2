"""Attendance (PRD v3 Part 11 §7.3, FIN-71): one entry per day, a line per worker. It posts to no book; the Salary
Sheet reads Days Present and Overtime from it. Keep in step with private.doc_attendance."""

from __future__ import annotations

import re
import sqlite3
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.pay import ATTENDANCE_STATUSES
from stockflow.services.feature_service import is_on
from stockflow.services.ops.base import ZERO, Built, Context, DocType, choice, need, number, one, s, text
from stockflow.services.settings_service import read

_TIME = re.compile(r"([01]?[0-9]|2[0-3]):[0-5][0-9]")


def saved_day(conn: sqlite3.Connection, day: date, *, skip: str = "") -> dict[str, Any] | None:
    """(id, doc_no) of the day's attendance."""
    return one(
        conn,
        "SELECT id, doc_no FROM document_live WHERE doc_type='attendance' AND doc_date=? AND id <> ?",
        day.isoformat(),
        skip,
    )


def month_totals(conn: sqlite3.Connection, employee_id: str, month: date) -> tuple[Decimal, Decimal] | None:
    """(Days Present, Overtime Hours) of the month `month` falls in. None = the switch is off, or nothing was
    marked: both are then typed on the Salary Sheet."""
    if not is_on(conn, "attendance_register"):
        return None
    values = read(conn, "attendance_day_values")
    rows = conn.execute(
        "SELECT l.value ->> 'attendance_status', l.value ->> 'ot_hours' FROM document_live AS d, "
        "json_each(d.data, '$.lines') AS l WHERE d.doc_type='attendance' AND substr(d.doc_date, 1, 7) = ? "
        "AND l.value ->> 'employee_id' = ?",
        (month.isoformat()[:7], employee_id),
    ).fetchall()
    if not rows:
        return None
    days = sum((Decimal(values[status]) for status, _ in rows), ZERO)
    return days, sum((Decimal(str(hours)) for _, hours in rows if hours), ZERO)


def _time(line: dict[str, Any], name: str) -> str:
    value = text(line, name)
    if value and not _TIME.fullmatch(value):
        raise ValidationError(name, "enter a time as HH:MM")
    return value.zfill(5) if value else ""


class Attendance(DocType):
    name, title, menu = "attendance", "Attendance", "payroll.attendance"

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        count = ctx.conn.execute(
            "SELECT count(*) FROM document WHERE doc_type='attendance' AND doc_date=?", (ctx.on.isoformat(),)
        ).fetchone()[0]
        return f"ATT-{ctx.on.isoformat()}" + (f"-{count + 1}" if count else "")

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        if ctx.old and ctx.old["doc_date"] != ctx.on.isoformat():
            raise ValidationError("date", "cannot change: cancel this day and enter the other")
        other = saved_day(ctx.conn, ctx.on, skip=ctx.doc_id)
        if other:
            raise ValidationError("date", f"this day is already entered as {other['doc_no']}: edit that one")
        lines: list[dict[str, Any]] = []
        for line in data.get("lines") or []:
            worker = need(ctx.conn, "employee", line.get("employee_id"), "employee_id")
            if any(x["employee_id"] == worker["id"] for x in lines):
                raise ValidationError("employee_id", f"{worker['name']} is listed twice")
            hours = number(line, "ot_hours", default=0)
            if hours > 24:
                raise ValidationError("ot_hours", "a day has 24 hours")
            lines.append(
                {
                    "employee_id": worker["id"],
                    "attendance_status": choice(line, "attendance_status", ATTENDANCE_STATUSES, "Present"),
                    "in_time": _time(line, "in_time"),
                    "out_time": _time(line, "out_time"),
                    "ot_hours": s(hours),
                }
            )
        if not lines:
            raise ValidationError("lines", "mark at least one worker")
        return Built({"date": ctx.on.isoformat(), "lines": lines}, lambda p: None)
