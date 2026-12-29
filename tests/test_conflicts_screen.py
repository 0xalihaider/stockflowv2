"""The Sync Conflicts screen (SYNC-08, SYNC-16): reason, author, time, the other PC's version; resend and cancel."""

import pytest
from PySide6.QtWidgets import QMessageBox
from test_conflicts import OWNER, Refusing, _document, _refuse, party, refused, statuses
from test_convergence import Server, sync

from stockflow.domain.session import Session
from stockflow.services import permission_service
from stockflow.services.conflict_service import ConflictService
from stockflow.services.party_service import PartyService
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.conflicts import ConflictsDialog


@pytest.fixture(autouse=True)
def confirmed(monkeypatch):
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)


def cells(table):
    model = table.model()
    return [[model.index(r, c).data() for c in range(model.columnCount())] for r in range(model.rowCount())]


def clash(qtbot, conn, db_path):
    """Both PCs edited the same party; the other one reached the server first."""
    server = Server()
    pid = PartyService(conn, OWNER).create(party("Alpha", "Lahore"))
    sync(qtbot, db_path, server)
    server.change_id += 1
    server.parties[pid].update(party_name="Theirs", city="Karachi", version=2, change_id=server.change_id)
    PartyService(conn, OWNER).update(pid, party("Mine", "Lahore"))
    sync(qtbot, db_path, server)
    return server, pid


def test_shows_reason_author_time_and_the_other_pcs_version(qtbot, conn, db_path):
    permission_service.save_session(conn, Session("u1", "Saad Owner", "owner", OWNER.permissions))
    clash(qtbot, conn, db_path)
    dialog = ConflictsDialog(conn, OWNER)
    qtbot.addWidget(dialog)

    [row] = cells(dialog.table)
    assert row[:4] == ["Party: Mine", "Conflict", "changed on another computer", "Saad Owner"] and row[4]
    detail = {line[0]: line[1:] for line in cells(dialog.detail)}
    assert detail["Party Name"] == ["Mine", "Theirs"] and detail["City"] == ["Lahore", "Karachi"]


def test_resend_from_the_screen(qtbot, conn, db_path):
    server, pid = clash(qtbot, conn, db_path)
    dialog = ConflictsDialog(conn, OWNER)
    qtbot.addWidget(dialog)
    dialog.resend_btn.click()
    assert "reason" in dialog.message.text() and len(cells(dialog.table)) == 1  # a reason is required

    dialog.reason.setText("mine is right")
    with qtbot.waitSignal(dialog.resolved):
        dialog.resend_btn.click()
    assert cells(dialog.table) == [] and not dialog.resend_btn.isEnabled()
    server.parties[pid]["version"] = 1  # this fake names no version in a clash: let the resend land
    sync(qtbot, db_path, server)
    assert server.parties[pid]["party_name"] == "Mine"


def test_cancel_from_the_screen_asks_first(qtbot, conn, db_path, monkeypatch):
    refused(qtbot, conn, db_path)
    dialog = ConflictsDialog(conn, OWNER)
    qtbot.addWidget(dialog)
    dialog.reason.setText("duplicate")
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.No)
    dialog.cancel_btn.click()
    assert statuses(conn) == ["rejected"]
    monkeypatch.setattr(QMessageBox, "question", lambda *args: QMessageBox.StandardButton.Yes)
    dialog.cancel_btn.click()
    assert statuses(conn) == ["cancelled"] and cells(dialog.table) == []


def test_status_bar_link_is_for_the_owner_when_something_needs_attention(qtbot, conn, db_path):
    window = MainWindow(conn, OWNER)
    qtbot.addWidget(window)
    window.on_sync_status({"online": True})
    assert window.conflicts_btn.isHidden()

    server = Refusing()
    server.refuse = {"Bad"}
    PartyService(conn, OWNER).create(party("Bad"))
    window.on_sync_status(sync(qtbot, db_path, server))
    assert not window.conflicts_btn.isHidden() and window.conflicts_btn.text() == "Sync conflicts (1)"
    window.conflicts_btn.click()
    window.conflicts_dialog.reason.setText("no")
    window.conflicts_dialog.cancel_btn.click()
    assert window.conflicts_btn.isHidden()

    other = MainWindow(conn, Session.builtin("manager", "u2"))
    qtbot.addWidget(other)
    PartyService(conn, OWNER).create(party("Bad"))
    other.on_sync_status(sync(qtbot, db_path, server))
    assert other.conflicts_btn.isHidden() and ConflictService(conn, OWNER).list_open()


def test_sync08_the_screen_lists_a_held_entry_and_offers_no_action_on_it(qtbot, conn):
    sale = _document(conn, "sale")
    _document(conn, "return", [sale])
    _refuse(conn, sale)
    dialog = ConflictsDialog(conn, OWNER)
    qtbot.addWidget(dialog)

    assert [row["status"] for row in dialog._rows] == ["Refused", "Waiting for Sale: sale"]
    dialog.table.selectRow(1)
    assert not dialog.resend_btn.isEnabled() and not dialog.cancel_btn.isEnabled()
