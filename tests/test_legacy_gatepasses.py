"""Operations gatepasses behind the legacy switch (P6R-08; BR-71, INV-08, ADR-0004 §3).

Off (v3, the default): Bora Entry, Sizing Input, Sizing Output and client beams write no gatepass and take no
number. Saved rows stay and are voided by the normal reversal. On: the v2 behaviour.
"""

from datetime import date

import pytest
from ops_support import World, legacy_gatepasses

from stockflow.infrastructure.db.connection import transaction
from stockflow.services.number_series import LocalSeries


def passes(conn, doc, *, voided=False):
    return [
        r[0]
        for r in conn.execute(
            "SELECT gatepass_no FROM gatepass_live WHERE source_id=? AND id "
            f"{'' if voided else 'NOT '}IN (SELECT gatepass_id FROM gatepass_event_live WHERE kind='voided') "
            "ORDER BY id",
            (doc,),
        )
    ]


@pytest.fixture
def w(conn):
    return World(conn)


def operations(w):
    """One of each entry that made a gatepass in v2."""
    bora = w.bora()
    si = w.sizing_input()
    so = w.sizing_output(si)
    client = w.save("client_beams", {
        "date": date(2026, 12, 9), "party_id": w.client, "quality_id": w.quality,
        "beams_in": [{"beam_no": "CB-1", "ends": "4788", "length": "1080", "weight": "248"}]})  # fmt: skip
    return {"bora_entry": bora, "sizing_input": si, "sizing_output": so, "client_beams": client}


def test_br71_switch_off_by_default_new_entries_make_no_gatepass(w):
    for doc in operations(w).values():
        assert passes(w.conn, doc) == []
        assert w.svc.get(doc)["data"]["gatepass_no"] is None
    assert w.conn.execute("SELECT count(*) FROM gatepass").fetchone()[0] == 0
    # no number was used up
    with transaction(w.conn):
        assert LocalSeries().next(w.conn, "gatepass_in", date(2026, 12, 9)) == "GP-IN-001"
        assert LocalSeries().next(w.conn, "gatepass_out", date(2026, 12, 9)) == "GP-OUT-001"


def test_switch_on_restores_the_v2_gatepasses(w):
    legacy_gatepasses(w.conn)
    for doc in operations(w).values():
        assert passes(w.conn, doc) == [w.svc.get(doc)["data"]["gatepass_no"]]


def test_old_gatepasses_stay_readable_and_cancel_with_the_switch_off(w):
    legacy_gatepasses(w.conn)
    docs = operations(w)
    legacy_gatepasses(w.conn, False, 3)
    for name in ("client_beams", "sizing_output", "sizing_input", "bora_entry"):
        number = w.svc.get(docs[name])["data"]["gatepass_no"]
        assert passes(w.conn, docs[name]) == [number]
        w.svc.cancel(docs[name], "entered in error")
        assert passes(w.conn, docs[name]) == []
        assert passes(w.conn, docs[name], voided=True) == [number]


def test_editing_an_old_entry_voids_its_gatepass_and_makes_none(w):
    legacy_gatepasses(w.conn)
    doc = w.bora()
    number = w.svc.get(doc)["data"]["gatepass_no"]
    legacy_gatepasses(w.conn, False, 3)
    w.svc.save("bora_entry", w.svc.get(doc)["data"] | {"notes": "corrected"}, doc_id=doc, reason="typo",
               accept_warnings=True)  # fmt: skip
    assert passes(w.conn, doc) == [] and passes(w.conn, doc, voided=True) == [number]
    assert w.svc.get(doc)["data"]["gatepass_no"] is None
    assert w.conn.execute("SELECT count(*) FROM gatepass").fetchone()[0] == 1
