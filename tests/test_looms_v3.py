"""MS-05 (PRD Part 12 §8.3, BR-84): Double beam? and Weavers by shift; the old Default Weaver is kept."""

import json
from datetime import date

import pytest
from ops_support import OWNER, World, master
from test_master_pages import cells, fill, open_page

from stockflow.domain.errors import ValidationError
from stockflow.services import masters
from stockflow.services.detail_service import Ref, detail
from stockflow.services.field_service import FieldService
from stockflow.services.masters import MasterService
from stockflow.services.ops import queries
from stockflow.ui.main_window import MainWindow

LOOM = {"loom_no": "L-07", "loom_type": "Normal Power Loom", "width_in": "72"}


def weaver(conn, name="Akram"):
    return master(conn, "employee", {"name": name, "job": "Weaver", "pay_type": "Salary"})


def looms(conn, session=OWNER):
    return MasterService(conn, session, masters.LOOM)


def stored(conn, loom_id):
    return conn.execute("SELECT * FROM loom WHERE id=?", (loom_id,)).fetchone()


def legacy_loom(conn, weaver_id):
    """A loom saved before MS-05: a default weaver and no weavers by shift."""
    rid = master(conn, "loom", LOOM)
    conn.execute("UPDATE loom SET default_weaver_id=?, weavers=NULL WHERE id=?", (weaver_id, rid))
    return rid


def test_weavers_per_shift_and_double_beam_are_saved_and_uploaded(conn):
    akram, nadeem, bilal = weaver(conn), weaver(conn, "Nadeem"), weaver(conn, "Bilal")
    service = looms(conn)
    rid = service.create(LOOM | {"double_beam": True, "weavers": {"Morning": [akram, bilal], "Night": nadeem}})
    row = service.get(rid)
    assert row["double_beam"] == 1
    assert row["weavers"] == {"Morning": [akram, bilal], "Night": [nadeem]}
    assert row["weaver_names"] == "Morning: Akram, Bilal · Night: Nadeem"
    queued = conn.execute("SELECT * FROM outbox WHERE entity='loom'").fetchone()
    payload = json.loads(queued["payload"])
    assert payload["double_beam"] is True and payload["weavers"] == row["weavers"]
    assert "default_weaver_id" not in payload
    for employee in (akram, nadeem, bilal):  # every named weaver reaches the server first
        doc = conn.execute("SELECT client_doc_id FROM outbox WHERE entity_id=?", (employee,)).fetchone()[0]
        assert doc in queued["depends_on"]


@pytest.mark.parametrize("bad", [{"Evening": []}, {"Morning": ["nobody"]}, ["x"]])
def test_an_unknown_shift_or_weaver_is_refused(conn, bad):
    if isinstance(bad, dict) and "Evening" in bad:
        bad = {"Evening": [weaver(conn)]}
    with pytest.raises(ValidationError, match="weavers"):
        looms(conn).create(LOOM | {"weavers": bad})


def test_old_default_weaver_is_shown_as_the_first_shift_and_kept(conn):
    akram = weaver(conn)
    rid = legacy_loom(conn, akram)
    service = looms(conn)
    assert service.get(rid)["weavers"] == {"Morning": [akram]}
    assert service.get(rid)["weaver_names"] == "Morning: Akram"
    service.update(rid, {"weavers": {}})  # cleared for good: the old value does not come back
    assert service.get(rid)["weavers"] == {}
    assert stored(conn, rid)["default_weaver_id"] == akram


def test_a_downloaded_loom_keeps_its_weavers(conn):
    row = LOOM | {
        "id": "l1", "rpm": "144", "double_beam": True, "weavers": {"Night": ["e1"]},
        "active": True, "version": 3,
    }  # fmt: skip
    masters.stream_of(masters.LOOM).apply(conn, row)
    assert looms(conn).get("l1")["weavers"] == {"Night": ["e1"]}
    assert stored(conn, "l1")["double_beam"] == 1


def test_production_takes_the_weaver_of_its_shift(conn):
    w = World(conn)
    w.chain_to_loom()
    night = weaver(conn, "Nadeem")
    looms(conn).update(w.loom, {"weavers": {"Morning": [w.weaver], "Night": [night]}})
    for shift, expected in (("Morning", w.weaver), ("Night", night)):
        doc = w.production(shift=shift, weaver_id=None)
        data = conn.execute("SELECT data FROM document WHERE id=?", (doc,)).fetchone()[0]
        assert json.loads(data)["weaver_id"] == expected
    tile = next(t for t in queries.loom_board(conn, date(2026, 12, 10)) if t["loom_id"] == w.loom)
    assert tile["weaver"] == "Morning: Akram · Night: Nadeem"


def test_hidden_weavers_take_the_names_with_them(conn):
    rid = master(conn, "loom", LOOM | {"weavers": {"Morning": [weaver(conn)]}})
    FieldService(conn, OWNER).set("loom.weavers", "hidden", role="owner")
    assert not {"weavers", "weaver_names"} & set(looms(conn).get(rid))


def test_detail_view_names_the_weavers_and_double_beam(conn):
    akram = weaver(conn)
    rid = master(conn, "loom", LOOM | {"double_beam": True, "weavers": {"Morning": [akram]}})
    looms(conn).update(rid, {"weavers": {"Night": [akram]}})
    found = detail(conn, OWNER, Ref("loom", rid))
    assert dict(found.summary)["Weavers by Shift"] == "Night: Akram"
    assert dict(found.summary)["Double Beam?"] == "Yes"
    assert any("Akram" in row for row in found.history)


def test_page_saves_weavers_per_shift_and_shows_the_old_default_first(qtbot, conn):
    akram, nadeem = weaver(conn), weaver(conn, "Nadeem")
    rid = legacy_loom(conn, akram)
    page = open_page(qtbot, conn, "masters.looms")
    page.load(rid)
    field = page.form.field("weavers")
    assert field.value() == {"Morning": [akram]}
    field.set_value({"Morning": [akram], "Night": [nadeem]})
    fill(page, double_beam=True)
    page.save()
    assert looms(conn).get(rid)["weavers"] == {"Morning": [akram], "Night": [nadeem]}
    assert cells(page)["Weavers by Shift"] == "Morning: Akram · Night: Nadeem"
    assert cells(page)["Double Beam?"] == "Yes"


def test_page_keeps_a_deactivated_weaver_and_offers_a_new_one(qtbot, conn):
    akram = weaver(conn)
    rid = master(conn, "loom", LOOM | {"weavers": {"Morning": [akram]}})
    MasterService(conn, OWNER, masters.EMPLOYEE).set_active(akram, False)
    window = MainWindow(conn, OWNER)
    qtbot.addWidget(window)
    window.open_page("masters.looms")
    page = window.page("masters.looms")
    page.load(rid)
    nadeem = weaver(conn, "Nadeem")
    page.refresh_options()
    field = page.form.field("weavers")
    assert field.value() == {"Morning": [akram]}
    assert set(field.labels("Night")) == {"Nadeem"} and set(field.labels("Morning")) == {"Akram", "Nadeem"}
    field.set_value({"Morning": [akram], "Night": [nadeem]})
    page.save()
    assert looms(conn).get(rid)["weavers"] == {"Morning": [akram], "Night": [nadeem]}
