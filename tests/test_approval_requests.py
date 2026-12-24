"""PF-19: approval requests (PERM-17, SYNC-30, BR-10, CC-71). No document type asks for one yet, so these give
Bora Entry, which posts stock, a bill, a ledger line and a Paid Now payment, the large-expense rule."""

import json
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.permissions import Permissions
from stockflow.domain.session import Session
from stockflow.services import approvals, books
from stockflow.services.ops import TYPES, DocumentService, NeedsConfirmation
from stockflow.services.ops.service import apply_server_result, apply_server_row
from stockflow.services.settings_service import SettingsService
from stockflow.sync.engine import SyncEngine

D = Decimal
_BASE = Session.builtin("manager", "m1")
_PAYS = Permissions(
    _BASE.permissions.grants | {("finance.make_payment", "add"), ("operations.bora_entry", "edit")},
    _BASE.permissions.flags,
)
MANAGER = replace(_BASE, permissions=_PAYS)  # Paid Now is a payment


@pytest.fixture
def w(conn):
    return World(conn)


@pytest.fixture
def rule(monkeypatch):
    def approval(ctx, data):
        return approvals.large_expense(ctx.conn, ctx.session, data["bill_total"])

    monkeypatch.setattr(TYPES["bora_entry"], "approval", approval)


def request(w, session=MANAGER, **over):
    """5 + 5 bags of 100 lbs at 3,000 per 10 lbs = 300,000, above the 50,000 default; 1,000 paid now."""
    data = {"date": date(2026, 12, 1), "party_id": w.supplier, "owner": "own",
            "lines": [w.line("T-031", "Tana"), w.line("B-032", "Bana")],
            "paid_now": "1000", "paid_from": w.account} | over  # fmt: skip
    return DocumentService(w.conn, session).save("bora_entry", data, accept_warnings=True)


def doc(conn, doc_id):
    return dict(conn.execute("SELECT * FROM document WHERE id=?", (doc_id,)).fetchone())


def effects(conn):
    tables = ("stock_movement", "ledger_line", "cash_line", "bill", "bill_allocation")
    return {t: conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in tables}  # noqa: S608


def sent(conn):
    return [(r["rpc"], json.loads(r["payload"])) for r in conn.execute("SELECT * FROM outbox ORDER BY seq")
            if r["entity"] == "document"]  # fmt: skip


def test_cc71_pending_request_has_no_book_effect(w, rule):
    before = effects(w.conn)
    with pytest.raises(NeedsConfirmation, match="needs approval"):
        DocumentService(w.conn, MANAGER).save(
            "bora_entry",
            {"date": date(2026, 12, 1), "party_id": w.supplier, "lines": [w.line("T-031", "Tana")]},
        )
    entry = request(w)
    row = doc(w.conn, entry)
    assert (row["status"], row["approval_kind"], row["created_by"]) == ("pending", "large_expense", "m1")
    assert effects(w.conn) == before
    assert w.conn.execute("SELECT count(*) FROM yarn_lot").fetchone()[0] == 0
    assert w.conn.execute("SELECT count(*) FROM document WHERE parent_id=?", (entry,)).fetchone()[0] == 0
    assert w.svc.entries("bora_entry")[0]["status_text"] == "Pending approval"
    [(rpc, payload)] = sent(w.conn)
    assert rpc == "sf_save_document" and payload["request"] == "large_expense"


def test_cc71_approval_posts_it_once(w, rule):
    entry = request(w)
    w.svc.approve(entry, "rate checked")
    assert w.stock("tana_store", lot_id=w.lot("T-031")) == D(500)
    assert books.party_balance(w.conn, w.supplier) == D(-299000)
    assert books.account_balance(w.conn, w.account) == D(549000)
    row = doc(w.conn, entry)
    assert (row["status"], row["decided_by"], row["decision_reason"]) == ("active", "u1", "rate checked")
    child = w.conn.execute("SELECT id, doc_no FROM document WHERE parent_id=?", (entry,)).fetchone()
    posted = effects(w.conn)
    with pytest.raises(ValidationError, match="not waiting"):
        w.svc.approve(entry, "again")
    assert effects(w.conn) == posted

    rpc, payload = sent(w.conn)[-1]
    assert rpc == "sf_decide_approval"
    assert (payload["decision"], payload["base_version"]) == ("approve", 0)
    assert payload["data"] == {"payment_id": child["id"], "payment_no": child["doc_no"]}
    assert payload["client_doc_id"] == payload["post_id"]
    audit = w.conn.execute("SELECT user_id, detail FROM audit_log WHERE action='approve'").fetchone()
    assert audit["user_id"] == "u1" and json.loads(audit["detail"])["requested_by"] == "m1"


def test_cc71_rejection_cancels_with_the_reason(w, rule):
    before = effects(w.conn)
    entry = request(w)
    with pytest.raises(ValidationError, match="reason"):
        w.svc.reject(entry, "  ")
    w.svc.reject(entry, "too dear")
    row = doc(w.conn, entry)
    assert (row["status"], row["cancel_reason"], row["decided_by"]) == ("cancelled", "too dear", "u1")
    assert effects(w.conn) == before
    assert w.svc.entries("bora_entry")[0]["status_text"] == "Rejected"
    assert sent(w.conn)[-1][1]["decision"] == "reject"
    assert w.conn.execute("SELECT count(*) FROM audit_log WHERE action='reject'").fetchone()[0] == 1
    with pytest.raises(ValidationError):
        w.svc.approve(entry, "after all")


