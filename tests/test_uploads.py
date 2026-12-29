"""Photos upload after their document, exactly once, and leave this PC only when confirmed (SYNC-14, SYNC-15)."""

import uuid

import httpx
import pytest
from storage3.exceptions import StorageApiError
from test_gateway import FakeClient, gateway

from stockflow.infrastructure.db.connection import transaction
from stockflow.infrastructure.images import prepare
from stockflow.sync import uploads
from stockflow.sync.engine import AuthRequired, OtherUser, ServerFault, TransientError, UploadRefused
from stockflow.sync.outbox import enqueue

RECORD = str(uuid.uuid4())


class Server:
    def __init__(self):
        self.objects: dict[str, bytes] = {}
        self.attached: list[str] = []
        self.drop_after_upload = False
        self.refuse = False

    def upload(self, path, data, content_type, *, as_user):
        if as_user != "u1":
            raise OtherUser
        if self.refuse:
            raise UploadRefused("403: new row violates row-level security policy")
        self.objects.setdefault(path, data)
        if self.drop_after_upload:
            self.drop_after_upload = False
            raise TransientError("connection lost after the upload")

    def call_rpc(self, rpc, params, *, as_user=None):
        assert rpc == "sf_attach" and params["payload"]["path"] in self.objects
        self.attached.append(params["payload"]["path"])
        return {"status": "applied"}


@pytest.fixture
def photo(conn, tmp_path):
    source = tmp_path / "bill.pdf"
    source.write_bytes(b"%PDF-1.7 bill")
    done = prepare(source, tmp_path / "store")
    with transaction(conn):
        uploads.queue(conn, done, entity="bora_entry", entity_id=RECORD, author_id="u1")
    return done


def state(conn):
    row = conn.execute("SELECT status, remote_path, last_error FROM attachment").fetchone()
    return tuple(row)


def test_uploads_once_attaches_and_then_removes_the_local_file(conn, photo):
    server = Server()
    assert uploads.upload_pending(conn, server) == 1
    path = f"bora_entry/{RECORD}/{photo.sha256}.pdf"
    assert list(server.objects) == [path] == server.attached
    assert state(conn) == ("uploaded", path, None) and photo.path.exists()  # kept for offline viewing
    assert uploads.upload_pending(conn, server) == 0


def test_a_retry_after_a_dropped_connection_leaves_one_object(conn, photo):
    server = Server()
    server.drop_after_upload = True
    with pytest.raises(TransientError):
        uploads.upload_pending(conn, server)
    assert state(conn)[0] == "pending" and photo.path.exists() and server.attached == []
    assert uploads.upload_pending(conn, server) == 1 and len(server.objects) == 1


def test_waits_until_its_document_is_on_the_server(conn, photo):
    with transaction(conn):
        enqueue(conn, rpc="f", entity="bora_entry", entity_id=RECORD, payload={}, author_id="u1")
    server = Server()
    assert uploads.upload_pending(conn, server) == 0 and server.objects == {}
    conn.execute("UPDATE outbox SET status='done'")
    assert uploads.upload_pending(conn, server) == 1


def test_a_missing_file_is_marked_failed(conn, photo):
    photo.path.unlink()
    assert uploads.upload_pending(conn, Server()) == 0
    status, _, error = state(conn)
    assert status == "failed" and "missing" in error


def test_a_refused_upload_is_marked_failed_and_the_file_is_kept(conn, photo):
    server = Server()
    server.refuse = True
    assert uploads.upload_pending(conn, server) == 0
    assert state(conn)[0] == "failed" and "403" in state(conn)[2] and photo.path.exists()


def test_someone_elses_photo_waits_for_them(conn, photo):
    conn.execute("UPDATE attachment SET author_id='u2'")
    assert uploads.upload_pending(conn, Server()) == 0 and state(conn)[0] == "pending"


class Storage(FakeClient):
    error = None
    uploaded = None

    @property
    def storage(self):
        return self

    def from_(self, bucket):
        self.bucket = bucket
        return self

    def upload(self, path, data, options):
        if self.error:
            raise self.error
        self.uploaded = (self.bucket, path, data, options["content-type"])


def test_gateway_uploads_as_the_signed_in_user():
    client = Storage()
    gateway(client).upload("a/b/c.webp", b"x", "image/webp", as_user="u-1")
    assert client.uploaded == ("attachments", "a/b/c.webp", b"x", "image/webp")
    with pytest.raises(OtherUser):
        gateway(client).upload("p", b"x", "image/webp", as_user="u-2")


@pytest.mark.parametrize(
    ("error", "expected"),
    [
        (httpx.ReadTimeout("slow"), TransientError),
        (StorageApiError("busy", "Error", 503), TransientError),
        (StorageApiError("slow down", "Error", "429"), TransientError),
        (StorageApiError("jwt expired", "InvalidJWT", "401"), AuthRequired),
        (StorageApiError("new row violates row-level security policy", "Unauthorized", "403"), UploadRefused),
        (StorageApiError("The resource already exists", "Duplicate", "409"), None),
    ],
)
def test_gateway_upload_errors(error, expected):
    client = Storage()
    client.error = error
    if expected is None:  # the file is there already: a resend after a lost reply
        gateway(client).upload("p", b"x", "image/webp", as_user="u-1")
        return
    with pytest.raises(expected):
        gateway(client).upload("p", b"x", "image/webp", as_user="u-1")


def test_a_refused_photo_is_tried_again_at_the_next_start(conn, photo):
    server = Server()
    server.refuse = True
    uploads.upload_pending(conn, server)
    server.refuse = False
    uploads.requeue_failed(conn)
    assert uploads.upload_pending(conn, server) == 1 and state(conn)[0] == "uploaded"


def test_a_server_fault_on_one_photo_does_not_block_the_next(conn, photo, tmp_path):
    source = tmp_path / "second.pdf"
    source.write_bytes(b"%PDF-1.7 second")
    second = prepare(source, tmp_path / "store")
    with transaction(conn):
        uploads.queue(conn, second, entity="bora_entry", entity_id=RECORD, author_id="u1")

    class Faulty(Server):
        def upload(self, path, data, content_type, *, as_user):
            if photo.sha256 in path:
                raise ServerFault("XX000")
            super().upload(path, data, content_type, as_user=as_user)

    assert uploads.upload_pending(conn, Faulty()) == 1
    assert photo.path.exists() and second.path.exists()
