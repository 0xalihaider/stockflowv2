"""The report framework (PRD Part 13, BR-90, BR-91). Read only: every figure is worked out from the live books.

A report names its columns and how to build its rows. `run` checks the permission, the feature switch and the money
flags, and drops the columns that Field Visibility hides from this user. A column that is dropped is also removed from
every row, so it cannot reach the screen, the totals or an export (PERM-13).
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Iterable
from dataclasses import dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import effective
from stockflow.services.ops.base import ZERO

RANGE, AS_OF, MONTH, NO_DATE = "range", "as_of", "month", "none"
MONEY = "view_costs_profit"
PAY = "view_salaries"


@dataclass(frozen=True)
class Column:
    key: str
    title: str
    total: bool = False
    number: bool = False  # sorts and exports as a number but is not added up
    field: str = ""  # Field Visibility key "screen.name" that hides it
    flag: str = ""  # role flag needed to see it
    feature: str = ""  # dropped when this switch is off (BR-90: combined reports drop the column)


@dataclass(frozen=True)
class Request:
    conn: sqlite3.Connection
    session: Session
    start: date
    end: date
    today: date
    option: str = ""

    def between(self) -> tuple[str, str]:
        return self.start.isoformat(), self.end.isoformat()


@dataclass(frozen=True)
class Report:
    key: str
    group: str  # reports.<group> is the menu and the permission
    title: str
    columns: tuple[Column, ...]
    build: Callable[[Request], list[dict[str, Any]]]
    dated: str = RANGE
    features: tuple[str, ...] = ()  # every one must be on
    flags: tuple[str, ...] = ()
    filters: tuple[str, ...] = ()  # column keys offered as a dropdown
    options: tuple[tuple[str, str], ...] = ()  # (value, label): a choice the report needs
    enabled: Callable[[sqlite3.Connection], bool] | None = None
    note: str = ""


@dataclass
class Result:
    columns: tuple[Column, ...]
    rows: list[dict[str, Any]]


def available(conn: sqlite3.Connection, session: Session, report: Report) -> bool:
    """Shown in the list: the role has the group, the flags, and every feature is on."""
    return (
        session.permissions.can(f"reports.{report.group}", "view")
        and all(session.permissions.has_flag(flag) for flag in report.flags)
        and all(is_on(conn, key) for key in report.features)
        and (report.enabled is None or report.enabled(conn))
    )


def visible_columns(conn: sqlite3.Connection, session: Session, report: Report) -> tuple[Column, ...]:
    return tuple(
        c
        for c in report.columns
        if (not c.flag or session.permissions.has_flag(c.flag))
        and (not c.feature or is_on(conn, c.feature))
        and (not c.field or effective(conn, session, c.field).visible)
    )


def run(request: Request, report: Report) -> Result:
    session = request.session
    session.permissions.require(f"reports.{report.group}", "view")
    if not available(request.conn, session, report):
        raise PermissionDenied(f"{report.title} is not available")
    columns = visible_columns(request.conn, session, report)
    keys = {c.key for c in columns} | {"ref"}
    rows = [{k: v for k, v in row.items() if k in keys} for row in report.build(request)]
    return Result(columns, rows)


# -- shared helpers -------------------------------------------------------------------------------------------------
def dec(value: object) -> Decimal:
    return Decimal(str(value)) if value not in (None, "") else ZERO


def dmy(value: str | date | None) -> str:
    if not value:
        return ""
    day = date.fromisoformat(value) if isinstance(value, str) else value
    return f"{day:%d-%m-%Y}"


def pct(part: Decimal, whole: Decimal) -> str:
    return f"{display((part / whole * 100).quantize(Decimal('0.01')))}%" if whole else ""


def names(conn: sqlite3.Connection, table: str, column: str, key: str = "id") -> dict[Any, str]:
    """Both arguments are constants in the callers, never input."""
    return {r[0]: r[1] for r in conn.execute(f"SELECT {key}, {column} FROM {table}")}  # noqa: S608


def documents(request: Request, doc_types: Iterable[str], *, dated: bool = True) -> list[sqlite3.Row]:
    """Live documents of these types, in the date range, oldest first."""
    types = tuple(doc_types)
    marks = ",".join("?" * len(types))
    where, args = "", [*types]
    if dated:
        where = "AND doc_date BETWEEN ? AND ?"
        args += [*request.between()]
    return request.conn.execute(
        f"SELECT id, doc_type, doc_no, doc_date, party_id, data FROM document_live "  # noqa: S608
        f"WHERE doc_type IN ({marks}) {where} ORDER BY doc_date, doc_no",
        args,
    ).fetchall()


def doc_ref(doc_id: str) -> Ref:
    return Ref(DOCUMENT, doc_id)