def test_cc71_only_holders_of_the_flag_decide(w, rule):
    entry = request(w)
    for session in (MANAGER, Session.builtin("accountant", "a1")):
        for decide in (DocumentService(w.conn, session).approve, DocumentService(w.conn, session).reject):
            with pytest.raises(PermissionDenied):
                decide(entry, "me")
        assert DocumentService(w.conn, session).requests() == []
    assert [r["id"] for r in w.svc.requests()] == [entry]
    assert doc(w.conn, entry)["status"] == "pending"


def test_cc71_nobody_but_the_owner_decides_their_own_request(w, rule):
    entry = request(w)
    later = replace(MANAGER, permissions=OWNER.permissions)  # the right was given after the request
    with pytest.raises(PermissionDenied, match="own request"):
        DocumentService(w.conn, later).approve(entry, "mine")


def test_cc71_a_holder_of_the_flag_posts_without_a_request(w, rule):
    entry = request(w, session=OWNER)
    assert doc(w.conn, entry)["status"] == "active" and doc(w.conn, entry)["approval_kind"] is None
    assert "request" not in sent(w.conn)[-1][1]


def test_cc71_the_requester_can_change_or_withdraw_a_pending_request(w, rule):
    before = effects(w.conn)
    entry = request(w)
    svc = DocumentService(w.conn, MANAGER)
    data = svc.get(entry)["data"] | {"notes": "second try"}
    svc.save("bora_entry", data, doc_id=entry, reason="note", accept_warnings=True)
    assert doc(w.conn, entry)["status"] == "pending" and effects(w.conn) == before
    DocumentService(w.conn, OWNER).cancel(entry, "not needed")
    assert doc(w.conn, entry)["status"] == "cancelled" and effects(w.conn) == before
    with pytest.raises(ValidationError, match="not waiting"):
        w.svc.approve(entry, "late")


def test_cc71_approval_checks_the_entry_again(w, rule):
    entry = request(w)
    request(w, session=OWNER)  # took the same lot numbers meanwhile
    posted = effects(w.conn)
    with pytest.raises(ValidationError):
        w.svc.approve(entry, "ok")
    assert doc(w.conn, entry)["status"] == "pending" and effects(w.conn) == posted


def test_the_decision_of_another_pc_arrives_with_the_document(w, rule):
    entry = request(w)
    row = doc(w.conn, entry)
    for key in ("data", "uses", "creates"):
        row[key] = json.loads(row[key])
    apply_server_row(w.conn, row | {"status": "cancelled", "decided_by": "x", "decision_reason": "no", "version": 2})
    assert w.svc.entries("bora_entry")[0]["status_text"] == "Rejected"


@pytest.mark.parametrize("kind", list(approvals.KINDS))
def test_each_kind_asks_only_who_cannot_decide_it(kind):
    assert approvals.request_if(MANAGER, kind, True) == kind
    assert approvals.request_if(MANAGER, kind, False) == ""
    assert approvals.request_if(OWNER, kind, True) == ""


def test_thresholds_come_from_settings(conn):
    put = SettingsService(conn, OWNER).set

    assert approvals.large_expense(conn, MANAGER, "50000") == ""
    assert approvals.large_expense(conn, MANAGER, "50000.01") == "large_expense"
    assert approvals.large_advance(conn, MANAGER, "20000") == ""
    assert approvals.large_advance(conn, MANAGER, "25000") == "large_advance"
    assert approvals.over_receipt(conn, MANAGER, D("103"), D("100")) == ""
    assert approvals.over_receipt(conn, MANAGER, D("105"), D("100")) == "over_receipt"
    put("large_expense_approval_above", "100")
    put("advance_approval_above", "30000")
    put("over_receipt_allowance_pct", "10")
    assert approvals.large_expense(conn, MANAGER, "101") == "large_expense"
    assert approvals.large_advance(conn, MANAGER, "25000") == ""
    assert approvals.over_receipt(conn, MANAGER, D("105"), D("100")) == ""
    assert approvals.credit_override(MANAGER, True) == "credit_override"


def test_the_migration_keeps_saved_documents(tmp_path):
    from stockflow.infrastructure.db import connection, migrations

    conn = connection.connect(tmp_path / "old.db")
    for number, _name, sql in migrations.available():
        if number < 33:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
    conn.execute(
        "INSERT INTO document (id, doc_type, doc_no, doc_date, data, created_at, updated_at) "
        "VALUES ('d1', 'job_order', 'JW-1', '2026-12-01', '{}', 'now', 'now')"
    )
    migrations.migrate(conn)
    assert dict(conn.execute("SELECT doc_no, status, approval_kind FROM document_live").fetchone()) == {
        "doc_no": "JW-1", "status": "active", "approval_kind": None}  # fmt: skip
    assert conn.execute("SELECT count(*) FROM job_order").fetchone()[0] == 1


def test_request_and_decision_sync_in_order(w, rule):
    class Server:
        calls: list = []

        def call_rpc(self, rpc, params, *, as_user=None):
            self.calls.append((rpc, dict(params["payload"]), as_user))
            return {"status": "applied", "version": 1 + (rpc == "sf_decide_approval")}

    entry = request(w)
    w.svc.approve(entry, "ok")
    w.conn.execute("UPDATE outbox SET status='done' WHERE entity <> 'document'")
    server = Server()
    SyncEngine(w.conn, server, appliers={"document": apply_server_result}).run_once()

    (saved, first, asker), (decided, second, decider) = server.calls
    assert (saved, first["request"], asker) == ("sf_save_document", "large_expense", "m1")
    assert (decided, second["base_version"], decider) == ("sf_decide_approval", 1, "u1")
    assert (doc(w.conn, entry)["version"], doc(w.conn, entry)["sync_state"]) == (2, "synced")
