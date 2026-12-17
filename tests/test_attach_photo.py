"""The shared Photo field: attach, preview, save offline, upload later (SYNC-14)."""

import uuid

from PySide6.QtWidgets import QFileDialog
from test_images import jpeg
from test_uploads import Server

from stockflow.infrastructure.db.connection import transaction
from stockflow.sync.uploads import upload_pending
from stockflow.ui.attach_photo import AttachPhoto


def field(qtbot, tmp_path):
    widget = AttachPhoto(tmp_path / "store")
    qtbot.addWidget(widget)
    return widget


def test_attach_preview_save_offline_and_upload_later(qtbot, conn, tmp_path, monkeypatch):
    source = jpeg(tmp_path / "bill.jpg", 2000, 1000)
    monkeypatch.setattr(QFileDialog, "getOpenFileName", lambda *a: (str(source), ""))
    widget = field(qtbot, tmp_path)
    with qtbot.waitSignal(widget.changed, check_params_cb=lambda: not widget.busy):
        widget.choose_btn.click()
    assert not widget.preview.pixmap().isNull() and widget.preview.pixmap().width() <= 240
    assert not widget.remove_btn.isHidden()

    record = str(uuid.uuid4())
    with transaction(conn):  # the screen's Save; no network anywhere
        widget.queue(conn, entity="bora_entry", entity_id=record, author_id="u1")
    widget.clear()
    assert conn.execute("SELECT status FROM attachment").fetchone()[0] == "pending" and widget.file is None

    server = Server()
    assert upload_pending(conn, server) == 1 and len(server.attached) == 1


def test_a_pdf_shows_its_name_and_can_be_removed(qtbot, tmp_path):
    source = tmp_path / "slip.pdf"
    source.write_bytes(b"%PDF-1.7")
    widget = field(qtbot, tmp_path)
    widget.attach(source)
    qtbot.waitUntil(lambda: not widget.busy)
    assert widget.preview.text() == "PDF attached: slip.pdf"
    widget.remove_btn.click()
    assert widget.file is None and widget.preview.text() == "No photo" and widget.remove_btn.isHidden()


def test_a_bad_file_is_explained_and_nothing_is_queued(qtbot, conn, tmp_path):
    source = tmp_path / "notes.jpg"
    source.write_text("not a picture")
    widget = field(qtbot, tmp_path)
    widget.attach(source)
    qtbot.waitUntil(lambda: not widget.busy)
    assert "not a picture" in widget.preview.text() and widget.file is None
    with transaction(conn):
        widget.queue(conn, entity="bora_entry", entity_id=str(uuid.uuid4()), author_id="u1")
    assert conn.execute("SELECT count(*) FROM attachment").fetchone()[0] == 0
