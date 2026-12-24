"""Settings (PRD Part 12 §9.4, BR-14): defaults, Owner-only changes, sync."""

import json
import re
from decimal import Decimal
from pathlib import Path

import pytest
from test_convergence import sync

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.domain.settings import DEFAULTS, PREFIXES
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services.conflict_service import ConflictService
from stockflow.services.settings_service import SettingsService, read
from stockflow.ui.pages.conflicts import record_label

OWNER = Session.builtin("owner", "u1")
MIGRATIONS = Path(__file__).parents[1] / "supabase/migrations"
SEED_BLOCK = re.compile(r"insert into public\.app_setting \(key, value\) values\s+(.*?);\n", re.DOTALL)
ADDED_PREFIXES = re.compile(
    r"set value = (?:value \|\| )?'(\{[^']*\})'(?:::jsonb)?(?: \|\| value)?\s+where key = 'number_prefixes'"
)
ADDED_COST_FIELDS = re.compile(r"set value = value \|\| '(\[.*?\])'::jsonb\s+where key = 'cost_fields'", re.DOTALL)


class Server:
    """Mirrors sf_upsert_setting and sf_pull_settings."""

    def __init__(self):
        self.change_id = 0
        self.settings = {}
        for key, value in DEFAULTS.items():
            self._put(key, value, 1)

    def _put(self, key, value, version):
        self.change_id += 1
        self.settings[key] = {"id": key, "key": key, "value": value, "version": version, "change_id": self.change_id}

    def call_rpc(self, rpc, params, *, as_user=None):
        assert rpc == "sf_upsert_setting"
        p = params["payload"]
        old = self.settings[p["key"]]
        if old["version"] != p["base_version"]:
            return {"status": "conflict", "reason": "changed on another computer", "version": old["version"]}
        self._put(p["key"], p["value"], old["version"] + 1)
        return {"status": "applied", "version": old["version"] + 1}

    def pull(self, rpc, params):
        if rpc != "sf_pull_settings":
            return []
        newer = sorted(
            (r for r in self.settings.values() if r["change_id"] > params["since"]), key=lambda r: r["change_id"]
        )
        return newer[: params["max_rows"]]


@pytest.fixture
def other(tmp_path):
    path = tmp_path / "other.sqlite3"
    c = connect(path)
    migrate(c)
    yield c, path
    c.close()


def test_server_seed_is_the_same_as_the_app_defaults():
    texts = [path.read_text() for path in sorted(MIGRATIONS.glob("*.sql"))]
    blocks = [b for text in texts for b in SEED_BLOCK.findall(text)]
    rows = re.findall(r"\('([a-z_]+)', '(.*?)'\)", "\n".join(blocks))
    assert len(rows) == len(DEFAULTS)
    seeded = {key: json.loads(text) for key, text in rows}
    for added in (a for text in texts for a in ADDED_PREFIXES.findall(text)):
        seeded["number_prefixes"] = json.loads(added) | seeded["number_prefixes"]
    for added in (a for text in texts for a in ADDED_COST_FIELDS.findall(text)):
        seeded["cost_fields"] += json.loads(added)
    assert set(seeded.pop("cost_fields")) == set(DEFAULTS["cost_fields"])
    assert seeded == {key: value for key, value in DEFAULTS.items() if key != "cost_fields"}


def test_a_new_pc_reads_the_prd_defaults_with_exact_types(conn):
    assert read(conn, "weight_per_bag_lbs") == Decimal("100")
    assert read(conn, "tana_crimp_pct") == Decimal("8")
    assert read(conn, "bana_crimp_pct") == Decimal("5")
    assert read(conn, "wastage_pct") == Decimal("3")
    assert read(conn, "sizing_wastage_alert_pct") == Decimal("3")
    assert read(conn, "bana_wastage_alert_pct") == Decimal("5")
    assert read(conn, "working_days_per_month") == 30
    assert read(conn, "overdue_block_days") == 60
    assert read(conn, "large_expense_approval_above") == Decimal("50000")
    assert read(conn, "manager_edit_own_same_day") is False
    assert read(conn, "overhead_sharing") == "meters"
    assert read(conn, "pick_rate_unit") == "meter"
    assert read(conn, "offline_login_days") == 3
    assert [s["name"] for s in read(conn, "shifts")] == ["Morning", "Night"]
    assert read(conn, "number_prefixes")["bora_entry"] == "BE-"


def test_the_owner_changes_a_value_in_one_transaction_and_code_reads_it(conn):
    SettingsService(conn, OWNER).set("wastage_pct", "3.5")
    assert read(conn, "wastage_pct") == Decimal("3.5")
    queued = conn.execute("SELECT rpc, payload, author_id FROM outbox").fetchone()
    body = json.loads(queued["payload"])
    assert (queued["rpc"], body["value"], body["base_version"], queued["author_id"]) == (
        "sf_upsert_setting",
        "3.5",
        1,
        "u1",
    )
    detail = json.loads(conn.execute("SELECT detail FROM audit_log").fetchone()[0])
    assert detail == {"old": "3", "new": "3.5"}


