"""Stock movements (INV-01 to INV-04, INV-E3, INV-E5): append-only, exact, keyed by place."""

import sqlite3
from decimal import Decimal

import pytest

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
}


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
