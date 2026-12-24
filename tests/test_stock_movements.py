"""Stock movements (INV-01 to INV-04, INV-E3, INV-E5): append-only, exact, keyed by place."""

import sqlite3
from decimal import Decimal

import pytest

from stockflow.domain.errors import ValidationError
from stockflow.infrastructure.db import migrations
from stockflow.infrastructure.db.connection import connect
from stockflow.services.ops.base import check_not_negative

BASE = {
    "move_date": "2026-12-18",
    "owner": "own",
    "source_type": "bora",
    "source_id": "doc-1",
    "source_no": "BE-0001",
    "created_at": "2026-12-18T09:00:00+00:00",
}
PLACES = {  # place -> the columns it is keyed by (INVENTORY_RULES §1) and its unit
    "tana_store": ({"lot_id": "l1"}, "lbs"),
    "at_sizing": ({"lot_id": "l1", "sizing_party_id": "p1", "sizing_input_id": "s1"}, "lbs"),
    "bana_store": ({"lot_id": "l1"}, "lbs"),
    "beams_ready": ({"beam_id": "b1"}, "beam"),
    "on_loom": ({"beam_id": "b1", "loom_id": "m1"}, "m"),
    "grey_cloth": ({"than_id": "t1", "quality_id": "q1", "grade": "A"}, "m"),
    "waste": ({"waste_source": "sizing"}, "lbs"),
    # v3 (Part 3 §3.4, Part 7 §7.0, Part 8 §4.4)
    "on_loom_bana": ({"lot_id": "l1", "beam_id": "b1", "loom_id": "m1"}, "lbs"),
    "at_processor": ({"than_id": "t1", "processor_party_id": "p1", "issue_id": "i1", "input_stage": "grey"}, "m"),
    "printed": ({"printed_lot_id": "pl1", "grade": "A"}, "m"),
    "packed": ({"packed_lot_id": "pk1"}, "pcs"),
    "fents": ({"fent_lot_id": "f1", "quality_id": "q1"}, "m"),
    "sold_awaiting_dispatch": ({"than_id": "t1", "sale_id": "sa1"}, "m"),
}
SOURCE_TYPES = (  # noqa: SIM905 - INV-03; "beam_finished" is the built name of Beam Finish
    "bora purchase_return sizing_in sizing_out beam_receipt beam_load beam_transfer beam_finished production "
    "bana_issue doffing process_issue process_receipt inhouse_packing unpack regrade split use_change sale "
    "dispatch return delivery waste_disposal adjustment opening waste_sale"
).split()
WASTE_TYPES = ("sizing", "bana", "beam_ends", "loom_sweep", "processing_loss", "cloth_cut")  # Part 8 §4.5


def add(conn, row_id="m1", place="tana_store", quantity=Decimal("500"), **changes):
    keys, unit = PLACES[place]
    row = BASE | {"id": row_id, "place": place, "quantity": quantity, "unit": unit} | keys | changes
    conn.execute(
        f"INSERT INTO stock_movement ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",  # noqa: S608
        list(row.values()),
    )


def total(conn):
    return conn.execute("SELECT count(*) FROM stock_movement").fetchone()[0]


@pytest.mark.parametrize("place", PLACES)
def test_each_place_takes_a_movement_and_needs_its_keys(conn, place):
    add(conn, "ok", place)
    for key in PLACES[place][0]:
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, f"no-{key}", place, **{key: None})
    with pytest.raises(sqlite3.IntegrityError):
        add(conn, "bad-unit", place, unit="kg")  # one stored unit; kg is shown by conversion
    assert total(conn) == 1


def test_quantities_keep_every_digit(conn):
    add(conn, quantity=Decimal("-1234567890.123456789"))
    row = conn.execute("SELECT quantity, typeof(quantity) FROM stock_movement").fetchone()
    assert (row[0], row[1]) == (Decimal("-1234567890.123456789"), "text")


# A float cannot be refused here (SQLite turns it into text first): services refuse it with to_decimal.
@pytest.mark.parametrize(
    "changes",
    [
        {"quantity": Decimal("0.00")},
        {"quantity": "ten"},
        {"owner": "client"},  # whose?
        {"owner_party_id": "p1"},  # own stock has no client
        {"source_type": "guess"},
        {"source_no": None},
    ],
)
def test_a_bad_movement_is_refused(conn, changes):
    with pytest.raises(sqlite3.IntegrityError):
        add(conn, **changes)


def test_client_stock_names_its_client(conn):
    add(conn, owner="client", owner_party_id="p1")
    assert total(conn) == 1


@pytest.mark.parametrize(
    "statement",
    [
        "UPDATE stock_movement SET quantity='1'",
        "DELETE FROM stock_movement",
        "INSERT OR REPLACE INTO stock_movement SELECT * FROM stock_movement",
    ],
)
def test_movements_cannot_be_changed_or_removed(conn, statement):
    add(conn)
    with pytest.raises(sqlite3.IntegrityError, match="append-only"):
        conn.execute(statement)
    assert conn.execute("SELECT quantity FROM stock_movement").fetchone()[0] == Decimal("500")


