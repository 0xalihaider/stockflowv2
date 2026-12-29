"""Feature Control guard (PF-02; PRD Part 4 §4.3; BR-17, SYNC-28, PERM-02, EQ-13): one guard for the menu, the
document service and the server, and the off-check that refuses a switch-off while records are open (CC-67)."""

import re
from dataclasses import replace
from datetime import date

import pytest
from ops_support import OWNER, D, World
from test_convergence import sync
from test_features import MIGRATIONS
from test_stock_movements import add

from stockflow.domain.errors import ValidationError
from stockflow.domain.features import DOC_SWITCHES, MENU_SWITCHES, SWITCHES
from stockflow.domain.menu import MENU
from stockflow.services.conflict_service import ConflictService
from stockflow.services.feature_service import FeatureService, SwitchOffBlocked, apply_server_row, blockers, is_on
from stockflow.services.ops import TYPES
from stockflow.ui.main_window import MainWindow


def pulled(conn, key, enabled):
    """The switch arrived from another PC."""
    apply_server_row(conn, {"key": key, "enabled": enabled, "version": 2})


def outbox(conn):
    return conn.execute("SELECT count(*) FROM outbox").fetchone()[0]


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    return world


def test_the_guard_maps_name_real_switches_documents_and_menus():
    menus = {sub.key for module in MENU for sub in module.subs}
    assert set(DOC_SWITCHES) <= set(TYPES)
    assert set(MENU_SWITCHES) <= menus
    assert set(DOC_SWITCHES.values()) | set(MENU_SWITCHES.values()) <= set(SWITCHES)


def test_server_document_map_is_the_same_as_the_app_map():
    found = None
    for path in sorted(MIGRATIONS.glob("*.sql")):
        sql = path.read_text(encoding="utf-8")
        for body in re.findall(
            r"create (?:or replace )?function private\.doc_feature\(.*?\$\$(.*?)\$\$", sql, re.DOTALL
        ):
            found = dict(re.findall(r"when '(\w+)' then '(\w+)'", body))
        # later migrations add cases by patching the live function
        for body in re.findall(r"'private\.doc_feature\(text\)',.*?\$b\$(.*?)\$b\$", sql, re.DOTALL):
            found |= dict(re.findall(r"when '(\w+)' then '(\w+)'", body))
    assert found == DOC_SWITCHES


def test_a_switched_off_document_is_refused_and_nothing_is_saved(w):
    pulled(w.conn, "daily_production", False)
    before = outbox(w.conn)
    with pytest.raises(ValidationError, match="switched off"):
        w.production()
    assert outbox(w.conn) == before
    assert w.conn.execute("SELECT count(*) FROM document WHERE doc_type='production'").fetchone()[0] == 0


def test_saved_records_still_count_open_and_cancel_when_off(w):
    doc = w.production()
    stock = w.stock("bana_store")
    pulled(w.conn, "daily_production", False)
    assert w.stock("bana_store") == stock
    assert w.svc.get(doc)["id"] == doc
    assert [r["id"] for r in w.svc.entries("production")] == [doc]
    with pytest.raises(ValidationError, match="switched off"):
        w.production(doc_id=None, shift="Night")
    with pytest.raises(ValidationError, match="switched off"):
        w.save("production", w.svc.get(doc)["data"], doc_id=doc, reason="fix")
    w.svc.cancel(doc, "wrong loom")
    assert w.stock("bana_store") == stock + D("6")
    pulled(w.conn, "daily_production", True)
    assert w.production()


def test_the_menu_drops_the_screens_of_switched_off_features(qtbot, conn):
    def built():
        window = MainWindow(conn, OWNER)
        qtbot.addWidget(window)
        return set(window._items)

    off = {menu for menu, key in MENU_SWITCHES.items() if not SWITCHES[key].default}
    assert off == {"finance.payment_invoices", "finance.payment_approval"}
    now = built()
    assert set(MENU_SWITCHES) - off <= now and not off & now  # everything PRD is on by default
    pulled(conn, "payment_authorization", True)
    assert off <= built()
    for key in ("daily_production", "processing"):
        pulled(conn, key, False)
    now = built()
    assert "operations.daily_production" not in now
    assert not [k for k in now if k.startswith("processing.")]
    assert "operations.doffing" in now


