"""Acceptance tests of Phase 12, Settings and Audit Log (ROADMAP P12-01 to P12-07). The server halves are
audit_test.sql, zz_audit_v3_test.sql, settings_test.sql and zz_permission_matrix_test.sql; the matrix in the app is
test_permission_matrix.py."""

from datetime import date

import pytest
from ops_support import OWNER
from test_accept_op import on
from test_accept_s8 import ACCOUNTANT, MANAGER, Books, expense

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.session import Session
from stockflow.domain.settings import DEFAULTS, RETIRED
from stockflow.services import audit_log, reports
from stockflow.services.letterhead import letterhead
from stockflow.services.ops import DocumentService
from stockflow.services.settings_service import SettingsService, read
from stockflow.ui.pages import settings as page_module
from stockflow.ui.pages.audit_log import AuditLogPage
from stockflow.ui.pages.settings import SettingsPage, logo_url

VIEWER = Session.builtin("viewer", "v1")


def settings_page(qtbot, conn, session=OWNER):
    page = SettingsPage(conn, session)
    qtbot.addWidget(page)
    page.reload()
    return page


def test_p1201_to_p1203_the_page_shows_every_setting_and_saves_nothing_untouched(qtbot, conn):
    page = settings_page(qtbot, conn)
    shown = {key for _, specs in page_module._TABS for key, _, _ in specs}
    assert shown <= set(DEFAULTS), shown - set(DEFAULTS)
    page.save()
    assert page.message.text() == "0 settings saved."
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


def prints(head):
    """The stored logo decodes in this Qt build, so it reaches paper."""
    from PySide6.QtCore import QByteArray
    from PySide6.QtGui import QImage

    url = head.split("data:image/webp;base64,")[1].split("'")[0]
    return not QImage.fromData(QByteArray.fromBase64(url.encode("ascii"))).isNull()


def test_p1201_factory_details_head_the_reports(qtbot, conn, tmp_path):
    from PySide6.QtGui import QColor, QImage

    picture = QImage(800, 400, QImage.Format.Format_RGB32)
    picture.fill(QColor("red"))
    picture.save(str(tmp_path / "logo.png"))
    page = settings_page(qtbot, conn)
    for key, value in (("factory_name", "Example Weaving"), ("factory_address", "Faisalabad"), ("factory_ntn", "123"),
                       ("factory_logo", logo_url(str(tmp_path / "logo.png")))):  # fmt: skip
        page.editors[key][0](value)
    page.save()
    assert page.message.text() == "4 settings saved.", page.message.text()
    head = str(letterhead(conn))
    assert all(text in head for text in ("Example Weaving", "Faisalabad", "123", "data:image/webp"))
    assert prints(head)


def test_p1202_each_v3_value_changes_what_reads_it(qtbot, conn):
    page = settings_page(qtbot, conn)
    page.editors["large_expense_approval_above"][0]("10")
    page.editors["rounding"][0]({"money": 0, "lbs": 2, "meters": 1, "pieces": 0})
    page.save()
    assert page.message.text() == "2 settings saved.", page.message.text()
    b = Books(conn)
    held = expense(b, "20", DocumentService(conn, MANAGER))
    assert b.svc.get(held)["status"] == "pending"
    from stockflow.domain import money

    try:
        assert money.display(__import__("decimal").Decimal("12.4")) == "12"
    finally:
        money.set_places(DEFAULTS["rounding"])


def test_p1203_prefixes_apply_to_new_entries_only(qtbot, conn):
    b = Books(conn)
    old = expense(b)
    page = settings_page(qtbot, conn)
    for row in range(page.prefixes.rowCount()):
        key = page.prefixes.item(row, 0).data(256)
        if key in RETIRED:
            assert (
                not page.prefixes.item(row, 1).flags() & __import__("PySide6.QtCore").QtCore.Qt.ItemFlag.ItemIsEditable
            )
        if key == "expense":
            page.prefixes.item(row, 1).setText("XP-")
    page.save()
    assert b.svc.get(old)["doc_no"].startswith("EX-"), page.message.text()
    assert b.svc.get(expense(b))["doc_no"].startswith("XP-")


@pytest.mark.parametrize("session", [MANAGER, ACCOUNTANT, VIEWER], ids=lambda s: s.role)
def test_p1201_only_the_owner_may_save(qtbot, conn, session):
    assert not settings_page(qtbot, conn, session).save_btn.isEnabled()
    with pytest.raises(PermissionDenied):
        SettingsService(conn, session).set("factory_name", "x")


def test_p1204_a_manager_edits_own_entry_of_today_only_when_allowed(conn):
    b = Books(conn)
    svc = DocumentService(conn, MANAGER)
    mine = expense(b, "10", svc, date=date.today())
    theirs = expense(b, "10", date=date.today())
    change = lambda doc: svc.save("expense", svc.get(doc)["data"] | {"amount": "11"}, doc_id=doc, reason="fix",  # noqa: E731
                                  accept_warnings=True)  # fmt: skip
    with pytest.raises(PermissionDenied):
        change(mine)
    SettingsService(conn, OWNER).set("manager_edit_own_same_day", True)
    change(mine)
    with pytest.raises(PermissionDenied):
        change(theirs)
    conn.execute("UPDATE document SET created_at='2026-01-01T10:00:00+00:00' WHERE id=?", (mine,))
    with pytest.raises(PermissionDenied):
        change(mine)
    assert read(conn, "manager_edit_own_same_day")


def test_p1205_p1206_the_log_lists_what_was_done_with_old_and_new(qtbot, conn):
    b = Books(conn)
    doc = expense(b, "10")
    b.save("expense", b.data(doc) | {"amount": "12"}, doc_id=doc, reason="typed wrong")
    b.svc.cancel(doc, "not ours")
    page = AuditLogPage(conn, OWNER)
    qtbot.addWidget(page)
    page.date_from.editor.setDate(__import__("PySide6.QtCore").QtCore.QDate(2026, 1, 1))
    page.reload()
    mine = [r for r in page.rows if r["module"] == "expense" or r["module"] == "document" and "EX-" in r["entry"]]
    mine = mine or [r for r in page.rows if r["entry"].startswith("EX-")]
    assert {r["action"] for r in mine} >= {"Created", "Edited", "Cancelled"}, [(r["module"], r["action"]) for r in mine]
    edit = next(r for r in mine if r["action"] == "Edited")
    assert "10" in edit["old"] and "12" in edit["new"] and edit["reason"] == "typed wrong"
    from PySide6.QtWidgets import QTableView

    assert page.table.editTriggers() == QTableView.EditTrigger.NoEditTriggers


@pytest.mark.parametrize("session,shown", [(OWNER, True), (ACCOUNTANT, True), (MANAGER, False), (VIEWER, False)],
                         ids=lambda x: getattr(x, "role", str(x)))  # fmt: skip
def test_p1206_who_reads_the_log(qtbot, conn, session, shown):
    assert session.permissions.can("admin.audit_log", "view") is shown
    if not shown:
        with pytest.raises(PermissionDenied):
            audit_log.local_rows(conn, session, date(2026, 1, 1), date.today(), "")


def test_p1207_every_report_group_is_a_permission(conn):
    on(conn, "processing")
    assert all(OWNER.permissions.can(f"reports.{r.group}", "view") for r in reports.REPORTS)
