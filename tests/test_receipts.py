"""A receipt attached on one PC, opened on another (SYNC-15, PERM-02)."""

import hashlib
import uuid

import pytest
from ops_support import OWNER
from PySide6.QtGui import QColor, QImage
from PySide6.QtWidgets import QDialog, QWidget

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services import detail_service, receipts
from stockflow.services.party_service import PartyService
from stockflow.sync.engine import ReceiptUnavailable, TransientError
from stockflow.ui.pages.detail_view import DetailView


class Server:
    def __init__(self):
        self.files: dict[str, bytes] = {}
        self.downloads = 0
        self.refused = False

    def attachment_paths(self, record_id, *, as_user):
        return [] if self.refused else [p for p in self.files if record_id in p]

    def download(self, path, *, as_user=None):
        if self.refused or path not in self.files:
            raise ReceiptUnavailable
        self.downloads += 1
        return self.files[path]


@pytest.fixture
def conn(tmp_path):
    conn = connect(tmp_path / "pc2.sqlite3")
    migrate(conn, tmp_path / "backups")
    yield conn
    conn.close()


def put(server, record_id, data, kind="party"):
    path = f"{kind}/{record_id}/{hashlib.sha256(data).hexdigest()}.webp"
    server.files[path] = data
    return path


def webp(tmp_path):
    image = QImage(40, 30, QImage.Format.Format_RGB32)
    image.fill(QColor("#336699"))
    target = tmp_path / "source.webp"
    assert image.save(str(target))
    return target.read_bytes()


def test_a_file_is_downloaded_once_then_listed_and_opened_offline(conn, tmp_path):
    server, record = Server(), str(uuid.uuid4())
    path = put(server, record, b"a receipt")
    assert receipts.remote_paths(server, record, "u1") == [path]
    file = receipts.download(server, tmp_path / "store", path, "u1")
    receipts.remember(conn, path, file)
    receipts.remember(conn, path, file)
    assert receipts.download(server, tmp_path / "store", path, "u1") == file and server.downloads == 1
    listed = detail_service._attachments(conn, record)
    assert [(a.status, a.remote, a.path) for a in listed] == [("Uploaded", path, str(file))]
    assert file.read_bytes() == b"a receipt" and not list(file.parent.glob("*.part"))


def test_a_damaged_or_refused_file_is_not_kept(tmp_path):
    server, record = Server(), str(uuid.uuid4())
    path = put(server, record, b"a receipt")
    server.files[path] = b"cut short"
    with pytest.raises(ValidationError, match="damaged"):
        receipts.download(server, tmp_path / "store", path, "u1")
    server.refused = True
    with pytest.raises(ReceiptUnavailable):
        receipts.download(server, tmp_path / "store", path, "u1")
    assert not receipts.cached(tmp_path / "store", path).exists()
    for bad in ("../outside.webp", f"party/{record}/name.exe"):
        with pytest.raises(ValidationError):
            receipts.download(server, tmp_path / "store", bad, "u1")


def test_paths_of_another_record_are_ignored():
    class Odd(Server):
        def attachment_paths(self, record_id, *, as_user):
            return [f"party/{uuid.uuid4()}/{'a' * 64}.webp", "../../x"]

    assert receipts.remote_paths(Odd(), str(uuid.uuid4()), "u1") == []


def test_the_detail_view_lists_and_opens_a_file_from_the_server(qtbot, conn, tmp_path):
    record = PartyService(conn, OWNER).create({"party_name": "TEST", "party_type": "Company", "roles": ["Buyer"]})
    record_id = record if isinstance(record, str) else record["id"]
    server = Server()
    put(server, record_id, webp(tmp_path))
    main = QWidget()
    main.gateway, main.attachments = server, tmp_path / "store"
    qtbot.addWidget(main)
    ref = detail_service.Ref("party", record_id)
    view = DetailView(conn, OWNER, lambda n: ref if n == 0 else None, parent=main)
    qtbot.waitUntil(lambda: view.files.rowCount() == 1)
    assert view.files.item(0, 2).text() == "On the server" and server.downloads == 0  # not fetched until asked
    view.open_attachment(0)
    qtbot.waitUntil(lambda: view.files.item(0, 2).text() == "Uploaded")
    assert server.downloads == 1 and any(d.windowTitle().endswith(".webp") for d in view.findChildren(QDialog))
    view.open_attachment(0)
    assert server.downloads == 1


def test_offline_the_downloaded_file_is_still_listed_and_opens(qtbot, conn, tmp_path):
    record = PartyService(conn, OWNER).create({"party_name": "TEST", "party_type": "Company", "roles": ["Buyer"]})
    record_id = record if isinstance(record, str) else record["id"]
    server = Server()
    path = put(server, record_id, webp(tmp_path))
    receipts.remember(conn, path, receipts.download(server, tmp_path / "store", path, "u1"))

    class Offline(Server):
        def attachment_paths(self, record_id, *, as_user):
            raise TransientError("cannot reach server")

    main = QWidget()
    main.gateway, main.attachments = Offline(), tmp_path / "store"
    qtbot.addWidget(main)
    ref = detail_service.Ref("party", record_id)
    view = DetailView(conn, OWNER, lambda n: ref if n == 0 else None, parent=main)
    qtbot.waitUntil(lambda: "only files on this PC" in view.message.text())
    view.open_attachment(0)
    assert view.files.rowCount() == 1 and view.findChildren(QDialog)