def stock(conn, row_id, place, quantity="100", **keys):
    if keys.get("owner") == "client":
        keys["owner_party_id"] = "p1"
    add(conn, row_id, place, D(quantity), source_id=f"doc-{row_id}", source_no=f"NO-{row_id}", **keys)


@pytest.mark.parametrize(
    ("key", "place", "changes"),
    [
        ("processing", "at_processor", {}),
        ("processing", "printed", {}),
        ("processing", "packed", {}),
        ("multi_unit_packed", "packed", {}),
        ("job_work", "grey_cloth", {"owner": "client"}),
    ],
)
def test_cc67_switch_off_lists_the_open_records_and_refuses(conn, key, place, changes):
    stock(conn, "1", place, **changes)
    with pytest.raises(SwitchOffBlocked) as refused:
        FeatureService(conn, OWNER).set(key, False)
    [open_record] = refused.value.blockers
    assert (open_record.record_id, open_record.label.split()[0]) == ("doc-1", "NO-1")
    assert is_on(conn, key) and outbox(conn) == 0
    stock(conn, "2", place, "-100", **changes)  # the stock is used up
    assert blockers(conn, key) == []
    FeatureService(conn, OWNER).set(key, False)
    assert not is_on(conn, key)


def test_cc67_own_stock_does_not_hold_job_work_on(conn):
    stock(conn, "1", "grey_cloth")
    FeatureService(conn, OWNER).set("job_work", False)
    assert not is_on(conn, "job_work")


def test_cc67_contract_pay_stays_on_while_a_contract_worker_has_a_balance(w):
    def line(row_id, employee, amount, kind):
        w.conn.execute(
            "INSERT INTO worker_line (id, entry_date, employee_id, kind, amount, source_type, source_id, source_no, "
            "created_at) VALUES (?,?,?,?,?,'test',?,?,?)",
            (row_id, date(2026, 12, 10).isoformat(), employee, kind, D(amount), row_id, row_id, "2026-12-10"),
        )

    line("w1", w.weaver, "1.10", "earned")
    with pytest.raises(SwitchOffBlocked) as refused:
        FeatureService(w.conn, OWNER).set("contract_pay", False)
    [worker] = refused.value.blockers
    assert worker.record_id == w.weaver and "Akram" in worker.label
    line("w2", w.weaver, "-1.10", "paid")
    FeatureService(w.conn, OWNER).set("contract_pay", False)
    assert not is_on(w.conn, "contract_pay")


def test_switching_off_needs_a_connection(conn):
    offline = replace(OWNER, offline=True)
    with pytest.raises(ValidationError, match="connection"):
        FeatureService(conn, offline).set("cheques", False)
    assert is_on(conn, "cheques") and outbox(conn) == 0


class Refusing:
    """sf_save_document when the server has the feature switched off; everything else is accepted."""

    def call_rpc(self, rpc, params, *, as_user=None):
        if params["payload"].get("doc_type") in DOC_SWITCHES:
            return {"status": "rejected", "reason": "FEATURE: production is switched off in Feature Control"}
        return {"status": "applied", "version": 1}

    def pull(self, rpc, params):
        return []


def test_cc67_an_entry_queued_offline_lands_in_sync_conflicts(qtbot, w, db_path):
    doc = w.production()  # saved before this PC heard of the switch-off
    sync(qtbot, db_path, Refusing())
    [item] = ConflictService(w.conn, OWNER).list_open()
    assert item.entity_id == doc and "switched off" in item.reason
    assert w.svc.get(doc)["sync_state"] == "rejected"  # kept, nothing lost
