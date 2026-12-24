"""Acceptance tests of the Phase PF steps left untested (ROADMAP PF-10 to PF-12, PF-18, PF-20 to PF-22).
PF-19 is proven by test_approval_requests.py and zz_approval_request_test.sql."""

import re
import subprocess
import sys
from dataclasses import replace
from pathlib import Path

import pytest
from ops_support import OWNER, World
from PySide6.QtWidgets import QMessageBox
from test_approval_requests import doc, request, rule  # noqa: F401
from test_integrity import BREAKS
from test_users_page import FakeAdmin

from stockflow.domain import field_help
from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services import field_help_service as helps
from stockflow.ui.field_help import ScreenHelp
from stockflow.ui.pages.approvals import ApprovalsPage
from stockflow.ui.pages.field_help import FieldHelpPage
from stockflow.ui.pages.integrity_check import IntegrityCheckPage

ROOT = Path(__file__).resolve().parents[1]
KEY = "party.party_name"


# -- PF-10, PF-12: the release check -------------------------------------------------------------------------------
def test_cc73_every_field_key_has_english_and_urdu():
    assert field_help.missing() == {}
    done = subprocess.run([sys.executable, "-I", "tools/check_help_text.py"], cwd=ROOT, capture_output=True, text=True)
    assert done.returncode == 0, done.stdout


def test_cc73_one_key_without_urdu_is_reported():
    broken = dict(field_help.DEFAULTS) | {KEY: replace(field_help.DEFAULTS[KEY], urdu=" ")}
    assert field_help.missing(broken) == {KEY: ["Urdu"]}


@pytest.mark.parametrize("name", [".github/workflows/ci.yml", "RELEASE_CHECKLIST.md"])
def test_cc73_the_check_is_wired_into_the_release(name):
    assert "tools/check_help_text.py" in (ROOT / name).read_text(encoding="utf-8")


# -- PF-11: the Field Help page ------------------------------------------------------------------------------------
def select(page, key):
    for row in range(page.model.rowCount()):
        if page.model.row(row)["key"] == key:
            page.table.selectRow(row)
            page.table.setCurrentIndex(page.model.index(row, 0))
            return
    while page.model.canFetchMore():
        page.model.fetchMore()
        return select(page, key)
    raise AssertionError(f"{key} not listed")


def test_pf11_owner_edits_and_resets_a_text(qtbot, conn, monkeypatch):
    page = FieldHelpPage(conn, OWNER)
    qtbot.addWidget(page)
    shipped = helps.entry(conn, KEY).english
    dialog = page.editor(KEY)
    dialog.boxes["english"].setPlainText("Changed by the owner.")
    from PySide6.QtWidgets import QDialogButtonBox

    dialog.findChild(QDialogButtonBox).button(QDialogButtonBox.StandardButton.Save).click()
    assert helps.entry(conn, KEY).english == "Changed by the owner."
    select(page, KEY)
    monkeypatch.setattr(QMessageBox, "question", lambda *a: QMessageBox.StandardButton.Yes)
    page.reset_btn.click()
    assert helps.entry(conn, KEY).english == shipped


def test_pf11_missing_filter_lists_a_key_without_urdu(qtbot, conn, monkeypatch):
    monkeypatch.setitem(field_help.DEFAULTS, KEY, replace(field_help.DEFAULTS[KEY], urdu=""))
    page = FieldHelpPage(conn, OWNER)
    qtbot.addWidget(page)
    page.missing_only.setChecked(True)
    assert [page.model.row(i)["key"] for i in range(page.model.rowCount())] == [KEY]


@pytest.mark.parametrize("role", ["manager", "accountant", "viewer"])
def test_pf11_other_roles_get_nothing(qtbot, conn, role):
    page = FieldHelpPage(conn, Session.builtin(role, "u9"))
    qtbot.addWidget(page)
    assert page.model.rowCount() == 0 and not page.edit_btn.isEnabled()


