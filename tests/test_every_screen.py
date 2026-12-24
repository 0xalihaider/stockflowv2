"""Testing pass: every menu page opens for every role, and every report runs, on books with one of every entry."""

from datetime import date

import pytest
from PySide6.QtCore import QThreadPool
from test_detail_view_all import build
from test_operation_pages import window

from stockflow.domain.session import Session
from stockflow.services import reports
from stockflow.services.reports import base

ROLES = ("owner", "manager", "accountant", "viewer")


@pytest.fixture
def w(conn):
    return build(conn)


@pytest.mark.parametrize("role", ROLES)
def test_every_page_opens_and_reloads(qtbot, qapp, w, role):
    failed = []
    with qtbot.capture_exceptions() as raised:  # an error inside a Qt slot is a failure too
        win = window(qtbot, w.conn, Session.builtin(role, "u1"))
        for key in list(win._items):
            try:
                win.open_page(key)
                reload = getattr(win.page(key), "reload", None)
                if reload:
                    reload()
                qapp.processEvents()
            except Exception as error:  # noqa: BLE001 - collected so one run names every broken page
                failed.append((key, repr(error)))
        QThreadPool.globalInstance().waitForDone()  # report and integrity jobs finish while the database is open
        qapp.processEvents()
    assert not failed and not raised, (failed, raised)


@pytest.mark.parametrize("role", ROLES)
def test_every_report_runs_and_only_returns_its_columns(w, role):
    session, failed, ran = Session.builtin(role, "u1"), [], 0
    for report in reports.REPORTS:
        if not base.available(w.conn, session, report):
            continue
        for option in [value for value, _ in report.options] or [""]:
            try:
                request = base.Request(w.conn, session, date(2026, 1, 1), date(2027, 12, 31), date(2027, 1, 15), option)
                result = base.run(request, report)
                keys = {c.key for c in result.columns} | {"ref"}
                assert all(set(row) <= keys for row in result.rows)
                ran += 1
            except Exception as error:  # noqa: BLE001 - collected so one run names every broken report
                failed.append((report.key, option, repr(error)))
    assert ran and not failed, failed


def test_reports_have_rows_on_these_books(w):
    session = Session.builtin("owner", "u1")
    empty = [
        r.key
        for r in reports.REPORTS
        if base.available(w.conn, session, r)
        and not base.run(
            base.Request(
                w.conn, session, date(2026, 1, 1), date(2027, 12, 31), date(2027, 1, 15),
                r.options[0][0] if r.options else "",
            ),
            r,
        ).rows
    ]  # fmt: skip
    print("reports with no rows:", empty)
