"""PF-17 Integrity Check engine (PRD Part 14 §10.7, Part 18; BR-93, INV-R1, INV-R9, INV-R13, FIN-E4, SYNC-32)."""

import json
from contextlib import suppress
from dataclasses import replace
from datetime import date
from decimal import Decimal

import pytest
from books_support import insert
from ops_support import OWNER, World
from test_reconciliation import movement

from stockflow.app import check_books
from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.fields import FIELDS
from stockflow.domain.permissions import Permissions
from stockflow.domain.session import Session
from stockflow.services import reconciliation
from stockflow.services.field_service import FieldService
from stockflow.services.reconciliation import CHECKS, Record, run_checks

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

ACCOUNTANT = Session.builtin("accountant", "u2")


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    world.production()
    world.save("doffing", {"date": date(2026, 12, 11), "loom_id": world.loom, "meters": "100", "grade": "A",
                           "weight_kg": "25"})  # fmt: skip
    return world


def first(conn, sql):
    return conn.execute(sql).fetchone()[0]


def bill_id(conn):
    return first(conn, "SELECT id FROM bill ORDER BY rowid")


def doffed_twice(conn):
    for row_id in ("b1", "b2"):
        movement(conn, row_id, "100", place="grey_cloth", unit="m", than_id="t1", quality_id="q", grade="A",
                 lot_id=None, source_type="doffing")  # fmt: skip


BREAKS = {
    "stock_never_negative": lambda w: movement(w.conn, "b", "-99999", lot_id=w.lot("T-031")),
    "stock_sources": lambda w: movement(w.conn, "b", "5", source_type="dispatch"),
    "one_doffing_per_than": lambda w: doffed_twice(w.conn),
    "beam_length": lambda w: movement(
        w.conn, "b", "5000", place="on_loom", unit="m", beam_id=w.beam("BM-0101"), loom_id=w.loom, lot_id=None
    ),
    "grey_cloth": lambda w: movement(
        w.conn, "b", "50", place="grey_cloth", unit="m", than_id="ghost", quality_id="q", grade="A", lot_id=None
    ),
    "reversals": lambda w: movement(
        w.conn, "b", "-1", reverses_id=first(w.conn, "SELECT id FROM stock_movement ORDER BY rowid")
    ),
    "bill_paid": lambda w: insert(w.conn, "bill_allocation", "b", bill_id=bill_id(w.conn), amount="9999999"),
    "bill_ledger": lambda w: insert(w.conn, "bill", "b", source_id="no-ledger", total="7"),
    "money_accounts": lambda w: insert(w.conn, "cash_line", "b", account_id="gone", money_in="1"),
}


def earned_by_a_stranger(w):
    doffing = first(w.conn, "SELECT id FROM document WHERE doc_type='doffing'")
    insert(w.conn, "worker_line", "b", source_type="doffing", source_id=doffing, employee_id="ghost",
           kind="earned", amount="1")  # fmt: skip


BREAKS["worker_balance"] = lambda w: insert(
    w.conn, "worker_line", "b", source_id="no-doc", employee_id="ghost", kind="earned", amount="1"
)
BREAKS["earnings_doffing"] = earned_by_a_stranger


def finish_load(w):
    load = first(w.conn, "SELECT id FROM beam_load WHERE finished_on IS NULL")
    w.save("beam_finish", {"date": date(2026, 12, 12), "load_id": load})


def closed_order_left_at_sizing(w):
    order = first(w.conn, "SELECT id FROM sizing_order WHERE status='Closed'")
    movement(w.conn, "b", "1", place="at_sizing", sizing_input_id=order, sizing_party_id=w.sizer)


def bana_left_on_finished_beam(w):
    finish_load(w)
    movement(w.conn, "b", "1", place="on_loom_bana", beam_id=w.beam("BM-0101"), loom_id=w.loom)


def meters_left_on_finished_beam(w):
    finish_load(w)
    movement(w.conn, "b", "5", place="on_loom", unit="m", beam_id=w.beam("BM-0101"), loom_id=w.loom, lot_id=None)


def entry(w, doc_type, **data):
    """A document row as if a faulty write had left it: the books below it do not match."""
    w.conn.execute(
        "INSERT INTO document (id, doc_type, doc_no, doc_date, data, created_at, updated_at) VALUES "
        "('d-x', ?, 'X-1', '2026-12-12', ?, 't', 't')",
        (doc_type, json.dumps(data)),
    )


def stray_move(w):
    entry(w, "use_change")
    movement(w.conn, "b", "1", source_type="use_change", source_id="d-x")


def over_allocated(w):
    entry(w, "payment", amount="1")
    insert(w.conn, "bill_allocation", "b", bill_id=bill_id(w.conn), amount="5", source_id="d-x")


BREAKS["sizing_closed"] = closed_order_left_at_sizing
BREAKS["bana_beam"] = bana_left_on_finished_beam
BREAKS["finished_beam"] = meters_left_on_finished_beam
BREAKS["doffing_production"] = lambda w: w.conn.execute(
    "UPDATE document SET status='cancelled' WHERE doc_type='production'"
)
BREAKS["processing_per_issue"] = lambda w: entry(w, "process_issue", meters="10")
BREAKS["packed_lots"] = lambda w: entry(
    w, "inhouse_packing", meters="10", pieces="0", piece_length_m="1", fents="0", loss="0"
)
BREAKS["moves_net"] = stray_move
BREAKS["sold_dispatch"] = lambda w: movement(
    w.conn, "b", "-1", place="sold_awaiting_dispatch", unit="m", than_id="ghost", sale_id="no-sale", lot_id=None,
    source_type="dispatch",
)  # fmt: skip
BREAKS["money_allocated"] = over_allocated
BREAKS["transfers"] = lambda w: insert(
    w.conn, "cash_line", "b", account_id="gone", money_in="1", source_type="transfer"
)


