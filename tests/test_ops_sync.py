"""Documents on their way to and from the server: results, refusals, conflicts, downloads, photos (P5-04, P5-05)."""

from datetime import date

import pytest
from ops_support import OWNER, World, legacy_gatepasses

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db.connection import connect, transaction
from stockflow.infrastructure.db.migrations import migrate
from stockflow.infrastructure.images import prepare
from stockflow.services import books
from stockflow.services.conflict_service import ConflictService
from stockflow.services.ops import STREAM, DocumentService
from stockflow.services.ops import service as documents
from stockflow.sync import uploads
from stockflow.sync.engine import SyncEngine
from stockflow.sync.pull import pull_stream
from stockflow.sync.worker import APPLIERS


class Server:
    def __init__(self):
        self.calls, self.answers, self.objects = [], [], []

    def call_rpc(self, rpc, params, *, as_user=None):
        self.calls.append((rpc, params["payload"]))
        if rpc == "sf_save_document" and self.answers:
            return self.answers.pop(0)
        return {"status": "applied", "version": params["payload"].get("base_version", 0) + 1}

    def upload(self, path, data, content_type, *, as_user):
        self.objects.append(path)


def push(conn, server):
    return SyncEngine(conn, server, APPLIERS).run_once()


@pytest.fixture
def w(conn):
    world = World(conn)
    push(conn, Server())  # the masters are on the server
    return world


def state(w, doc):
    row = w.svc.get(doc)
    return row["status"], row["sync_state"], row["version"]


def test_saved_offline_then_uploaded_once_in_order(w):
    server = Server()
    doc = w.bora(paid_now="1000", paid_from=w.account)
    si = w.sizing_input()
    assert state(w, doc) == ("active", "pending", 0)
    push(w.conn, server)
    assert [p["doc_type"] for _, p in server.calls] == ["bora_entry", "sizing_input"]
    assert state(w, doc) == ("active", "synced", 1) and state(w, si) == ("active", "synced", 1)
    assert w.svc.get(w.svc.get(doc)["data"]["payment_id"])["sync_state"] == "synced"
    push(w.conn, server)
    assert len(server.calls) == 2


def test_an_edit_made_before_upload_starts_from_the_new_version(w):
    server = Server()
    doc = w.bora()
    w.save("bora_entry", w.svc.get(doc)["data"] | {"notes": "x"}, doc_id=doc, reason="note")
    push(w.conn, server)
    assert [p["base_version"] for _, p in server.calls] == [0, 1] and state(w, doc) == ("active", "synced", 2)


def test_a_refused_entry_counts_for_nothing_until_resent(w):
    server = Server()
    server.answers = [{"status": "rejected", "reason": "lot_no: used"}]
    doc = w.bora()
    push(w.conn, server)
    assert state(w, doc)[1] == "rejected" and w.stock("tana_store") == 0
    assert books.party_balance(w.conn, w.supplier) == 0
    with pytest.raises(ValidationError, match="Sync Conflicts"):
        w.svc.cancel(doc, "x")
    conflicts = ConflictService(w.conn, OWNER)
    (item,) = conflicts.list_open()
    conflicts.resend(item.seq, "fixed on the server")
    assert w.stock("tana_store") == 500 and books.party_balance(w.conn, w.supplier) == -300000
    push(w.conn, server)
    assert state(w, doc) == ("active", "synced", 1) and w.stock("tana_store") == 500


def test_cancelling_a_refused_new_entry_leaves_nothing(w):
    server = Server()
    server.answers = [{"status": "rejected", "reason": "no"}]
    doc = w.bora()
    push(w.conn, server)
    conflicts = ConflictService(w.conn, OWNER)
    conflicts.cancel(conflicts.list_open()[0].seq, "typed twice")
    assert state(w, doc)[0] == "cancelled" and w.stock("tana_store") == 0


def test_a_refused_edit_keeps_the_first_version_on_the_books(w):
    server = Server()
    doc = w.bora()
    push(w.conn, server)
    server.answers = [{"status": "conflict", "version": 2}]
    lines = w.svc.get(doc)["data"]["lines"]
    lines[0] |= {"bags": "1", "weighed_lbs": None}
    w.save("bora_entry", w.svc.get(doc)["data"] | {"lines": lines}, doc_id=doc, reason="bags")
    assert w.stock("tana_store") == 100
    push(w.conn, server)
    assert w.stock("tana_store") == 500  # neither the undoing lines nor the new ones count
    w.conn.execute("INSERT INTO sync_cursor (stream, cursor) VALUES ('documents', 9)")
    conflicts = ConflictService(w.conn, OWNER)
    conflicts.cancel(conflicts.list_open()[0].seq, "keep theirs")
    assert w.conn.execute("SELECT count(*) FROM sync_cursor WHERE stream='documents'").fetchone()[0] == 0


class Puller:
    def __init__(self, rows):
        self.rows = rows

    def pull(self, rpc, params):
        return [r for r in self.rows if r["change_id"] > params["since"]]


def test_another_pc_downloads_documents_and_carries_on_the_numbers(w, tmp_path):
    legacy_gatepasses(w.conn)
    w.bora()
    doc = w.svc.entries("bora_entry")[0]
    row = {k: doc[k] for k in ("id", "doc_type", "doc_no", "doc_date", "party_id", "data", "uses", "creates",
                               "parent_id", "status", "cancel_reason", "version", "created_by", "created_at",
                               "updated_at")}  # fmt: skip
    other = connect(tmp_path / "other.sqlite3")
    migrate(other, tmp_path / "backups2")
    assert pull_stream(other, Puller([row | {"change_id": 1}]), STREAM) == 1
    assert DocumentService(other, OWNER).get(doc["id"])["sync_state"] == "synced"
    assert other.execute("SELECT count(*) FROM yarn_lot").fetchone()[0] == 2
    from stockflow.services.number_series import LocalSeries

    with transaction(other):
        assert LocalSeries().next(other, "bora_entry", date(2026, 12, 2)) == "BE-0002"
        assert LocalSeries().next(other, "gatepass_in", date(2026, 12, 2)) == "GP-IN-002"
    other.close()


def test_the_bill_photo_waits_for_its_entry_then_uploads(w, tmp_path):
    from PySide6.QtGui import QImage

    source = tmp_path / "bill.png"
    image = QImage(40, 40, QImage.Format.Format_RGB32)
    image.fill(0)
    image.save(str(source))
    file = prepare(source, tmp_path / "store")
    server = Server()
    server.answers = [{"status": "rejected", "reason": "no"}]
    doc = w.save("bora_entry", {"date": date(2026, 12, 1), "party_id": w.supplier, "lines": [w.line("T-1", "Tana")]},
                 photo=file)  # fmt: skip
    assert w.conn.execute("SELECT owner_entity, owner_id FROM attachment").fetchone()[:] == ("bora_entry", doc)
    push(w.conn, server)
    assert uploads.upload_pending(w.conn, server) == 0
    conflicts = ConflictService(w.conn, OWNER)
    conflicts.resend(conflicts.list_open()[0].seq, "again")
    push(w.conn, server)
    assert uploads.upload_pending(w.conn, server) == 1
    assert server.objects[0].startswith(f"bora_entry/{doc}/")


def test_apply_ignores_nothing_for_a_cancel(w):
    server = Server()
    doc = w.bora()
    w.svc.cancel(doc, "x")
    push(w.conn, server)
    assert [p["action"] for _, p in server.calls] == ["save", "cancel"]
    assert state(w, doc) == ("cancelled", "synced", 2) and documents.RPC == "sf_save_document"
