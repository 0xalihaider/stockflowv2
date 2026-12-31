"""Feature Control data (PF-01; PRD Part 4 §4.3, Part 14 §10.4, ADR-0004 §1 and §3): switches, Owner only, sync."""

import json
import re
from pathlib import Path

import pytest
from test_convergence import sync

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.features import SWITCHES
from stockflow.domain.permissions import Permissions
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services.conflict_service import ConflictService
from stockflow.services.feature_service import FeatureService, is_on
from stockflow.ui.pages.conflicts import record_label

OWNER = Session.builtin("owner", "u1")
MIGRATIONS = Path(__file__).parents[1] / "supabase/migrations"
SEED = re.compile(r"insert into public\.feature_switch \(key, parent, legacy, enabled\) values\s+(.*?);\n", re.DOTALL)
ROW = re.compile(r"\('(\w+)', (null|'\w+'), (true|false), (true|false)\)")

PRD_SWITCHES = {
    "waste_tracking",
    "dispatch_gatepass",
    "processing",
    "in_house_packing",
    "job_work",
    "direct_beam_receipt",
    "contract_pay",
    "attendance_register",
    "daily_production",
    "pick_counter",
    "than_weight_check",
    "cheques",
    "credit_limits",
    "month_lock",
    "minimum_wage_check",
    "multi_unit_packed",
}
# beyond the PRD: asks before saving when weaving entries disagree
ADDED = {"weaving_checks", "payment_authorization", "whatsapp_share", "min_bag_alerts"}  # asked for after PRD v3
LEGACY = {
    "legacy_gatepasses",
    "legacy_waste_sale",
    "legacy_production_pay",
    "legacy_b_grade",
    "legacy_bana_posting",
    "legacy_client_beams",
}


class Server:
    """Mirrors sf_set_feature_switch and sf_pull_feature_switches."""

    def __init__(self):
        self.change_id = 0
        self.rows = {}
        for key, switch in SWITCHES.items():
            self._put(key, switch.default, 1)

    def _put(self, key, enabled, version):
        self.change_id += 1
        self.rows[key] = {"id": key, "key": key, "enabled": enabled, "version": version, "change_id": self.change_id}

    def call_rpc(self, rpc, params, *, as_user=None):
        assert rpc == "sf_set_feature_switch"
        p = params["payload"]
        key, on = p["key"], p["enabled"]
        old = self.rows[key]
        if old["version"] != p["base_version"]:
            return {"status": "conflict", "reason": "changed on another computer", "version": old["version"]}
        changes = {key: on}
        parent = SWITCHES[key].parent
        if on and parent and not self.rows[parent]["enabled"]:
            if not p["with_parent"]:
                return {"status": "rejected", "reason": "switch the parent on first"}
            changes[parent] = True
        if not on:
            changes |= {k: False for k, s in SWITCHES.items() if s.parent == key and self.rows[k]["enabled"]}
        for k, value in changes.items():
            self._put(k, value, self.rows[k]["version"] + 1)
        versions = {k: self.rows[k]["version"] for k in changes}
        return {"status": "applied", "version": versions[key], "versions": versions}

    def pull(self, rpc, params):
        if rpc != "sf_pull_feature_switches":
            return []
        newer = sorted(
            (r for r in self.rows.values() if r["change_id"] > params["since"]), key=lambda r: r["change_id"]
        )
        return newer[: params["max_rows"]]


@pytest.fixture
def other(tmp_path):
    path = tmp_path / "other.sqlite3"
    c = connect(path)
    migrate(c)
    yield c, path
    c.close()


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


def test_the_registry_has_the_16_prd_switches_and_the_legacy_ones():
    assert {k for k, s in SWITCHES.items() if not s.legacy} == PRD_SWITCHES | ADDED
    assert {k for k, s in SWITCHES.items() if s.legacy} == LEGACY
    assert {k for k, s in SWITCHES.items() if s.starts_off} == {"payment_authorization"}  # PD-100
    assert all(s.default is not (s.legacy or s.starts_off) for s in SWITCHES.values())  # PRD on, legacy off
    assert {k: s.parent for k, s in SWITCHES.items() if s.parent} == {"in_house_packing": "processing"}


def test_server_seed_is_the_same_as_the_app_registry():
    seeded = {}
    for path in sorted(MIGRATIONS.glob("*.sql")):
        for block in SEED.findall(path.read_text(encoding="utf-8")):
            for key, parent, legacy, enabled in ROW.findall(block):
                seeded[key] = (None if parent == "null" else parent.strip("'"), legacy == "true", enabled == "true")
    assert seeded == {k: (s.parent, s.legacy, s.default) for k, s in SWITCHES.items()}


def test_a_new_pc_reads_the_defaults(conn):
    assert all(is_on(conn, k) is s.default for k, s in SWITCHES.items())
    assert count(conn, "feature_switch") == 0
    with pytest.raises(ValueError):
        is_on(conn, "no_such_switch")


def test_the_owner_switches_off_in_one_transaction_with_old_and_new_audited(conn):
    FeatureService(conn, OWNER).set("cheques", False)
    assert not is_on(conn, "cheques")
    [entry] = conn.execute("SELECT * FROM outbox").fetchall()
    assert (entry["rpc"], entry["entity"], entry["entity_id"]) == (
        "sf_set_feature_switch",
        "feature_switch",
        "cheques",
    )
    assert json.loads(entry["payload"])["base_version"] == 1
    [log] = conn.execute("SELECT * FROM audit_log").fetchall()
    assert (log["action"], log["entity_id"]) == ("Feature switch", "cheques")
    assert json.loads(log["detail"]) == {"old": True, "new": False}


