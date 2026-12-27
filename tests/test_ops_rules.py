"""The rules every document type must keep (P5-05, -11, -15, -20, -26, -32, -40 and the failed-save cases)."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World, legacy_gatepasses

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.permissions import Permissions, builtin
from stockflow.domain.session import Session
from stockflow.services import books
from stockflow.services.ops import DocumentService, NeedsConfirmation, queries
from stockflow.services.ops import service as documents
from stockflow.services.party_service import PartyService
from stockflow.services.settings_service import SettingsService
from stockflow.sync.engine import SyncEngine
from stockflow.sync.worker import APPLIERS

KINDS = ("bora_entry", "sizing_input", "sizing_output", "client_beams", "beam_loading", "beam_finish",
         "production", "doffing", "loom_state", "job_order", "payment")  # fmt: skip
MANAGER = Session.builtin("manager", "u2")
TABLES = ("document", "stock_movement", "ledger_line", "cash_line", "bill", "bill_allocation", "gatepass",
          "outbox", "audit_log")  # fmt: skip


def build(w, kind):
    """(save-able data, a function that creates one) with whatever must exist first."""
    w.bora() if kind not in ("bora_entry", "client_beams", "job_order", "loom_state") else None
    day = date(2026, 12, 9)
    if kind == "bora_entry":
        return {"date": day, "party_id": w.supplier, "lines": [w.line("T-9", "Tana")]}
    if kind == "sizing_input":
        return {"date": day, "party_id": w.sizer, "lot_id": w.lot("T-031"), "weight": "500",
                "quality_id": w.quality, "beam_length": "1080", "beams": "2", "rate": "20000"}  # fmt: skip
    if kind == "sizing_output":
        order = w.sizing_input()
        return {"date": day, "input_id": order, "returned": "38", "bill": "40000",
                "beams_in": [{"beam_no": "BM-1", "length": "1080", "weight": "248"}]}  # fmt: skip
    if kind == "client_beams":
        return {"date": day, "party_id": w.client, "quality_id": w.quality,
                "beams_in": [{"beam_no": "CB-1", "length": "900"}]}  # fmt: skip
    if kind == "job_order":
        return {"date": day, "party_id": w.client, "quality_id": w.quality, "meters": "1000", "rate": "0.3"}
    if kind == "loom_state":
        return {"date": day, "time": "08:00", "loom_id": w.loom, "state": "Repair", "stop_reason": "Mechanical"}
    if kind == "payment":
        return {"date": day, "party_id": w.supplier, "account_id": w.account, "amount": "100000"}
    w.sizing_output(w.sizing_input())
    loading = {"date": day, "loom_id": w.loom, "beam_id": w.beam("BM-0101")}
    if kind == "beam_loading":
        return loading
    load = w.save("beam_loading", loading)
    later = date(2026, 12, 10)
    if kind == "beam_finish":
        return {"date": later, "load_id": load}
    if kind == "production":
        return {"date": later, "shift": "Morning", "loom_id": w.loom, "meters": "30",
                "bana_lot_id": w.lot("B-032"), "bana_lbs": "6"}  # fmt: skip
    return {"date": later, "loom_id": w.loom, "meters": "100"}


def books_of(conn, doc_id):
    """What a document still puts on each book."""
    queries_ = {
        "stock": "SELECT dsum(quantity) FROM stock_movement_live WHERE source_id=? GROUP BY place, lot_id, beam_id, "
        "than_id",
        "debit": "SELECT dsum(debit) FROM ledger_line_live WHERE source_id=?",
        "credit": "SELECT dsum(credit) FROM ledger_line_live WHERE source_id=?",
        "paid_in": "SELECT dsum(money_in) FROM cash_line_live WHERE source_id=?",
        "paid_out": "SELECT dsum(money_out) FROM cash_line_live WHERE source_id=?",
        "bills": "SELECT total FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)",
    }
    out = {}
    for name, sql in queries_.items():
        out[name] = sum((Decimal(r[0] or 0) for r in conn.execute(sql, (doc_id,))), Decimal(0))
    return {  # net figures: an edit adds a reversal and a new line, so gross sides grow
        "stock": out["stock"],
        "bills": out["bills"],
        "owed": out["debit"] - out["credit"],
        "cash": out["paid_in"] - out["paid_out"],
    }


@pytest.fixture
def w(conn):
    return World(conn)


@pytest.mark.parametrize("kind", KINDS)
def test_edit_and_cancel_rules(w, kind):
    data = build(w, kind)
    doc = w.save(kind, data)
    manager = DocumentService(w.conn, MANAGER)
    with pytest.raises(PermissionDenied):
        manager.cancel(doc, "no")
    with pytest.raises(PermissionDenied):
        manager.save(kind, w.svc.get(doc)["data"], doc_id=doc, reason="no", accept_warnings=True)
    with pytest.raises(ValidationError, match="reason"):
        w.save(kind, w.svc.get(doc)["data"], doc_id=doc)
    with pytest.raises(ValidationError, match="reason"):
        w.svc.cancel(doc, "  ")
    before = books_of(w.conn, doc)
    w.save(kind, w.svc.get(doc)["data"], doc_id=doc, reason="same again")
    after = books_of(w.conn, doc)
    assert after == before
    detail = w.conn.execute("SELECT detail FROM audit_log WHERE action='edit' AND entity_id=?", (doc,)).fetchone()[0]
    assert '"old": {' in detail and '"new": {' in detail  # both versions
    w.svc.cancel(doc, "not wanted")
    left = books_of(w.conn, doc)
    assert not any(left.values())
    assert w.svc.get(doc)["status"] == "cancelled"


@pytest.mark.parametrize("kind", KINDS)
def test_a_failed_save_leaves_no_rows(w, kind, monkeypatch):
    data = build(w, kind)
    before = {t: w.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES}

    def power_cut(*a, **k):
        raise RuntimeError("power cut")

    monkeypatch.setattr(documents, "enqueue", power_cut)
    with pytest.raises(RuntimeError):
        w.save(kind, data)
    assert {t: w.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in TABLES} == before


def test_supplier_limit_zero_means_no_check_and_the_early_warning_is_optional(w):  # P5-07
    data = {"date": date(2026, 12, 1), "party_id": w.supplier, "lines": [w.line("T-1", "Tana")]}
    w.svc.save("bora_entry", data)  # limit 0
    PartyService(w.conn, OWNER).update(w.supplier, {"credit_limit": "400000"})
    w.svc.save("bora_entry", data | {"lines": [w.line("T-2", "Tana", bags="1")]})  # 180,000: threshold is blank
    SettingsService(w.conn, OWNER).set("supplier_limit_warn_at_pct", "50")
    with pytest.raises(NeedsConfirmation, match="limit"):
        w.svc.save("bora_entry", data | {"lines": [w.line("T-3", "Tana", bags="1")]})


def test_paid_now_needs_the_payment_permission_unless_switched_off(w):  # P5-06, PD-07
    manager = DocumentService(w.conn, MANAGER)
    data = {"date": date(2026, 12, 1), "party_id": w.supplier, "lines": [w.line("T-1", "Tana")],
            "paid_now": "100", "paid_from": w.account}  # fmt: skip
    with pytest.raises(PermissionDenied):
        manager.save("bora_entry", data)
    SettingsService(w.conn, OWNER).set("paid_now_needs_payment_permission", False)
    manager.save("bora_entry", data)
    assert books.account_balance(w.conn, w.account) == 549900


def test_a_manager_given_the_payment_right_can_pay(w):  # OQ-04
    w.bora()
    pay = {"date": date(2026, 12, 2), "party_id": w.supplier, "account_id": w.account, "amount": "100"}
    with pytest.raises(PermissionDenied):
        DocumentService(w.conn, MANAGER).save("payment", pay)
    allowed = builtin("manager")
    allowed = Permissions.of(allowed.grants | {("finance.make_payment", "view"), ("finance.make_payment", "add")})
    DocumentService(w.conn, Session("u2", "M", "manager", allowed)).save("payment", pay)


def test_job_order_shows_progress_and_entries_without_an_order_still_save(w):
    order = w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                 "meters": "1000", "rate": "0.3"})  # fmt: skip
    w.save("client_beams", {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality,
                            "order_id": order, "beams_in": [{"beam_no": "CB-1", "length": "900"}]})  # fmt: skip
    w.bora(party_id=w.client, owner="client", lines=[w.line("C-B", "Bana", rate="0")])  # no order
    w.save("beam_loading", {"date": date(2026, 12, 3), "loom_id": w.loom, "beam_id": w.beam("CB-1")})
    w.production(bana_lot_id=w.lot("C-B"))
    woven = queries.job_reconciliation(w.conn, order)
    assert woven["woven_meters"] == 30  # §2.8: from production, before anything is doffed
    than = w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "30"})
    assert queries.job_reconciliation(w.conn, order)["woven_meters"] == 30
    assert w.svc.entries("job_order")[0]["status_text"] == "Open"
    load = w.conn.execute("SELECT id FROM beam_load").fetchone()[0]  # BR-30: nothing held before closing
    w.save("beam_finish", {"date": date(2026, 12, 12), "load_id": load})
    w.save("job_work_delivery", {"date": date(2026, 12, 12), "order_id": order, "lines": [{"than_id": than}]})
    w.save("job_order", w.svc.get(order)["data"] | {"meters": "1200", "closed": True}, doc_id=order, reason="done")
    assert w.svc.entries("job_order")[0]["status_text"].startswith("Closed")
    with pytest.raises(ValidationError, match="used by"):
        w.svc.cancel(order, "x")


def test_two_partial_receipts_close_the_order(w):  # P5-16
    legacy_gatepasses(w.conn)
    w.bora()
    order = w.sizing_input()
    for beam, close, returned in (("BM-1", False, "0"), ("BM-2", True, "38")):
        w.sizing_output(order, beams_in=[{"beam_no": beam, "length": "1080", "weight": "248"}], close=close,
                        returned=returned, bill="20000")  # fmt: skip
    assert w.conn.execute("SELECT status FROM sizing_order").fetchone()[0] == "Closed"
    assert books.stock_balance(w.conn, "waste").quantize(Decimal("0.1")) == Decimal("13.2")
    assert queries.gatepass_status(w.conn, order) == "Returned"


class _Server:
    def __init__(self):
        self.sent = []

    def call_rpc(self, rpc, params, *, as_user=None):
        payload = params["payload"]
        self.sent.append(payload.get("doc_type"))
        return {"status": "applied", "version": payload.get("base_version", 0) + 1}


@pytest.mark.parametrize("kind", KINDS)
def test_every_type_is_queued_once_and_marked_synced_by_the_server_answer(w, kind):
    doc = w.save(kind, build(w, kind))
    assert w.svc.get(doc)["sync_state"] == "pending"
    server = _Server()
    SyncEngine(w.conn, server, APPLIERS).run_once()
    SyncEngine(w.conn, server, APPLIERS).run_once()
    assert server.sent.count(kind) == 1 and w.svc.get(doc)["sync_state"] == "synced"


def test_a_manager_finishes_beams_and_sets_looms_and_a_viewer_cannot(w):  # P5-21, P5-36, PD-16
    w.chain_to_loom()
    load = w.conn.execute("SELECT id FROM beam_load").fetchone()[0]
    finish = {"date": date(2026, 12, 12), "load_id": load}
    stop = {"date": date(2026, 12, 12), "time": "08:00", "loom_id": w.loom, "state": "Repair", "stop_reason": "Other"}
    viewer = DocumentService(w.conn, Session.builtin("viewer", "u9"))
    for kind, data in (("beam_finish", finish), ("loom_state", stop)):
        with pytest.raises(PermissionDenied):
            viewer.save(kind, data)
    manager = DocumentService(w.conn, MANAGER)
    manager.save("loom_state", stop)
    manager.save("beam_finish", finish, accept_warnings=True)
    assert w.conn.execute("SELECT count(*) FROM audit_log WHERE user_id='u2'").fetchone()[0] >= 2
    manager.save("loom_state", stop | {"date": date(2026, 12, 13), "state": "Running", "stop_reason": ""})  # §2.6
    w.save("beam_loading", {"date": date(2026, 12, 13), "loom_id": w.loom, "beam_id": w.beam("BM-0102")})
