"""Client feedback 30 Dec 2026: Yarn Types come from the Lists master, and each can require a Lot Number."""

from __future__ import annotations

import json
from datetime import date

import pytest
from ops_support import OWNER, World
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QMessageBox

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.services.field_service import FieldService
from stockflow.services.masters import LIST_ITEM, MasterService, list_options, stream_of
from stockflow.services.ops import DocumentService
from stockflow.ui.main_window import MainWindow

MESSAGE = "Lot Number is required for the selected Yarn Type."

_WINDOWS: list[MainWindow] = []  # qtbot keeps only a weak reference


@pytest.fixture(autouse=True)
def no_boxes(monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: None)


@pytest.fixture
def w(conn):
    return World(conn)


def add_type(conn, name, required=False):
    values = {"kind": "yarn_type", "name": name, "lot_no_required": required}
    return MasterService(conn, OWNER, LIST_ITEM).create(values)


def change(conn, kind, **values):
    service = MasterService(conn, OWNER, LIST_ITEM)
    record = service.get(kind)
    service.update(kind, {f.name: record[f.name] for f in LIST_ITEM.fields if f.name in record} | values)


def typed(w, yarn_type, lot_no):
    return w.line(lot_no, "Tana") | {"yarn_type": yarn_type}


def lines_of(conn, doc_id):
    return json.loads(conn.execute("SELECT data FROM document WHERE id=?", (doc_id,)).fetchone()[0])["lines"]


def bora_page(qtbot, conn):
    win = MainWindow(conn, Session.builtin("owner", "u1"))
    qtbot.addWidget(win)
    _WINDOWS.append(win)
    win.open_page("operations.bora_entry")
    page = win.page("operations.bora_entry")
    page.reload()
    return page


def yarn_choices(page):
    column = next(c for c in page.grid.model.columns if c.name == "yarn_type")
    return [code for code, _ in column.options]


def test_a_new_type_reaches_an_open_bora_form_and_survives_a_restart(qtbot, conn, w, db_path):
    page = bora_page(qtbot, conn)
    assert "PV-TEST" not in yarn_choices(page)
    add_type(conn, "PV-TEST")  # offline: nothing is uploaded
    page.reload()  # what showing the page again does
    assert "PV-TEST" in yarn_choices(page)
    waiting = conn.execute("SELECT rpc, payload FROM outbox WHERE status='pending' ORDER BY seq DESC").fetchone()
    assert waiting[0] == "sf_upsert_list_item" and json.loads(waiting[1])["name"] == "PV-TEST"
    again = connect(db_path)
    try:
        assert "PV-TEST" in yarn_choices(bora_page(qtbot, again))
    finally:
        _WINDOWS.pop().close()
        again.close()


def test_a_downloaded_type_and_its_rule_apply_on_another_pc(conn, w):
    row = {"id": "y-pv", "kind": "yarn_type", "code": "PV", "name": "PV", "active": True, "lot_no_required": True,
           "sort_no": 1000, "version": 1}  # fmt: skip
    stream_of(LIST_ITEM).apply(conn, row)
    assert ("PV", "PV") in list_options(conn, "yarn_type")
    with pytest.raises(ValidationError, match=MESSAGE):
        w.bora(lines=[typed(w, "PV", "")])


def test_lot_number_is_needed_only_where_the_type_says_so(conn, w):
    add_type(conn, "PV", required=True)
    cotton = w.bora(lines=[typed(w, "Cotton", "")])
    assert lines_of(conn, cotton)[0]["lot_no"] and lines_of(conn, cotton)[0]["lot_no_auto"]
    before = conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0]
    for empty in ("", "   ", None):
        with pytest.raises(ValidationError, match=MESSAGE):
            w.bora(lines=[typed(w, "PV", empty)])
    assert conn.execute("SELECT COUNT(*) FROM outbox").fetchone()[0] == before  # nothing half saved
    doc = w.bora(lines=[typed(w, "PV", "PV-001")])
    assert lines_of(conn, doc)[0]["lot_no_auto"] is False