def test_setting_the_same_value_saves_nothing(conn):
    FeatureService(conn, OWNER).set("cheques", True)
    assert count(conn, "outbox") == 0 and count(conn, "audit_log") == 0


@pytest.mark.parametrize(
    "session",
    [
        Session.builtin("manager", "u2"),
        Session.builtin("accountant", "u3"),
        Session.builtin("viewer", "u4"),
        Session("u5", "Custom", "clerk", Permissions.of([], ["manage_features"])),
        Session("u1", "Owner without the flag", "owner", Permissions.of([])),
    ],
    ids=["manager", "accountant", "viewer", "custom-with-flag", "owner-without-flag"],
)
def test_only_the_owner_with_manage_features_switches(conn, session):
    with pytest.raises(PermissionDenied):
        FeatureService(conn, session).set("cheques", False)
    assert is_on(conn, "cheques")
    assert count(conn, "outbox") == 0 and count(conn, "audit_log") == 0


@pytest.mark.parametrize(("key", "on"), [("nothing", False), ("cheques", "off"), ("cheques", 0)])
def test_a_bad_request_is_refused_and_nothing_is_saved(conn, key, on):
    with pytest.raises(ValidationError):
        FeatureService(conn, OWNER).set(key, on)
    assert count(conn, "outbox") == 0 and count(conn, "audit_log") == 0


def test_cc67_parent_off_switches_the_child_off(conn):
    FeatureService(conn, OWNER).set("processing", False)
    assert not is_on(conn, "processing") and not is_on(conn, "in_house_packing")
    assert conn.execute("SELECT enabled FROM feature_switch WHERE key='in_house_packing'").fetchone()[0] == 0
    assert count(conn, "outbox") == 1  # one Save, one RPC
    logged = {r["entity_id"] for r in conn.execute("SELECT * FROM audit_log")}
    assert logged == {"processing", "in_house_packing"}


def test_cc67_a_child_needs_its_parent_on(conn):
    service = FeatureService(conn, OWNER)
    service.set("processing", False)
    with pytest.raises(ValidationError):
        service.set("in_house_packing", True)
    assert not is_on(conn, "in_house_packing") and count(conn, "outbox") == 1
    service.set("in_house_packing", True, with_parent=True)
    assert is_on(conn, "processing") and is_on(conn, "in_house_packing")


def test_cc67_switching_the_parent_on_leaves_the_child_off(conn):
    service = FeatureService(conn, OWNER)
    service.set("processing", False)
    service.set("processing", True)
    assert is_on(conn, "processing") and not is_on(conn, "in_house_packing")


def test_cc67_a_child_reads_off_when_its_parent_is_off(conn):
    conn.execute(
        "INSERT INTO feature_switch (key, enabled, version, sync_state, updated_at) "
        "VALUES ('processing', 0, 2, 'synced', '')"
    )
    assert not is_on(conn, "in_house_packing")


def test_two_pcs_converge(qtbot, conn, db_path, other):
    other_conn, other_path = other
    server = Server()
    service = FeatureService(conn, OWNER)
    service.set("processing", False)
    service.set("in_house_packing", True, with_parent=True)  # queued behind the first
    service.set("processing", False)
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    for c in (conn, other_conn):
        assert not is_on(c, "processing") and not is_on(c, "in_house_packing")
        rows = c.execute(
            "SELECT key, enabled, version, sync_state FROM feature_switch "
            "WHERE key IN ('processing', 'in_house_packing') ORDER BY key"
        ).fetchall()
        assert [tuple(r) for r in rows] == [
            ("in_house_packing", 0, 4, "synced"),
            ("processing", 0, 4, "synced"),
        ]


def test_a_stale_change_clashes_and_cancel_takes_the_servers_value(qtbot, conn, db_path, other):
    other_conn, other_path = other
    server = Server()
    FeatureService(conn, OWNER).set("cheques", False)
    FeatureService(other_conn, OWNER).set("cheques", False)
    sync(qtbot, db_path, server)
    assert sync(qtbot, other_path, server)["conflict"] == 1  # no last-write-wins (SYNC-10)
    conflicts = ConflictService(other_conn, OWNER)
    [item] = [i for i in conflicts.list_open() if i.status == "conflict"]
    assert record_label(item) == "Feature Switch: cheques"
    conflicts.cancel(item.seq, "keep the first one")
    sync(qtbot, other_path, server)
    assert is_on(conn, "cheques") is is_on(other_conn, "cheques") is server.rows["cheques"]["enabled"]


def test_cancelling_a_clashed_parent_off_brings_the_child_back(qtbot, conn, db_path, other):
    other_conn, other_path = other
    server = Server()
    FeatureService(conn, OWNER).set("processing", False)
    FeatureService(conn, OWNER).set("processing", True)
    FeatureService(other_conn, OWNER).set("processing", False)
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    conflicts = ConflictService(other_conn, OWNER)
    conflicts.cancel(conflicts.list_open()[0].seq, "keep the server's")
    sync(qtbot, other_path, server)
    assert is_on(other_conn, "processing") and not is_on(other_conn, "in_house_packing")