def test_a_company_column_can_be_added_later(conn):
    add(conn)
    conn.execute("ALTER TABLE stock_movement ADD COLUMN company_id TEXT NOT NULL DEFAULT 'main'")  # OQ-09
    assert conn.execute("SELECT company_id FROM stock_movement").fetchone()[0] == "main"


def test_every_source_type_and_waste_type_is_taken_and_no_other(conn):
    for n, source in enumerate(SOURCE_TYPES):
        add(conn, f"s{n}", source_type=source)
    for n, waste in enumerate(WASTE_TYPES):
        add(conn, f"w{n}", "waste", waste_source=waste)
    for place, changes in (("waste", {"waste_source": "dust"}), ("waste", {"source_type": "fent"})):
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, "bad", place, **changes)
    with pytest.raises(sqlite3.IntegrityError):
        conn.execute(
            "INSERT INTO stock_movement (id, move_date, place, owner, quantity, unit, source_type, source_id, "
            "source_no, created_at) VALUES ('bad', '2026-12-18', 'shop', 'own', '1', 'm', 'bora', 'd', 'n', 't')"
        )
    assert total(conn) == len(SOURCE_TYPES) + len(WASTE_TYPES)


@pytest.mark.parametrize("unit", ["pcs", "pack", "carton", "bale"])
def test_packed_goods_are_counted_not_measured(conn, unit):
    add(conn, "ok", "packed", unit=unit)
    with pytest.raises(sqlite3.IntegrityError):
        add(conn, "bad", "packed", unit="m")


def test_cc31_a_processing_issue_takes_grey_or_printed_cloth(conn):
    add(conn, "printed", "at_processor", than_id=None, printed_lot_id="pl1", input_stage="printed")
    for n, changes in enumerate(({"input_stage": "dyed"}, {"than_id": None})):
        with pytest.raises(sqlite3.IntegrityError):
            add(conn, f"bad{n}", "at_processor", **changes)


def test_process_loss_leaves_the_processor_as_non_physical_waste(conn):  # ADR-0004 §4.4
    add(conn, "loss", "at_processor", Decimal("-20"), waste_source="processing_loss", source_type="process_receipt")
    assert total(conn) == 1


@pytest.mark.parametrize("key", ["lot_id", "waste_source", "packed_lot_id", "fent_lot_id", "printed_lot_id"])
def test_other_sales_also_wait_for_dispatch(conn, key):  # INV-10: yarn, waste and cloth items
    value = "sizing" if key == "waste_source" else "x"
    add(conn, "ok", "sold_awaiting_dispatch", than_id=None, **{key: value})
    assert total(conn) == 1


@pytest.mark.parametrize(
    ("place", "key"),
    [("printed", "printed_lot_id"), ("packed", "packed_lot_id"), ("fents", "fent_lot_id")],
)
def test_a_document_may_not_leave_one_processed_lot_below_zero(conn, place, key):  # INV-05
    add(conn, "in", place, Decimal("10"), source_id="other")
    add(conn, "other-lot", place, Decimal("10"), source_id="other", **{key: "second"})
    add(conn, "out", place, Decimal("-11"))
    with pytest.raises(ValidationError):
        check_not_negative(conn, "doc-1")


def test_upgrade_keeps_every_movement(db_path, tmp_path, monkeypatch):
    released = migrations.available()
    monkeypatch.setattr(migrations, "available", lambda: [m for m in released if m[0] < 20])
    conn = connect(db_path)
    try:
        migrations.migrate(conn)
        for place in list(PLACES)[:7]:  # the places of loc 0011
            add(conn, place, place, Decimal("-1234567890.123456789"), owner="client", owner_party_id="p1")
        add(conn, "undo", reverses_id="tana_store", client_doc_id="c1")
        select = "SELECT * FROM stock_movement ORDER BY id"
        before = [dict(r) for r in conn.execute(select)]
        live = conn.execute("SELECT count(*) FROM stock_movement_live").fetchone()[0]

        monkeypatch.setattr(migrations, "available", lambda: released)
        migrations.migrate(conn, tmp_path / "bk")

        after = [dict(r) for r in conn.execute(select)]
        assert [{k: row[k] for k in before[0]} for row in after] == before
        assert conn.execute("SELECT count(*) FROM stock_movement_live").fetchone()[0] == live
        add(conn, "new", "printed")
        for statement in ("UPDATE stock_movement SET quantity='1'", "DELETE FROM stock_movement"):
            with pytest.raises(sqlite3.IntegrityError, match="append-only"):
                conn.execute(statement)
        with pytest.raises(sqlite3.IntegrityError, match="append-only"):
            conn.execute("INSERT OR REPLACE INTO stock_movement SELECT * FROM stock_movement WHERE id='new'")
    finally:
        conn.close()