def test_editing_respects_the_rule_and_old_entries_stay_valid(conn, w):
    kind = add_type(conn, "PV")
    doc = w.bora(lines=[typed(w, "PV", "")])  # before the rule: the number was assigned
    change(conn, kind, lot_no_required=True)
    old = lines_of(conn, doc)[0]
    revision = w.svc.get(doc)["revision"]
    data = dict(w.svc.get(doc)["data"])
    # unchanged, the entry still saves
    w.svc.save("bora_entry", data, doc_id=doc, based_on=revision, reason="check", accept_warnings=True)
    assert lines_of(conn, doc)[0]["lot_no"] == old["lot_no"]
    data["lines"] = [old | {"lot_no": ""}]
    with pytest.raises(ValidationError, match=MESSAGE):
        w.svc.save("bora_entry", data, doc_id=doc, based_on=w.svc.get(doc)["revision"], reason="x")


def test_a_deactivated_type_is_refused_on_a_new_entry(conn, w):
    kind = add_type(conn, "PV")
    change(conn, kind, active=False)
    with pytest.raises(ValidationError):
        w.bora(lines=[typed(w, "PV", "PV-1")])


def test_only_a_yarn_type_takes_the_rule(conn):
    with pytest.raises(ValidationError):
        MasterService(conn, OWNER, LIST_ITEM).create({"kind": "grade", "name": "C", "lot_no_required": True})


def test_the_grid_marks_the_empty_cell_as_soon_as_the_type_changes(qtbot, conn, w):
    add_type(conn, "PV", required=True)
    page = bora_page(qtbot, conn)
    model = page.grid.model
    model.add_line()
    names = [c.name for c in model.columns]
    lot = model.index(0, names.index("lot_no"))
    assert model.setData(model.index(0, names.index("yarn_type")), "Cotton")
    assert model.data(lot, Qt.ItemDataRole.DisplayRole) == ""
    assert model.setData(model.index(0, names.index("yarn_type")), "PV")
    assert model.data(lot, Qt.ItemDataRole.DisplayRole) == "Required *"
    assert model.setData(lot, "L-1")
    assert model.data(lot, Qt.ItemDataRole.DisplayRole) == "L-1"


def test_a_quality_can_be_woven_from_a_new_type(conn, w):
    add_type(conn, "PV")
    values = {"tana_count": "30", "tana_yarn_type": "PV", "bana_count": "30", "bana_yarn_type": "PV",
              "epi": "70", "ppi": "60", "width_in": "63", "weave": "Plain"}  # fmt: skip
    from stockflow.services.masters import QUALITY

    MasterService(conn, OWNER, QUALITY).create(values)
    with pytest.raises(ValidationError):
        MasterService(conn, OWNER, QUALITY).create(values | {"tana_yarn_type": "Nylon", "ppi": "61"})


def test_a_user_who_cannot_see_the_lot_number_cannot_save_a_type_that_needs_it(conn, w):
    add_type(conn, "PV", required=True)
    FieldService(conn, OWNER).set("bora_entry.lot_no", "hidden", role="manager")
    w.svc = DocumentService(conn, Session.builtin("manager", "u2"))
    with pytest.raises(ValidationError, match=MESSAGE):
        w.bora(lines=[typed(w, "PV", "PV-9")])
    w.bora(lines=[typed(w, "Cotton", "")])  # other types are not affected


def test_opening_stock_already_asks_every_yarn_line_for_a_lot_number(conn, w):
    add_type(conn, "PV", required=True)
    line = {"yarn_type": "PV", "count": "30", "total_lbs": "100", "cost_per_lb": "300", "use": "Tana"}
    with pytest.raises(ValidationError, match="required"):
        w.save("opening_yarn", {"date": date(2026, 12, 1), "owner": "own", "lines": [line]})
