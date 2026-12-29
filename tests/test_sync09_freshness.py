"""SYNC-09 (bug register): a record not downloaded yet must not look like one that does not exist."""

import pytest
from PySide6.QtWidgets import QTableView
from test_sync_worker import Gateway

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref, detail
from stockflow.sync.engine import PullRefused
from stockflow.sync.worker import SyncWorker
from stockflow.ui.forms import DropdownField
from stockflow.ui.list_view import ListView
from stockflow.ui.main_window import MainWindow
from stockflow.ui.rows_model import RowsModel

OWNER = Session.builtin("owner", "u1")


class Parties(Gateway):
    refuse = False

    def pull(self, rpc, params):
        if self.refuse and rpc == "sf_pull_parties":
            raise PullRefused("broken")
        return []


def download(qtbot, db_path, gateway):
    worker = SyncWorker(db_path, gateway, interval_s=3600)
    with qtbot.waitSignal(worker.status):
        worker.start()
    worker.stop()


def empty_list(qtbot, rows=()):
    data = list(rows)
    model = RowsModel([("name", "Name")], lambda off, lim: data[off : off + lim])
    table = QTableView()
    table.setModel(model)
    view = ListView(table, title="Parties")
    qtbot.addWidget(view)
    qtbot.waitUntil(lambda: not view.totals_label.text().startswith("Loading"))
    return view


def picker(qtbot, options=()):
    field = DropdownField(list(options))
    qtbot.addWidget(field)
    return field.editor


@pytest.fixture
def window(qtbot, conn):
    main = MainWindow(conn, OWNER)
    qtbot.addWidget(main)
    return main


def test_with_nothing_downloaded_an_empty_list_and_picker_say_so(qtbot, window):
    assert "No full download from the server yet" in empty_list(qtbot).totals_label.text()
    combo = picker(qtbot)
    assert combo.placeholderText() == "Nothing downloaded yet"
    assert "No full download" in combo.toolTip()


def test_after_a_download_they_say_how_old_the_copy_is(qtbot, window, db_path):
    download(qtbot, db_path, Parties())
    assert "Last full download: " in empty_list(qtbot).totals_label.text()
    combo = picker(qtbot)
    assert combo.placeholderText().startswith("None as of ")
    assert "Last full download: " in combo.toolTip()


def test_a_failed_stream_does_not_make_the_copy_look_newer(qtbot, window, db_path, conn):
    gateway = Parties()
    gateway.refuse = True
    download(qtbot, db_path, gateway)
    assert "No full download from the server yet" in empty_list(qtbot).totals_label.text()

    download(qtbot, db_path, Parties())
    conn.execute("UPDATE app_setting SET value='2026-01-05T06:00:00+00:00' WHERE key='last_synced_at'")
    download(qtbot, db_path, gateway)
    assert "05-01-2026" in picker(qtbot).toolTip()


def test_a_search_that_finds_nothing_says_it_and_rows_and_choices_still_work(qtbot, window):
    view = empty_list(qtbot, [{"name": "Akram Mills"}])
    assert view.totals_label.text() == "1 row"  # a list with rows is as before
    view.search.setText("zzz")
    qtbot.waitUntil(lambda: view.totals_label.text().startswith("0 rows"))
    assert "Only what is on this PC is listed" in view.totals_label.text()
    view.search.setText("akram")
    qtbot.waitUntil(lambda: view.totals_label.text() == "1 row")

    combo = picker(qtbot, [("p1", "Akram Mills")])
    assert (combo.currentIndex(), combo.count(), combo.placeholderText()) == (-1, 1, "")
    combo.setCurrentIndex(0)
    assert combo.currentData() == "p1"


def test_an_unknown_record_is_not_called_non_existent(conn):
    with pytest.raises(ValidationError, match="not on this PC"):
        detail(conn, OWNER, Ref(DOCUMENT, "another-pcs-document"))
