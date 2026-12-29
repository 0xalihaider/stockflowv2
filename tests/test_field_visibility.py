"""Field Visibility data (PF-04; PRD Part 4 §4.2, Part 14 §10.3, CC-68): registry, rules, read API, sync."""

import json
import re
from pathlib import Path

import pytest
from test_convergence import sync

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.fields import FIELDS, State
from stockflow.domain.permissions import FLAGS, Permissions
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import migrate
from stockflow.services import masters
from stockflow.services.conflict_service import ConflictService
from stockflow.services.field_service import FieldService, effective, states
from stockflow.services.party_service import PARTY
from stockflow.ui.pages import stock_page
from stockflow.ui.pages.operations import SPECS

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

OWNER = Session.builtin("owner", "u1")
MANAGER = Session.builtin("manager", "u2")
MANAGER2 = Session.builtin("manager", "u9")
MIGRATIONS = Path(__file__).parents[1] / "supabase/migrations"
SEED = re.compile(r"insert into public\.field_def \(key, required, has_default, flag, system\) values\s+(.*?);\n", re.S)
ROW = re.compile(r"\('([\w.]+)', (true|false), (true|false), (null|'\w+'), (true|false)\)")


FLAGGED = re.compile(r"update public\.field_def set flag = '(\w+)' where key in \(([^)]*)\);")


def count(conn, table):
    return conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0]


# -- registry ----------------------------------------------------------------
def test_every_field_of_every_built_screen_is_registered():
    wanted = set()
    for screen, spec in SPECS.items():
        names = [f.name for f in spec.fields] + [c.name for c in spec.columns] + [k for k, _ in spec.summary]
        wanted |= {f"{screen}.{n}" for n in names}
    for master in [*masters.MASTERS.values(), PARTY]:
        wanted |= {f"{master.entity}.{f.name}" for f in master.fields}
    views = [v for v in vars(stock_page).values() if isinstance(v, stock_page.View)]
    for view in views:
        for column in view.columns:
            if len(column) > 2 and column[2] == "cost":
                assert any(k.endswith(f".{column[0]}") for k in FIELDS), column[0]
    assert wanted - set(FIELDS) == set()


def test_reveals_name_real_fields_and_never_take_away_an_input_that_has_no_default():
    for field in FIELDS.values():
        for target in field.reveals:
            assert target in FIELDS, f"{field.key} -> {target}"
            assert not FIELDS[target].system
            assert not FIELDS[target].required or FIELDS[target].default, f"{field.key} -> {target}"


def test_server_field_list_is_the_same_as_the_app_registry():
    seeded = {}
    for path in sorted(MIGRATIONS.glob("*.sql")):
        for block in SEED.findall(path.read_text(encoding="utf-8")):
            for key, required, default, flag, system in ROW.findall(block):
                flag = "" if flag == "null" else flag.strip("'")
                seeded[key] = (required == "true", default == "true", flag, system == "true")
        for flag, keys in FLAGGED.findall(path.read_text(encoding="utf-8")):  # a later migration re-flags
            for key in re.findall(r"'([\w.]+)'", keys):
                seeded[key] = (*seeded[key][:2], flag, seeded[key][3])
        sql = path.read_text(encoding="utf-8")
        changed = (
            r"update public\.field_def set ((?:(?:required|has_default|system) = \w+(?:, )?)+) "
            r"where key = '([\w.]+)'"
        )
        for values, key in re.findall(changed, sql):
            row = list(seeded[key])
            for name, value in re.findall(r"(\w+) = (\w+)", values):
                row[("required", "has_default", "flag", "system").index(name)] = value == "true"
            seeded[key] = tuple(row)
    assert seeded == {k: (f.required, bool(f.default), f.flag, f.system) for k, f in FIELDS.items()}
    assert {f.flag for f in FIELDS.values() if f.flag} <= set(FLAGS)


# -- read API ----------------------------------------------------------------
def test_without_rules_cost_and_pay_fields_follow_the_permission_flags(conn):
    for key in ("bora_entry.rate_per_10", "bora_entry.amount", "waste_sale.rate", "yarn_stock.value", "employee.rate"):
        assert not effective(conn, MANAGER, key).visible, key
        assert effective(conn, OWNER, key).editable, key
    assert effective(conn, MANAGER, "bora_entry.vehicle_no") == State("editable", "default")
    assert effective(conn, MANAGER, "bora_entry.date").editable
    with pytest.raises(ValueError):
        effective(conn, MANAGER, "bora_entry.nothing")


