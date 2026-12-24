"""P13-02 to P13-08: the Part 15 golden scenario, offline. Run after `tools/test_server_sql.sh` passes."""

import os

import pytest
from golden_support import Golden
from ops_support import OWNER, D

from stockflow.services import books
from stockflow.services.reconciliation import run_checks


@pytest.fixture
def golden(conn):
    return Golden(conn)


def test_p13_01_the_fixtures_load_on_a_fresh_database(golden):
    assert golden.akram and golden.nadeem and golden.bilal and golden.design


def test_p13_02_steps_1_to_7(golden):
    golden.weaving()
    bana = golden.lot("B-032")
    assert golden.money(golden.supplier) == D("-300000")
    assert golden.money(golden.sizer) == D("-40000")
    assert golden.stock("tana_store", lot_id=golden.lot("T-031")) == D("38")
    assert golden.stock("bana_store", lot_id=bana) == D("295")
    assert golden.stock("waste", waste_source="sizing").quantize(D("0.1")) == D("13.2")  # computed 13.18656
    assert golden.stock("waste", waste_source="bana").quantize(D("0.1")) == D("9.8")
    assert len(golden.thans()) == 10
    for worker in (golden.akram, golden.nadeem):
        assert books.worker_balance(golden.conn, worker) == D("10000")


def test_p13_07_steps_8_to_10(golden):
    golden.weaving().processing()
    assert golden.money(golden.printer) == D("-14400")
    printed = golden.one("SELECT count(*) FROM processed_lot WHERE kind='printed'")
    assert printed >= 2
    assert golden.one("SELECT quantity FROM processed_lot WHERE kind='packed'") is not None
    assert books.worker_balance(golden.conn, golden.bilal) == D("1170")


def test_p13_03_steps_11_to_14(golden):
    golden.weaving().processing()
    golden.more_thans().sales_and_money()
    assert golden.money(golden.buyer) == D("154100")
    assert golden.money(golden.supplier) == D("-100000")
    # PD-19: the bank is its opening plus its lines
    assert books.account_balance(golden.conn, golden.account) == D("550000") + D("100000") - D("200000")


def test_p13_08_step_15_akram_week(golden):
    golden.weaving().pay_akram()
    assert books.worker_balance(golden.conn, golden.akram) == D("0")


def test_p13_04_the_trace_links_from_the_packed_piece_back_to_the_purchase(golden):
    golden.weaving().processing()

    def uses(doc_id):
        import json

        return set(json.loads(golden.one("SELECT uses FROM document WHERE id=?", doc_id)))

    def creates(doc_id):
        import json

        return set(json.loads(golden.one("SELECT creates FROM document WHERE id=?", doc_id)))

    # every step names something an earlier step made, from the packed lot back to the bora
    assert uses(golden.ids["packing"]) & creates(golden.ids["r1"])
    assert uses(golden.ids["r1"]) & creates(golden.ids["issue"])
    assert uses(golden.ids["so"]) & creates(golden.ids["si"])
    assert uses(golden.ids["si"]) & creates(golden.ids["bora"])
    # and forward: everything that used what the bora made, and so on, reaches the packing
    reached, waiting = set(), [golden.ids["bora"]]
    every = [r[0] for r in golden.conn.execute("SELECT id FROM document_live")]
    while waiting:
        made = creates(waiting.pop())
        for doc_id in every:
            if doc_id not in reached and uses(doc_id) & made:
                reached.add(doc_id)
                waiting.append(doc_id)
    assert {golden.ids["si"], golden.ids["issue"], golden.ids["packing"]} <= reached


def test_p13_06_balances_and_the_integrity_check(golden):
    golden.all()
    sizing_in_beams = D("448.8")
    assert D("500") == sizing_in_beams + D("38") + D("13.2")
    extra = D("82")  # issued to beam 2 for the further thans
    assert D("500") == D("195.2") + D("9.8") + extra + golden.stock("bana_store", lot_id=golden.lot("B-032"))
    assert golden.money(golden.buyer) == D("154100")
    report = run_checks(golden.conn, OWNER)
    assert report.passed, [(r.key, [f.subject for f in r.findings]) for r in report.results if r.findings]


@pytest.mark.skipif(not os.environ.get("STOCKFLOW_STAGING_EMAIL"), reason="no staging Supabase project configured")
def test_p13_05_golden_data_reconciles_on_staging_and_a_second_pc(golden, tmp_path):
    """Set STOCKFLOW_STAGING_URL, _KEY, _EMAIL and _PASSWORD (a staging project, never production)."""

    from stockflow.config import AppConfig
    from stockflow.infrastructure.db.connection import connect
    from stockflow.infrastructure.db.migrations import migrate
    from stockflow.infrastructure.supabase_gateway import SupabaseGateway
    from stockflow.sync.engine import SyncEngine
    from stockflow.sync.worker import APPLIERS

    golden.all()
    env = os.environ
    gateway = SupabaseGateway(AppConfig(
        environment="staging", supabase_url=env["STOCKFLOW_STAGING_URL"],
        supabase_publishable_key=env["STOCKFLOW_STAGING_KEY"]))  # fmt: skip
    gateway.sign_in(env["STOCKFLOW_STAGING_EMAIL"], env["STOCKFLOW_STAGING_PASSWORD"])
    SyncEngine(golden.conn, gateway, APPLIERS).run_once()
    second = connect(tmp_path / "second.sqlite3")
    migrate(second, tmp_path / "backups")
    SyncEngine(second, gateway, APPLIERS).run_once()
    for party_id in (golden.buyer, golden.supplier, golden.sizer, golden.printer):
        assert books.party_balance(second, party_id) == golden.money(party_id)
    assert run_checks(second, OWNER).passed