@pytest.mark.parametrize("role", ["manager", "accountant", "viewer"])
def test_only_the_owner_changes_settings(conn, role):
    with pytest.raises(PermissionDenied):
        SettingsService(conn, Session.builtin(role, "u2")).set("wastage_pct", "4")
    assert read(conn, "wastage_pct") == Decimal("3")
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("wastage_pct", "-1"),
        ("wastage_pct", "101"),
        ("wastage_pct", 3.5),  # float
        ("wastage_pct", "1,000"),
        ("working_days_per_month", 0),
        ("working_days_per_month", "30"),
        ("manager_edit_own_same_day", "yes"),
        ("pick_rate_unit", "inch"),
        ("shifts", []),
        ("shifts", [{"name": "Day", "hours": "25"}]),
        ("number_prefixes", {"bora_entry": "BE-"}),
        ("efficiency_targets", {"Air Jet": "120"}),
        ("no_such_setting", "1"),
    ],
)
def test_a_bad_value_is_refused_and_nothing_is_saved(conn, key, value):
    with pytest.raises(ValidationError):
        SettingsService(conn, OWNER).set(key, value)
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0
    assert conn.execute("SELECT count(*) FROM audit_log").fetchone()[0] == 0


def test_a_change_reaches_the_other_pc(qtbot, conn, db_path, other):
    other_conn, other_path = other
    server = Server()
    SettingsService(conn, OWNER).set("overdue_block_days", 45)
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    assert read(other_conn, "overdue_block_days") == 45
    assert conn.execute("SELECT sync_state, version FROM setting WHERE key='overdue_block_days'").fetchone()[:] == (
        "synced",
        2,
    )


def test_a_stale_change_clashes_and_cancel_takes_the_servers_value(qtbot, conn, db_path, other):
    other_conn, other_path = other
    server = Server()
    SettingsService(conn, OWNER).set("wastage_pct", "4")
    SettingsService(other_conn, OWNER).set("wastage_pct", "5")
    sync(qtbot, db_path, server)
    assert sync(qtbot, other_path, server)["conflict"] == 1  # no last-write-wins (SYNC-10)
    service = ConflictService(other_conn, OWNER)
    [item] = service.list_open()
    assert record_label(item) == "Setting: wastage_pct"
    service.cancel(item.seq, "keep the first one")
    sync(qtbot, other_path, server)
    assert read(other_conn, "wastage_pct") == Decimal("4")


def test_send_again_after_a_clash_uses_the_servers_version(qtbot, conn, db_path, other):
    other_conn, other_path = other
    server = Server()
    SettingsService(conn, OWNER).set("wastage_pct", "4")
    SettingsService(other_conn, OWNER).set("wastage_pct", "5")
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    service = ConflictService(other_conn, OWNER)
    service.resend(service.list_open()[0].seq, "mine is right")
    sync(qtbot, other_path, server)
    assert server.settings["wastage_pct"]["value"] == "5"


def test_a_new_pc_reads_the_v3_defaults_without_a_row_per_setting(conn):
    """PRD Part 14 §10.8."""
    expected = {
        "weight_tolerance_pct": Decimal("1"),
        "sizing_open_alert_days": 15,
        "earning_split_method": "shift_meters",
        "earning_event": "doffing",
        "minimum_wage_monthly": Decimal("40000"),
        "advance_approval_above": Decimal("20000"),
        "advance_limit_per_worker": Decimal("50000"),
        "overtime_rate_factor": Decimal("1.0"),
        "processing_alert_days": 15,
        "over_receipt_allowance_pct": Decimal("3"),
        "processing_bill_per": "issue",
        "awaiting_dispatch_alert_days": 3,
        "rounding": {"money": 2, "lbs": 2, "meters": 1, "pieces": 0},
        "label_language": "en",
        "help_order": "en_first",
    }
    assert {key: read(conn, key) for key in expected} == expected
    assert conn.execute("SELECT count(*) FROM setting").fetchone()[0] == 0


@pytest.mark.parametrize(
    ("key", "value"),
    [
        ("weight_tolerance_pct", "101"),
        ("sizing_open_alert_days", "15"),
        ("earning_split_method", "picks"),
        ("earning_event", "payroll"),
        ("overtime_rate_factor", "0"),
        ("over_receipt_allowance_pct", 3.5),  # float
        ("processing_bill_per", "month"),
        ("rounding", {"money": 2}),
        ("rounding", {"money": 2, "lbs": 2, "meters": 1, "pieces": -1}),
        ("label_language", "fr"),
        ("help_order", "urdu"),
    ],
)
def test_a_bad_v3_value_is_refused(conn, key, value):
    with pytest.raises(ValidationError):
        SettingsService(conn, OWNER).set(key, value)
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


@pytest.mark.parametrize("role", ["manager", "accountant", "viewer"])
def test_only_the_owner_changes_prefixes(conn, role):
    with pytest.raises(PermissionDenied):
        SettingsService(conn, Session.builtin(role, "u2")).set("number_prefixes", PREFIXES)