def test_states_gives_every_field_of_a_screen(conn):
    found = states(conn, MANAGER, "bora_entry")
    assert not found["rate_per_10"].visible and found["vehicle_no"].editable and "doc_no" in found
    with pytest.raises(ValueError):
        states(conn, MANAGER, "nothing")


def test_cc68_a_users_exception_beats_the_role_rule(conn):
    service = FieldService(conn, OWNER)
    service.set("bora_entry.vehicle_no", "hidden", role="manager")
    service.set("bora_entry.vehicle_no", "view", user_id="u9")
    assert effective(conn, MANAGER, "bora_entry.vehicle_no") == State("hidden", "role")
    assert effective(conn, MANAGER2, "bora_entry.vehicle_no") == State("view", "user")
    assert effective(conn, MANAGER2, "bora_entry.vehicle_no").visible
    assert not effective(conn, MANAGER2, "bora_entry.vehicle_no").editable
    assert effective(conn, OWNER, "bora_entry.vehicle_no").editable
    service.set("bora_entry.vehicle_no", None, user_id="u9")  # removed: back to the role, the row is kept
    assert effective(conn, MANAGER2, "bora_entry.vehicle_no") == State("hidden", "role")
    assert count(conn, "field_rule") == 2


def test_cc68_totals_that_reveal_a_hidden_value_are_hidden_unless_allowed(conn):
    accountant = Session.builtin("accountant", "u3")
    service = FieldService(conn, OWNER)
    assert effective(conn, accountant, "sizing_output.bill").visible
    service.set("sizing_input.rate", "hidden", role="accountant")
    for key in ("sizing_input.expected_bill", "sizing_output.expected_bill", "sizing_output.bill"):
        assert effective(conn, accountant, key) == State("hidden", "reveal"), key
    service.set("sizing_output.bill", "view", role="accountant")  # the Owner allows it
    assert effective(conn, accountant, "sizing_output.bill") == State("view", "role")


def test_a_rule_may_widen_what_the_flag_hides(conn):  # PD-53
    FieldService(conn, OWNER).set("bora_entry.amount", "view", user_id="u9")
    assert effective(conn, MANAGER2, "bora_entry.amount") == State("view", "user")
    assert not effective(conn, MANAGER, "bora_entry.amount").visible


def test_the_owners_cost_field_list_is_the_shipped_default(conn):  # PD-39
    from stockflow.services.settings_service import SettingsService

    assert not effective(conn, MANAGER, "waste_sale.amount").visible
    SettingsService(conn, OWNER).set("cost_fields", [])
    assert effective(conn, MANAGER, "waste_sale.amount").visible
    assert not effective(conn, MANAGER, "employee.rate").visible  # salary fields follow view_salaries


def test_cc68_a_required_field_with_no_safe_default_cannot_be_hidden(conn):
    service = FieldService(conn, OWNER)
    with pytest.raises(ValidationError, match="no safe default"):
        service.set("bora_entry.party_id", "hidden", role="manager")
    assert count(conn, "field_rule") == 0 and count(conn, "outbox") == 0 and count(conn, "audit_log") == 0
    service.set("bora_entry.party_id", "view", role="manager")  # seen but locked is not hiding
    service.set("bora_entry.credit_days", "hidden", role="manager")  # takes the supplier's credit days
    assert FIELDS["bora_entry.credit_days"].default == "party_credit_days"


@pytest.mark.parametrize(
    ("key", "target"),
    [
        ("bora_entry.date", {"role": "manager"}),
        ("bora_entry.doc_no", {"user_id": "u2"}),
        ("bora_entry.credit_days", {"role": "owner"}),
        ("bora_entry.amount", {"role": "owner"}),
        ("employee.rate", {"role": "owner"}),
    ],
)
def test_system_fields_and_the_owners_protected_fields_cannot_be_hidden(conn, key, target):
    with pytest.raises(ValidationError):
        FieldService(conn, OWNER).set(key, "hidden", **target)
    assert count(conn, "field_rule") == 0


def test_an_optional_field_can_be_hidden_from_everyone(conn):
    FieldService(conn, OWNER).set("doffing.fault_notes", "hidden", role="owner")
    assert not effective(conn, OWNER, "doffing.fault_notes").visible


