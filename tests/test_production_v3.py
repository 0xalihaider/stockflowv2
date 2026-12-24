"""P6R-14: Daily Production v3 (PRD Part 6 §2.7; BR-27, INV-11, INV-R3)."""

import json
from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow.domain.errors import ValidationError
from stockflow.services import reconciliation
from stockflow.services.feature_service import apply_server_row
from stockflow.services.ops import queries
from stockflow.services.posting import Posting
from stockflow.services.settings_service import SettingsService

D = Decimal
FINISH = date(2026, 12, 20)


@pytest.fixture
def w(conn):
    return World(conn)


def legacy_posting(w, timing, on=True):
    SettingsService(w.conn, OWNER).set("bana_wastage_posting", timing)
    if on:
        apply_server_row(w.conn, {"key": "legacy_bana_posting", "enabled": True, "version": 2})


def on_loom_bana(w):
    return w.stock("on_loom_bana")


def waste(w):
    return w.stock("waste", waste_source="bana")


def rows_of(w, doc):
    sql = "SELECT place, quantity, lot_id, beam_id, loom_id FROM stock_movement WHERE source_id=?"
    return {r["place"]: r for r in w.conn.execute(sql, (doc,))}


def finish(w, load):
    return w.save("beam_finish", {"date": FINISH, "load_id": load})


def doff(w, meters="30"):
    return w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": meters, "grade": "A"})


def test_bana_moves_from_store_to_on_loom(w):
    w.chain_to_loom()
    doc = w.production()
    rows = rows_of(w, doc)
    assert D(rows["bana_store"]["quantity"]) == -6 and D(rows["on_loom_bana"]["quantity"]) == 6
    there = rows["on_loom_bana"]
    assert (there["lot_id"], there["beam_id"], there["loom_id"]) == (w.lot("B-032"), w.beam("BM-0101"), w.loom)
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 494 and on_loom_bana(w) == 6 and waste(w) == 0
    assert reconciliation.reconcile(w.conn) == []
    w.svc.cancel(doc, "x")
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 500 and on_loom_bana(w) == 0


def test_production_has_no_pay_only_picks_and_the_weaver(w):
    w.chain_to_loom()
    before = {t: w.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in ("ledger_line", "cash_line")}
    doc = w.production()
    data = w.svc.get(doc)["data"]
    assert not [k for k in data if any(x in k for x in ("wage", "pay", "amount", "rate", "earn"))]
    assert data["weaver_id"] == w.weaver and D(data["picks"]) > 0 and D(data["bana_expected"]) > 0
    assert w.conn.execute("SELECT count(*) FROM worker_line").fetchone()[0] == 0
    assert {t: w.conn.execute(f"SELECT count(*) FROM {t}").fetchone()[0] for t in before} == before


def test_cc11_over_use_is_only_information_and_bana_waits_on_the_loom(w):
    w.chain_to_loom()
    w.production(bana_lbs="10", accept_warnings=False)  # 5.86 expected: no warning on the entry
    assert on_loom_bana(w) == 10 and waste(w) == 0


def test_cc11_beam_finish_posts_the_waste_and_empties_the_loom(w):
    _, load = w.chain_to_loom()
    entry = w.production(bana_lbs="10")
    expected = D(w.svc.get(entry)["data"]["bana_expected"])
    than = doff(w)  # P6R-16: the last than first
    done = finish(w, load)
    assert waste(w) == 10 - expected and on_loom_bana(w) == 0
    assert reconciliation.reconcile(w.conn) == []
    with pytest.raises(ValidationError, match="used"):
        w.svc.cancel(entry, "x")
    w.svc.cancel(done, "not finished")
    assert on_loom_bana(w) == 10 - expected and waste(w) == 0
    w.svc.cancel(than, "x")
    assert on_loom_bana(w) == 10
    w.svc.cancel(entry, "x")
    assert on_loom_bana(w) == 0


@pytest.mark.parametrize("timing", ["entry", "doffing"])
def test_the_old_timings_are_ignored_while_the_legacy_switch_is_off(w, timing):
    w.chain_to_loom()
    legacy_posting(w, timing, on=False)
    entry = w.production(bana_lbs="10")
    doff(w)  # the cloth takes its bana (BR-28); the excess stays on the loom
    assert waste(w) == 0 and on_loom_bana(w) == 10 - D(w.svc.get(entry)["data"]["bana_expected"])


@pytest.mark.parametrize("timing", ["entry", "doffing"])
def test_legacy_timing_takes_the_excess_off_the_loom_once(w, timing):
    _, load = w.chain_to_loom()
    legacy_posting(w, timing)
    entry = w.production(bana_lbs="10")
    expected = D(w.svc.get(entry)["data"]["bana_expected"])
    than = doff(w)
    assert waste(w) == (10 - expected) and on_loom_bana(w) == 0  # the rest went into the cloth (BR-28)
    assert reconciliation.reconcile(w.conn) == []
    if timing == "doffing":
        w.svc.cancel(than, "x")
        assert waste(w) == 0 and on_loom_bana(w) == 10
        doff(w)
    finish(w, load)
    assert waste(w) == 10 - expected and on_loom_bana(w) == 0


def as_version_2(w, monkeypatch, **over):
    """An entry saved before P6R-14: the bana left the store for good and nothing went to the loom."""
    real = Posting.movement

    def no_loom_bana(self, source, place, *a, **k):
        return "" if place == "on_loom_bana" else real(self, source, place, *a, **k)

    monkeypatch.setattr(Posting, "movement", no_loom_bana)
    doc = w.production(**over)
    monkeypatch.setattr(Posting, "movement", real)
    data = json.loads(w.conn.execute("SELECT data FROM document WHERE id=?", (doc,)).fetchone()[0])
    del data["bana_held"]
    w.conn.execute("UPDATE document SET data=? WHERE id=?", (json.dumps(data), doc))
    return doc


@pytest.mark.parametrize("timing", ["beam_finished", "doffing"])
def test_old_entries_keep_their_movements_and_still_reconcile(w, monkeypatch, timing):
    _, load = w.chain_to_loom()
    legacy_posting(w, timing, on=timing == "doffing")
    old = as_version_2(w, monkeypatch, bana_lbs="10")
    new = w.production(shift="Night", bana_lbs="7", stop_min="0")
    expected = sum(D(w.svc.get(d)["data"]["bana_expected"]) for d in (old, new))
    assert set(rows_of(w, old)) == {"bana_store", "on_loom"}
    doff(w, "60")
    if timing == "doffing":  # only the new entry put bana on the loom: its excess to waste, the rest to cloth
        assert on_loom_bana(w) == 0 and waste(w) == 17 - expected
    finish(w, load)
    assert waste(w) == 17 - expected and on_loom_bana(w) == 0
    assert w.stock("bana_store", lot_id=w.lot("B-032")) == 483
    assert reconciliation.reconcile(w.conn) == []


def test_cc12_only_bana_of_the_same_count_and_owner_is_offered(w):
    w.chain_to_loom()
    w.bora(lines=[w.line("B-40", "Bana", count="40")])
    w.bora(party_id=w.client, owner="client", lines=[w.line("C-B", "Bana", rate="0")])
    assert [key for key, _ in queries.bana_lots_for(w.conn, w.loom)] == [w.lot("B-032")]
    assert queries.bana_lots_for(w.conn, None) == []
    with pytest.raises(ValidationError, match="count"):
        w.production(bana_lot_id=w.lot("B-40"))
    with pytest.raises(ValidationError, match="owner"):
        w.production(bana_lot_id=w.lot("C-B"))
