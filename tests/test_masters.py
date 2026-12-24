"""P4-05 to P4-18: the other five masters, their derived values, permissions and sync."""

from datetime import date
from decimal import ROUND_HALF_UP, Decimal

import pytest
from masters_support import FakeServer, push

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.services import books, masters
from stockflow.services.masters import MasterService
from stockflow.services.settings_service import SettingsService
from stockflow.sync.pull import pull_stream

OWNER = Session.builtin("owner", "u1")
Q01 = {"tana_count": "30", "tana_yarn_type": "Cotton", "bana_count": "30", "bana_yarn_type": "Cotton", "epi": "76",
       "ppi": "68", "width_in": "63", "weave": "Plain"}  # fmt: skip
AKRAM = {"name": "Akram", "job": "Weaver", "pay_type": "Salary", "rate": "0.12"}
SAMPLES = {
    "quality": Q01,
    "loom": {"loom_no": "L-07", "loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140"},
    "employee": AKRAM,
    "expense_head": {"name": "Security", "cost_group": "Fixed", "include_in_cost": True},
    "account": {"name": "Meezan", "type": "Bank", "opening_balance": "550,000", "opening_date": date(2026, 12, 1)},
}


def service(conn, entity, role="owner"):
    return MasterService(conn, Session.builtin(role, "u1"), masters.MASTERS[entity])


def q(value, places="1.0000"):
    return value.quantize(Decimal(places), ROUND_HALF_UP)


@pytest.mark.parametrize("entity", list(SAMPLES))
def test_a_save_writes_row_outbox_and_audit_then_syncs(conn, entity):
    rid = service(conn, entity).create(SAMPLES[entity])
    assert service(conn, entity).get(rid)["sync_state"] == "pending"
    assert conn.execute("SELECT count(*) FROM audit_log").fetchone()[0] == 1
    server = FakeServer()
    push(conn, server)
    row = service(conn, entity).get(rid)
    assert (row["sync_state"], row["version"]) == ("synced", 1)
    assert server.calls[0][0] == f"sf_upsert_{entity}"


@pytest.mark.parametrize("entity", list(SAMPLES))
def test_a_failed_save_leaves_no_rows(conn, entity, monkeypatch):
    def boom(*a, **k):
        raise RuntimeError("power cut")

    monkeypatch.setattr(masters, "enqueue", boom)
    before = conn.execute(f"SELECT count(*) FROM {entity}").fetchone()[0]
    with pytest.raises(RuntimeError):
        service(conn, entity).create(SAMPLES[entity])
    for table, count in ((entity, before), ("employee_pay", 0), ("audit_log", 0)):
        assert conn.execute(f"SELECT count(*) FROM {table}").fetchone()[0] == count


@pytest.mark.parametrize("entity", list(SAMPLES))
def test_viewer_adds_nothing(conn, entity):
    with pytest.raises(PermissionDenied):
        service(conn, entity, "viewer").create(SAMPLES[entity])


def test_q01_derived_values_equal_the_oracle(conn):
    rid = service(conn, "quality").create(Q01)
    row = service(conn, "quality").get(rid)
    assert row["quality_name"] == '30×30 / 76×68 / 63"'
    assert (row["tana_crimp_pct"], row["bana_crimp_pct"], row["wastage_pct"]) == (8, 5, 3)
    assert row["total_ends"] == 4788 and row["reed_width"] == Decimal("66.15")
    assert (q(row["tana_lbs_m"]), q(row["bana_lbs_m"]), q(row["yarn_lbs_m"])) == (
        Decimal("0.2244"), Decimal("0.1952"), Decimal("0.4322"))  # fmt: skip
    assert q(row["gsm"], "1") == 119
    columns = {r[1] for r in conn.execute("PRAGMA table_info(quality)")}
    assert not columns & {"total_ends", "gsm", "tana_lbs_m"}  # calculated, never stored (BR-83)


def test_crimp_defaults_follow_settings_and_bad_recipes_are_refused(conn):
    SettingsService(conn, OWNER).set("tana_crimp_pct", "10")
    rid = service(conn, "quality").create(Q01)
    assert service(conn, "quality").get(rid)["tana_crimp_pct"] == 10
    for bad in ({"tana_count": "0"}, {"width_in": ""}, {"weave": "Knit"}, {"epi": "abc"}):
        with pytest.raises(ValidationError):
            service(conn, "quality").create(Q01 | bad)


