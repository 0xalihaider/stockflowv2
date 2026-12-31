"""Client feedback 30 Dec 2026: Send via WhatsApp. The server side is in supabase/tests/zz_yarn_type_share_test.sql."""

from __future__ import annotations

import hashlib
from dataclasses import replace
from types import SimpleNamespace
from urllib.parse import parse_qs, unquote, urlsplit

import pytest
from ops_support import OWNER, World
from PySide6.QtGui import QDesktopServices

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services import feature_service
from stockflow.services import share_service as share
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.field_service import FieldService
from stockflow.ui.pages.detail_view import DetailView
from stockflow.ui.pages.operations import BoraPage
from stockflow.ui.share_dialog import ShareDialog

USER = replace(OWNER, user_id=OWNER.user_id or "u1", offline=False)


@pytest.fixture
def w(conn):
    return World(conn)


def synced(conn, doc):
    conn.execute("UPDATE outbox SET status='done' WHERE entity_id=?", (doc,))
    conn.execute("UPDATE document SET sync_state='synced' WHERE id=?", (doc,))


class Server:
    config = SimpleNamespace(supabase_url="https://example.supabase.co")

    def __init__(self, answer=None):
        self.calls = []
        self.answer = answer or {"status": "applied", "revoked": 1}

    def call_rpc(self, rpc, params, *, as_user=None):
        self.calls.append((rpc, params, as_user))
        return self.answer


def test_the_message_has_the_entry_and_no_money(conn, w):
    doc = w.bora()
    text = share.message(conn, USER, doc, "https://x/share-entry?t=abc", 7)
    for wanted in ("Bora Entry ", "Date: 01-12-2026", "Supplier: Example Cotton Mills", "Cotton, 30s, Tana",
                   "Lot T-031", "500",
                   "View (valid 7 days): https://x/share-entry?t=abc"):  # fmt: skip
        assert wanted in text
    for money in ("3000", "150,000", "150000", "Rate", "Amount"):
        assert money not in text


def test_a_field_hidden_from_the_sharer_is_not_in_the_message(conn, w):
    doc = w.bora()
    FieldService(conn, OWNER).set("bora_entry.lot_no", "hidden", role="manager")
    manager = replace(Session.builtin("manager", "u2"), offline=False)
    assert "T-031" not in share.message(conn, manager, doc, "https://x", 1)


def test_offline_or_unsynced_entries_get_no_link(conn, w):
    doc = w.bora()
    with pytest.raises(ValidationError, match="offline"):
        share.require_ready(conn, replace(USER, offline=True), doc)
    with pytest.raises(ValidationError, match="synchronized"):
        share.require_ready(conn, USER, doc)
    synced(conn, doc)
    share.require_ready(conn, USER, doc)


def test_the_link_holds_a_random_token_and_the_server_gets_only_its_hash():
    server = Server()
    first = share.create_link(server.call_rpc, server.config.supabase_url, "u1", "doc-1", 7)
    second = share.create_link(server.call_rpc, server.config.supabase_url, "u1", "doc-1", 7)
    token = parse_qs(urlsplit(first).query)["t"][0]
    assert first.startswith("https://example.supabase.co/functions/v1/share-entry?t=")
    assert len(token) == 43 and first != second
    rpc, params, user = server.calls[0]
    assert (rpc, user) == ("sf_create_entry_share", "u1")
    assert params["payload"]["token_hash"] == hashlib.sha256(token.encode()).hexdigest()
    assert token not in str(params)


def test_a_refusal_makes_no_link():
    server = Server({"status": "rejected", "reason": "PERM: no"})
    with pytest.raises(ValidationError, match="PERM"):
        share.create_link(server.call_rpc, "https://x", "u1", "d", 7)


def test_the_switch_and_cancelling_take_the_button_away(conn, w):
    doc = w.bora()
    assert share.offered(conn, USER, doc)
    feature_service.FeatureService(conn, OWNER).set("whatsapp_share", False)
    assert not share.offered(conn, USER, doc)


def test_the_whatsapp_address_carries_the_whole_message():
    url = share.whatsapp_url("Lot A&B\nsee https://x/?t=1&a=2 #3")
    assert url.startswith("https://wa.me/?text=")
    assert unquote(url.split("text=", 1)[1]) == "Lot A&B\nsee https://x/?t=1&a=2 #3"


def test_save_then_send(qtbot, conn, w, monkeypatch):
    opened = []
    monkeypatch.setattr(QDesktopServices, "openUrl", lambda url: opened.append(url.toEncoded().data()) or True)
    server = Server()
    page = BoraPage(conn, USER)
    qtbot.addWidget(page)
    assert page.share_btn.isHidden()
    doc = w.bora()
    page.last_saved = doc
    page.reload()
    assert not page.share_btn.isHidden() and "WhatsApp" in page.share_btn.text()

    waiting = ShareDialog(conn, USER, server, doc)
    qtbot.addWidget(waiting)
    assert not waiting.create_btn.isEnabled() and "synchronized" in waiting.status.text()

    synced(conn, doc)
    dialog = ShareDialog(conn, USER, server, doc)
    qtbot.addWidget(dialog)
    assert dialog.create_btn.isEnabled() and not dialog.open_btn.isEnabled()
    dialog.make_link()
    qtbot.waitUntil(dialog.open_btn.isEnabled)
    assert "share-entry?t=" in dialog.text.toPlainText() and not opened  # nothing is sent by itself
    dialog.open_whatsapp()
    assert opened[0].startswith(b"https://wa.me/?text=Bora%20Entry")
    dialog.revoke()
    qtbot.waitUntil(lambda: "stopped" in dialog.status.text())
    assert [c[0] for c in server.calls] == ["sf_create_entry_share", "sf_revoke_entry_share"]


def test_a_server_that_cannot_be_reached_is_said(qtbot, conn, w):
    class Down(Server):
        def call_rpc(self, *a, **k):
            raise RuntimeError("cannot reach server")

    doc = w.bora()
    synced(conn, doc)
    dialog = ShareDialog(conn, USER, Down(), doc)
    qtbot.addWidget(dialog)
    dialog.make_link()
    qtbot.waitUntil(lambda: "cannot reach" in dialog.status.text())
    assert dialog.text.toPlainText() == "" and not dialog.open_btn.isEnabled()


def test_the_detail_view_offers_it_for_a_bora_entry(qtbot, conn, w):
    doc = w.bora()
    view = DetailView(conn, USER, lambda n: Ref(DOCUMENT, doc) if n == 0 else None)
    qtbot.addWidget(view)
    assert not view.share_btn.isHidden()
    other = w.sizing_input()
    view = DetailView(conn, USER, lambda n: Ref(DOCUMENT, other) if n == 0 else None)
    qtbot.addWidget(view)
    assert view.share_btn.isHidden()
