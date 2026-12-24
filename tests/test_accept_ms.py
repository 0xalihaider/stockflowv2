"""Acceptance tests of Phase MS (ROADMAP MS-01 to MS-04, MS-08 to MS-11). Server SQL halves are in supabase/tests."""

from decimal import Decimal

import pytest
from test_master_pages import OWNER, cells, fill, no_message_boxes, open_page  # noqa: F401
from test_masters import Q01

from stockflow.domain import formulas
from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import available, migrate
from stockflow.services import masters
from stockflow.services.masters import MasterService
from stockflow.services.party_service import RATES, PartyService
from stockflow.services.quality_info import quality_info

MANAGER = Session.builtin("manager", "u2")


def make(conn, master, data, session=OWNER):
    return MasterService(conn, session, master).create(data)


# -- MS-01, MS-02: parties -------------------------------------------------------------------------------------
def test_ms01_every_processor_role_rate_and_address_is_kept(conn):
    service = PartyService(conn, OWNER)
    rates = {name: str(10 + i) for i, (name, _) in enumerate(RATES)}
    pid = service.create(
        {"party_name": "Printers", "party_type": "Company", "roles": ["Printer", "Packer", "Other Processor"],
         "delivery_addresses": ["Gate 1", "Gate 2"], **rates}
    )  # fmt: skip
    row = service.get(pid)
    assert sorted(row["roles"]) == ["Other Processor", "Packer", "Printer"]
    assert row["delivery_addresses"] == ["Gate 1", "Gate 2"]
    assert {name: row[name] for name, _ in RATES} == {name: Decimal(v) for name, v in rates.items()}
    assert row["cloth_held"] == 0


@pytest.mark.parametrize("name", [name for name, _ in RATES])
def test_ms01_a_manager_cannot_set_a_rate(conn, name):
    with pytest.raises(PermissionDenied):
        PartyService(conn, MANAGER).create({"party_name": "P", "party_type": "Company", "roles": ["Buyer"], name: "5"})


def test_ms02_add_a_printer_with_two_addresses(qtbot, conn):
    page = open_page(qtbot, conn, "masters.parties")
    fill(page, party_name="Ink Works", roles=["Printer"], delivery_addresses=["Gate 1", "Gate 2"])
    page.save()
    pid = page.model.row(0)["id"]
    assert PartyService(conn, OWNER).get(pid)["delivery_addresses"] == ["Gate 1", "Gate 2"]
    page.table.clicked.emit(page.model.index(0, 0))
    shown = detail_text(page.detail)
    assert "Gate 2" in shown and "Cloth Held" in shown and "Current Balance" in shown


def detail_text(widget):
    from PySide6.QtWidgets import QLabel, QTableWidget

    parts = [label.text() for label in widget.findChildren(QLabel)]
    for table in widget.findChildren(QTableWidget):
        for r in range(table.rowCount()):
            parts += [table.item(r, c).text() for c in range(table.columnCount()) if table.item(r, c)]
    return "\n".join(parts)


# -- MS-03, MS-04: quality -------------------------------------------------------------------------------------
def test_ms03_selvedge_ends_are_added_as_in_f01(conn):
    qid = make(conn, masters.QUALITY, Q01 | {"selvedge_ends": "40"})
    row = MasterService(conn, OWNER, masters.QUALITY).get(qid)
    assert row["total_ends"] == formulas.total_ends(Decimal(76), Decimal(63), Decimal(40)) == 4828


def test_ms03_the_same_recipe_twice_is_refused(conn):
    make(conn, masters.QUALITY, Q01)
    with pytest.raises(ValidationError, match="already exists"):
        make(conn, masters.QUALITY, Q01)


def test_ms03_a_quality_with_stock_cannot_be_switched_off(conn, monkeypatch):
    qid = make(conn, masters.QUALITY, Q01)
    monkeypatch.setattr(masters, "quality_stock", lambda c, i: [("Grey", Decimal(5), "m")])
    with pytest.raises(ValidationError, match="stock"):
        MasterService(conn, OWNER, masters.QUALITY).set_active(qid, False)
    assert MasterService(conn, OWNER, masters.QUALITY).get(qid)["active"]


@pytest.mark.parametrize(("name", "value"), [("epi", "19"), ("ppi", "201"), ("tana_count", "5"), ("bana_count", "121")])
def test_ms03_values_outside_the_normal_range_warn_but_save(conn, name, value):
    qid = make(conn, masters.QUALITY, Q01 | {name: value})
    assert masters.quality_warnings(MasterService(conn, OWNER, masters.QUALITY).get(qid))