# -- saving ------------------------------------------------------------------
def test_a_change_is_one_transaction_with_old_and_new_audited(conn):
    service = FieldService(conn, OWNER)
    service.set("bora_entry.notes", "hidden", role="manager")
    [entry] = conn.execute("SELECT * FROM outbox").fetchall()
    assert (entry["rpc"], entry["entity"], entry["entity_id"]) == (
        "sf_set_field_rule", "field_rule", "bora_entry.notes|role:manager",
    )  # fmt: skip
    assert json.loads(entry["payload"])["base_version"] == 0
    [log] = conn.execute("SELECT * FROM audit_log").fetchall()
    assert log["action"] == "Field visibility change"
    assert json.loads(log["detail"]) == {"old": None, "new": "hidden"}
    service.set("bora_entry.notes", "hidden", role="manager")  # same value: nothing saved
    assert count(conn, "outbox") == 1 and count(conn, "audit_log") == 1


@pytest.mark.parametrize(
    "session",
    [
        MANAGER,
        Session.builtin("accountant", "u3"),
        Session("u5", "Custom", "clerk", Permissions.of([], ["manage_fields"])),
        Session("u1", "Owner without the flag", "owner", Permissions.of([])),
    ],
    ids=["manager", "accountant", "custom-with-flag", "owner-without-flag"],
)
def test_only_the_owner_with_manage_fields_changes_rules(conn, session):
    with pytest.raises(PermissionDenied):
        FieldService(conn, session).set("bora_entry.notes", "hidden", role="manager")
    assert count(conn, "field_rule") == 0 and count(conn, "outbox") == 0


@pytest.mark.parametrize(
    ("key", "level", "target"),
    [
        ("nothing.x", "hidden", {"role": "manager"}),
        ("bora_entry.notes", "gone", {"role": "manager"}),
        ("bora_entry.notes", "view", {}),
        ("bora_entry.notes", "view", {"role": "manager", "user_id": "u2"}),
    ],
)
def test_a_bad_request_is_refused_and_nothing_is_saved(conn, key, level, target):
    with pytest.raises(ValidationError):
        FieldService(conn, OWNER).set(key, level, **target)
    assert count(conn, "outbox") == 0 and count(conn, "audit_log") == 0


# -- sync --------------------------------------------------------------------
class Server:
    """Mirrors sf_set_field_rule and sf_pull_field_rules."""

    def __init__(self):
        self.change_id, self.rows = 0, {}

    def call_rpc(self, rpc, params, *, as_user=None):
        assert rpc == "sf_set_field_rule"
        p = params["payload"]
        old = self.rows.get(p["id"], {"version": 0})
        if old["version"] != p["base_version"]:
            return {"status": "conflict", "reason": "changed on another computer", "version": old["version"]}
        self.change_id += 1
        row = {k: p[k] for k in ("id", "field_key", "role", "user_id", "level")}
        self.rows[p["id"]] = row | {"version": old["version"] + 1, "change_id": self.change_id}
        return {"status": "applied", "version": old["version"] + 1}

    def pull(self, rpc, params):
        if rpc != "sf_pull_field_rules":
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


def test_a_rule_reaches_the_other_pc(qtbot, conn, db_path, other):
    server = Server()
    other_conn, other_path = other
    FieldService(conn, OWNER).set("bora_entry.notes", "hidden", role="manager")
    FieldService(conn, OWNER).set("bora_entry.notes", "view", role="manager")  # second change before upload
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    assert effective(other_conn, MANAGER, "bora_entry.notes") == State("view", "role")
    assert conn.execute("SELECT version, sync_state FROM field_rule").fetchone()[:] == (2, "synced")


def test_a_clash_goes_to_sync_conflicts_and_cancel_takes_the_server_rule(qtbot, conn, db_path, other):
    server = Server()
    other_conn, other_path = other
    FieldService(conn, OWNER).set("bora_entry.notes", "hidden", role="manager")
    FieldService(other_conn, OWNER).set("bora_entry.notes", "view", role="manager")
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    conflicts = ConflictService(other_conn, OWNER)
    [item] = conflicts.list_open()
    assert item.status == "conflict"
    conflicts.cancel(item.seq, "keep the server's rule")
    sync(qtbot, other_path, server)
    assert effective(other_conn, MANAGER, "bora_entry.notes") == State("hidden", "role")
