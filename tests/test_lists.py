"""MS-06 (BR-88): the Lists master. Entries store an item's `code`; a rename changes only its `name`."""

import sqlite3
from decimal import Decimal

import pytest
from masters_support import FakeServer, push

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.domain.settings import DEFAULTS
from stockflow.services import masters
from stockflow.services.conflict_service import ConflictService
from stockflow.services.masters import MasterService, list_options
from stockflow.sync import worker
from stockflow.sync.pull import pull_stream

OWNER = Session.builtin("owner", "u1")


def service(conn, role="owner"):
    return MasterService(conn, Session.builtin(role, "u1"), masters.LIST_ITEM)


def codes(conn, kind):
    return [code for code, _ in list_options(conn, kind)]


def item(conn, kind, code):
    return next(r for r in service(conn).list_page(active_only=False) if (r["kind"], r["code"]) == (kind, code))


def test_seeds_equal_the_old_constants_and_settings(conn):
    assert codes(conn, "stop_reason") == [
        "Warp break", "Weft break", "Beam change", "Power cut", "No weaver", "Mechanical", "Air pressure", "Other",
    ]  # fmt: skip
    assert codes(conn, "grade") == ["A", "B", "Rag", "Fent"]
    assert codes(conn, "yarn_type") == ["Cotton", "PC", "Polyester", "Other"]
    assert codes(conn, "job") == list(masters.JOBS)
    assert codes(conn, "waste_type") == ["sizing", "bana", "beam_ends", "loom_sweep", "processing_loss", "cloth_cut"]
    assert codes(conn, "unit") == ["lbs", "kg", "bags", "m", "pcs", "pack", "carton", "bale"]
    shifts = [{"name": c, "hours": str(item(conn, "shift", c)["hours"])} for c in codes(conn, "shift")]
    assert shifts == DEFAULTS["shifts"]
    assert item(conn, "grade", "A")["sale_rate_pct"] == 100
    assert item(conn, "grade", "B")["sale_rate_pct"] is None  # not known: the Owner sets it
    assert item(conn, "waste_type", "bana")["disposal_action"] is None  # OQ-17: no global default


def test_the_waste_types_are_the_stock_waste_sources(conn):
    sql = conn.execute("SELECT sql FROM sqlite_master WHERE name='stock_movement'").fetchone()[0]
    for code in codes(conn, "waste_type"):
        assert f"'{code}'" in sql


def test_add_saves_one_row_outbox_and_audit_then_syncs(conn):
    rid = service(conn).create({"kind": "stop_reason", "name": "Humidity"})
    assert codes(conn, "stop_reason")[-1] == "Humidity"
    assert conn.execute("SELECT count(*) FROM audit_log").fetchone()[0] == 1
    server = FakeServer()
    push(conn, server)
    row = service(conn).get(rid)
    assert (row["sync_state"], row["version"], row["code"]) == ("synced", 1, "Humidity")
    assert server.calls[0][0] == "sf_upsert_list_item"


def test_rename_keeps_the_meaning_of_saved_entries(conn):
    grade = item(conn, "grade", "B")
    service(conn).update(grade["id"], {"name": "Second", "sale_rate_pct": "80"})
    assert ("B", "Second") in list_options(conn, "grade")  # entries holding "B" now read "Second"
    assert item(conn, "grade", "B")["sale_rate_pct"] == Decimal(80)
    with pytest.raises(ValidationError):
        service(conn).update(grade["id"], {"code": "Second"})
    with pytest.raises(ValidationError):
        service(conn).update(grade["id"], {"kind": "job"})


@pytest.mark.parametrize("name", ["cotton", " PC ", "Poly"])
def test_a_name_or_old_code_is_never_used_twice(conn, name):
    service(conn).update(item(conn, "yarn_type", "Polyester")["id"], {"name": "Poly"})
    with pytest.raises(ValidationError):
        service(conn).create({"kind": "yarn_type", "name": name})
    with pytest.raises(ValidationError):  # the old code still means the renamed item
        service(conn).create({"kind": "yarn_type", "name": "Polyester"})
    service(conn).create({"kind": "job", "name": "Cotton"})  # another list


def test_a_used_item_is_deactivated_never_deleted(conn):
    rid = item(conn, "stop_reason", "Power cut")["id"]
    with pytest.raises(sqlite3.IntegrityError, match="never deleted"):
        conn.execute("DELETE FROM list_item WHERE id=?", (rid,))
    assert not hasattr(MasterService, "delete")
    service(conn).set_active(rid, False)
    assert "Power cut" not in codes(conn, "stop_reason")
    assert item(conn, "stop_reason", "Power cut")["name"] == "Power cut"


@pytest.mark.parametrize(
    "data",
    [
        {"kind": "shift", "name": "Evening"},
        {"kind": "shift", "name": "Evening", "hours": "0"},
        {"kind": "shift", "name": "Evening", "hours": "25"},
        {"kind": "job", "name": "Dyer", "hours": "8"},
        {"kind": "job", "name": "Dyer", "sale_rate_pct": "50"},
        {"kind": "job", "name": "Dyer", "disposal_action": "Sell"},
        {"kind": "waste_type", "name": "Ash", "disposal_action": "Burn"},
        {"kind": "colour", "name": "Red"},
    ],
)
def test_fields_belong_to_their_list(conn, data):
    with pytest.raises(ValidationError):
        service(conn).create(data)


@pytest.mark.parametrize("role", ["manager", "accountant", "viewer"])
def test_only_the_owner_changes_lists_but_every_role_can_choose(conn, role):
    with pytest.raises(PermissionDenied):
        service(conn, role).create({"kind": "job", "name": "Dyer"})
    with pytest.raises(PermissionDenied):
        service(conn, role).update(item(conn, "job", "Guard")["id"], {"name": "Watchman"})
    assert list_options(conn, "job")


def test_a_cancelled_new_item_frees_its_name(conn):
    service(conn).create({"kind": "job", "name": "Dyer"})
    conn.execute("UPDATE outbox SET status='rejected'")
    conflicts = ConflictService(conn, OWNER)
    conflicts.cancel(conflicts.list_open()[0].seq, "not wanted")
    assert "Dyer" not in codes(conn, "job")
    service(conn).create({"kind": "job", "name": "Dyer"})


def test_pull_writes_the_server_row_and_the_worker_downloads_it(conn):
    stream = masters.stream_of(masters.LIST_ITEM)
    assert stream.name in [s.name for s in worker.STREAMS]
    seed = item(conn, "grade", "B")
    row = {k: seed[k] for k in ("id", "kind", "code", "disposal_action", "sort_no")}
    row |= {"name": "Seconds", "hours": None, "sale_rate_pct": "75", "active": True, "version": 4, "change_id": 9}

    class Server:
        def pull(self, name, params):
            assert name == "sf_pull_list_items"
            return [row] if params["since"] < 9 else []

    pull_stream(conn, Server(), stream)
    assert item(conn, "grade", "B")["sale_rate_pct"] == 75
    assert ("B", "Seconds") in list_options(conn, "grade")