def test_ms04_info_shows_ends_and_gsm(conn):
    qid = make(conn, masters.QUALITY, Q01 | {"selvedge_ends": "40"})
    shown = {name: text for name, _label, text in quality_info(conn, OWNER, qid)}
    assert (shown["total_ends"].replace(",", ""), shown["gsm"]) == ("4828", "119")


@pytest.mark.parametrize("key", ["operations.bora_entry", "sales.invoice"])
def test_ms04_the_info_panel_is_on_the_entry_screen(qtbot, conn, key):
    qid = make(conn, masters.QUALITY, Q01)
    page = open_page(qtbot, conn, key)
    page.quality_info.show_quality(qid)
    assert page.quality_info.values["total_ends"].text().replace(",", "") == "4788"


# -- MS-08 to MS-10: process types, designs, packing specs -----------------------------------------------------
def test_ms08_printing_and_packing_are_seeded(conn):
    rows = {r["name"]: r for r in MasterService(conn, OWNER, masters.PROCESS_TYPE).list_page()}
    printing, packing = rows["Printing"], rows["Packing"]
    assert (printing["allowed_loss_pct"], printing["charge_basis"]) == (6, "Per meter received")
    assert (packing["allowed_loss_pct"], packing["charge_basis"]) == (1, "Per piece")


def test_ms08_ms09_new_types_designs_and_specs_need_no_code_cc38(conn):
    dyeing = make(conn, masters.PROCESS_TYPE, {"name": "Dyeing", "output_stage": "Dyed"})
    design = make(conn, masters.DESIGN, {"design_no": "D-1", "name": "Rose", "process_type_id": dyeing,
                                         "colour_ways": ["Red", "Blue"]})  # fmt: skip
    spec = make(conn, masters.PACKING_SPEC, {"name": "Suit", "piece_length_m": "4.5", "pieces_per_pack": "10"})
    assert MasterService(conn, OWNER, masters.DESIGN).get(design)["colour_ways"] == ["Red", "Blue"]
    row = MasterService(conn, OWNER, masters.PACKING_SPEC).get(spec)
    assert (row["piece_length_m"], row["pieces_per_pack"]) == (Decimal("4.5"), 10)


RATED = [
    (masters.PROCESS_TYPE, {"name": "Dyeing", "output_stage": "Dyed"}, "allowed_loss_pct"),
    (masters.PACKING_SPEC, {"name": "S", "piece_length_m": "4", "pieces_per_pack": "2"}, "material_cost_per_piece"),
]


@pytest.mark.parametrize(("master", "data", "rate"), RATED)
def test_ms10_a_manager_adds_but_cannot_set_the_rate(conn, master, data, rate):
    with pytest.raises(PermissionDenied):
        make(conn, master, data | {rate: "3"}, MANAGER)
    make(conn, master, data, MANAGER)


@pytest.mark.parametrize(
    ("tab", "values"),
    [
        (0, {"name": "Dyeing", "output_stage": "Dyed"}),
        (2, {"name": "Suit", "piece_length_m": "4.5", "pieces_per_pack": "10"}),
    ],
)
def test_ms10_add_from_the_page(qtbot, conn, tab, values, no_message_boxes):  # noqa: F811
    page = open_page(qtbot, conn, "masters.process_types").widget(tab)
    before = page.model.rowCount()
    fill(page, **values)
    page.save()
    assert page.model.rowCount() == before + 1, no_message_boxes
    assert values["name"] in [cells(page, i).get("Name") for i in range(page.model.rowCount())]


# -- MS-11: expense heads --------------------------------------------------------------------------------------
def heads(conn):
    names = [r[0] for r in conn.execute("SELECT name FROM expense_head")]
    return [names.count(n) for n in ("Packing material", "Bad debts – workers")]


def test_ms11_new_database_has_both_heads_once(conn):
    assert heads(conn) == [1, 1]


def test_ms11_an_old_database_gets_both_heads_on_upgrade(tmp_path, monkeypatch):
    from stockflow.infrastructure.db import migrations

    every = available()
    old = [m for m in every if m[0] < 40]
    conn = connect(tmp_path / "old.sqlite3")
    monkeypatch.setattr(migrations, "available", lambda: old)
    migrate(conn, tmp_path / "backups")
    assert heads(conn) == [0, 0]
    monkeypatch.setattr(migrations, "available", lambda: every)
    migrate(conn, tmp_path / "backups")
    assert heads(conn) == [1, 1]
    conn.close()