def test_loom_speeds(conn):
    looms = service(conn, "loom")
    rid = looms.create({"loom_no": "L-07", "loom_type": "Normal Power Loom", "width_in": "72"})
    assert looms.get(rid)["rpm"] == 144  # by type (BR-84)
    looms.update(rid, {"rpm": "140"})
    qid = service(conn, "quality").create(Q01)
    speed = masters.loom_speed(conn, looms.get(rid) | {"efficiency_target": Decimal(80)}, qid)
    assert q(speed["max_m_hour"], "0.01") == Decimal("3.14")
    assert q(speed["expected_m_day"], "0.1") == Decimal("60.2")  # 3.138 x 24 h x 80 %, unrounded (EQ-01)
    SettingsService(conn, OWNER).set("efficiency_targets", {"Air Jet": "85"})
    jet = looms.create({"loom_no": "A-1", "loom_type": "Air Jet", "width_in": "90", "rpm": "900"})
    assert looms.get(jet)["efficiency_target"] == 85
    with pytest.raises(ValidationError, match="loom_no"):
        looms.create({"loom_no": "l-07", "loom_type": "Air Jet", "width_in": "90", "rpm": "900"})


def test_a_new_weaver_is_uploaded_before_the_loom_that_names_him_or_her(conn):
    weaver = service(conn, "employee").create(AKRAM)
    service(conn, "loom").create(SAMPLES["loom"] | {"weavers": {"Morning": [weaver]}})
    first, second = conn.execute("SELECT client_doc_id, depends_on FROM outbox ORDER BY seq").fetchall()
    assert first["client_doc_id"] in second["depends_on"]


def test_managers_see_employees_without_pay(conn):
    rid = service(conn, "employee", "accountant").create(AKRAM)
    assert service(conn, "employee", "owner").get(rid)["rate"] == Decimal("0.12")
    manager = service(conn, "employee", "manager")
    assert "rate" not in manager.get(rid) and "rate" not in manager.list_page()[0]
    assert "rate" not in {r[1] for r in conn.execute("PRAGMA table_info(employee)")}
    with pytest.raises(PermissionDenied):
        manager.create(AKRAM)
    service(conn, "employee", "accountant").update(rid, {"rate": "0.15"})
    assert service(conn, "employee").get(rid)["rate"] == Decimal("0.15")


def test_pay_rows_are_downloaded(conn):
    class Pull:
        def pull(self, rpc, params):
            return [{"id": "e1", "rate": "25000", "change_id": 5}] if params["since"] < 5 else []

    assert pull_stream(conn, Pull(), masters.PAY_STREAM) == 1
    assert conn.execute("SELECT rate FROM employee_pay WHERE id='e1'").fetchone()[0] == 25000


def test_expense_heads_start_with_the_prd_list(conn):
    heads = service(conn, "expense_head")
    names = {h["name"] for h in heads.list_page(limit=50)}
    assert len(names) == 18 and {"Electricity", "Rent", "Tea and mess", "Weaver wages", "Other"} <= names
    rid = heads.create(SAMPLES["expense_head"])
    row = heads.get(rid)
    assert (row["cost_group"], row["include_in_cost"]) == ("Fixed", 1)
    with pytest.raises(ValidationError, match="name"):
        heads.create(SAMPLES["expense_head"] | {"name": "rent"})


def test_account_balance_is_calculated(conn):
    rid = service(conn, "account").create(SAMPLES["account"])
    for n, (money_in, money_out) in enumerate([("100000", "0"), ("0", "300000")]):
        conn.execute(
            "INSERT INTO cash_line (id, entry_date, account_id, money_in, money_out, source_type, source_id, "
            "source_no, created_at) VALUES (?,'2026-12-02',?,?,?,'payment','s','n','t')",
            (f"c{n}", rid, money_in, money_out),
        )
    assert service(conn, "account").list_page()[0]["current_balance"] == 350000
    assert books.account_balance(conn, rid) == 350000


def test_a_cancelled_new_record_stays_inactive(conn):
    from stockflow.services.conflict_service import ConflictService

    rid = service(conn, "account").create(SAMPLES["account"])
    conn.execute("UPDATE outbox SET status='rejected'")
    item = ConflictService(conn, OWNER).list_open()[0]
    ConflictService(conn, OWNER).cancel(item.seq, "not wanted")
    row = service(conn, "account").get(rid)
    assert (row["active"], row["sync_state"]) == (0, "rejected")