# -- PF-18: the Integrity Check page ---------------------------------------------------------------------------------
def test_pf18_a_failure_is_shown_and_its_record_opens(qtbot, conn, monkeypatch):
    from stockflow.ui.pages import integrity_check

    world = World(conn)
    world.chain_to_loom()
    BREAKS["stock_never_negative"](world)
    conn.commit()
    page = IntegrityCheckPage(conn, OWNER)
    qtbot.addWidget(page)
    page.local_btn.click()
    qtbot.waitUntil(lambda: page.local_btn.isEnabled(), timeout=20000)
    assert page.status.text().startswith("Fail")
    rows = [page.model.row(i) for i in range(page.model.rowCount())]
    index = next(i for i, r in enumerate(rows) if r["result"] == "Fail" and r.get("ref"))
    opened = []
    monkeypatch.setattr(integrity_check, "show_detail", lambda *a, **k: opened.append(a))
    page.table.clicked.emit(page.model.index(index, 0))
    assert opened


# -- PF-20: the Approvals queue --------------------------------------------------------------------------------------
@pytest.mark.parametrize(("button", "status"), [("approve_btn", "active"), ("reject_btn", "cancelled")])
def test_cc71_the_owner_decides_from_the_queue(qtbot, conn, rule, button, status):  # noqa: F811
    world = World(conn)
    entry = request(world)
    page = ApprovalsPage(conn, OWNER)
    qtbot.addWidget(page)
    assert page.model.rowCount() == 1 and page.model.row(0)["request"] == "Large expense"
    getattr(page, button).click()  # no reason yet
    assert doc(conn, entry)["status"] == "pending" and page.message.text()
    page.reason.setText("checked")
    getattr(page, button).click()
    assert doc(conn, entry)["status"] == status and page.model.rowCount() == 0


def test_cc71_the_queue_is_empty_for_other_roles(qtbot, conn, rule):  # noqa: F811
    request(World(conn))
    page = ApprovalsPage(conn, Session.builtin("manager", "m1"))
    qtbot.addWidget(page)
    assert page.model.rowCount() == 0 and not page.approve_btn.isEnabled()


# -- PF-21: linked employee and language ---------------------------------------------------------------------------
def test_pf21_owner_links_an_employee_and_sets_urdu(qtbot, conn):
    from stockflow.services.user_admin_service import UserAdminService

    server = FakeAdmin()
    server.call_rpc = lambda rpc, params, **kw: server.calls.append((rpc, params)) or {"status": "applied"}
    UserAdminService(server).set_profile("u2", "e1", "ur", "ur_first", "asked")
    rpc, params = server.calls[-1]
    assert rpc == "sf_admin_set_user_profile"
    assert (params["p_linked_employee"], params["p_label_language"]) == ("e1", "ur")


def test_pf21_labels_switch_for_that_user_only(conn):
    urdu = ScreenHelp(conn, replace(OWNER, label_language="ur"), "quality")
    english = ScreenHelp(conn, OWNER, "quality")
    name = next(n for n in ("epi", "ppi", "bags") if urdu.label(n, n) != n)
    assert english.label(name, name) == name
    assert re.search("[؀-ۿ]", urdu.label(name, name))


# -- PF-22: edit safety ----------------------------------------------------------------------------------------------
def test_cc69_the_second_edit_is_refused_with_name_and_time(conn):
    world = World(conn, replace(OWNER, full_name="First Person"))
    world.bora()
    row = world.svc.entries("bora_entry")[0]
    revision = world.svc.get(row["id"])["revision"]
    data = world.svc.get(row["id"])["data"]
    world.svc.save("bora_entry", data, doc_id=row["id"], reason="one", based_on=revision, accept_warnings=True)
    with pytest.raises(ValidationError, match=r"changed by First Person at \d\d-\d\d-\d{4} \d\d:\d\d"):
        world.svc.save("bora_entry", data, doc_id=row["id"], reason="two", based_on=revision, accept_warnings=True)
    with pytest.raises(ValidationError, match="changed by First Person"):
        world.svc.cancel(row["id"], "no", based_on=revision)


ENTRY_TABLES = "document|stock_movement|ledger_line|cash_line|bill|bill_allocation|worker_line|audit_log"


def test_cc74_no_service_or_rpc_deletes_an_entry():
    delete = re.compile(rf"delete\s+from\s+(?:(?:public|private)\.)?(?:{ENTRY_TABLES})\b", re.IGNORECASE)
    files = [*ROOT.glob("src/stockflow/**/*.py"), *ROOT.glob("supabase/migrations/*.sql")]
    files += ROOT.glob("src/stockflow/infrastructure/db/migrations/*.sql")
    found = [f.name for f in files if delete.search(f.read_text(encoding="utf-8"))]
    assert found == [] and len(files) > 100