def result(report, key):
    return next(r for r in report.results if r.key == key)


def test_every_check_passes_on_good_books(w):
    report = run_checks(w.conn, OWNER)
    assert [r.key for r in report.results] == list(CHECKS)
    assert all(r.passed and not r.findings for r in report.results)
    assert report.passed


def test_every_check_has_a_broken_row_and_known_fields():
    assert set(BREAKS) == set(CHECKS)
    assert not {f for c in CHECKS.values() for f in c.fields} - set(FIELDS)


@pytest.mark.parametrize("key", BREAKS)
def test_each_check_flags_its_broken_row_and_lists_the_records(w, key):
    BREAKS[key](w)
    found = result(run_checks(w.conn, OWNER), key)
    assert not found.passed
    assert all(f.records for f in found.findings)


def test_the_records_can_be_opened_and_the_difference_is_given(w):
    BREAKS["beam_length"](w)
    found = result(run_checks(w.conn, OWNER), "beam_length").findings[0]
    assert Record("beam", w.beam("BM-0101"), "BM-0101") in found.records
    assert found.difference and found.difference > Decimal(0)
    assert found.figures


def test_inv_r13_negative_stock_names_the_lot(w):
    BREAKS["stock_never_negative"](w)
    found = result(run_checks(w.conn, OWNER), "stock_never_negative").findings[0]
    assert found.records == (Record("yarn_lot", w.lot("T-031"), "T-031"),)
    assert found.difference < 0


@pytest.mark.parametrize("key", ["stock_never_negative", "beam_length", "grey_cloth", "bill_paid", "bill_ledger"])
def test_a_role_without_the_fields_sees_the_failure_but_no_figure(w, key):
    BREAKS[key](w)
    assert result(run_checks(w.conn, ACCOUNTANT), key).findings[0].figures
    for name in CHECKS[key].fields:
        with suppress(ValidationError):  # a required field cannot be hidden; hiding the others is enough
            FieldService(w.conn, OWNER).set(name, "hidden", role="accountant")
    for finding in result(run_checks(w.conn, ACCOUNTANT), key).findings:
        assert finding.figures == "" and finding.difference is None
        assert finding.detail == finding.subject


def test_one_hidden_field_is_enough_to_hide_the_figure(w):
    BREAKS["grey_cloth"](w)
    FieldService(w.conn, OWNER).set("grey_cloth_stock.meters", "hidden", role="accountant")
    assert result(run_checks(w.conn, ACCOUNTANT), "grey_cloth").findings[0].figures == ""


def test_money_figures_need_the_cost_permission(w):
    BREAKS["bill_paid"](w)
    viewer = replace(ACCOUNTANT, permissions=Permissions.of([("admin.integrity_check", "view")]))
    assert result(run_checks(w.conn, viewer), "bill_paid").findings[0].figures == ""


@pytest.mark.parametrize("role", ["manager", "viewer"])
def test_only_holders_of_the_integrity_check_permission_run_it(w, role):
    with pytest.raises(PermissionDenied):
        run_checks(w.conn, Session.builtin(role, "u3"))


def test_sync32_the_run_is_marked_local_copy_and_changes_nothing(w):
    for break_ in BREAKS.values():
        if break_ is not BREAKS["one_doffing_per_than"]:
            continue
        break_(w)
    before = w.conn.total_changes
    assert run_checks(w.conn, OWNER).source == "local copy"
    assert w.conn.total_changes == before
    assert first(w.conn, "PRAGMA query_only") == 0


def test_br93_a_check_cannot_write(w, monkeypatch):
    def fixes(conn):
        conn.execute("DELETE FROM sync_cursor")
        return []

    monkeypatch.setitem(CHECKS, "fixes", reconciliation.Check("fixes", "Fixes", fixes))
    found = result(run_checks(w.conn, OWNER), "fixes")
    assert not found.passed and "could not run" in found.findings[0].detail
    assert first(w.conn, "PRAGMA query_only") == 0


def test_a_later_step_adds_a_check_with_one_decorator(w, monkeypatch):
    monkeypatch.setattr(reconciliation, "CHECKS", dict(CHECKS))

    @reconciliation.check("new_one", "A new check")
    def new_one(conn):
        yield reconciliation.Finding("X-1", "something is wrong")

    assert not result(run_checks(w.conn, OWNER), "new_one").passed
    assert "X-1" in {f.rule for f in reconciliation.reconcile(w.conn)}


def test_the_command_runs_the_registry_on_the_local_copy_without_figures(w, db_path, capsys):
    assert check_books(db_path) == 0
    out = capsys.readouterr().out
    assert "local copy" in out and all(c.title in out for c in CHECKS.values())
    BREAKS["beam_length"](w)
    assert check_books(db_path) == 1
    out = capsys.readouterr().out
    assert "FAIL" in out and "INV-R4" in out and "BM-0101" in out
    assert "5000" not in out and "1080" not in out  # nobody is signed in, so no figure is printed
