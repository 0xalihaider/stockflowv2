"""Client, 30 Dec 2026: minimum bags per yarn type. Stock and alerts come from the stock book; none are stored."""

from __future__ import annotations

from decimal import Decimal

import pytest
from ops_support import OWNER, World
from PySide6.QtWidgets import QMessageBox

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.services import min_stock
from stockflow.services.dashboard import cards
from stockflow.services.inventory import stock
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.min_stock import MinStockDialog

MANAGER = Session.builtin("manager", "u2")


@pytest.fixture(autouse=True)
def no_boxes(monkeypatch):
    monkeypatch.setattr(QMessageBox, "warning", lambda *a: None)


@pytest.fixture
def w(conn):
    return World(conn)


def limit(conn, bags, yarn_type="Cotton", session=OWNER):
    min_stock.set_minimum(conn, session, yarn_type, bags)


def level(conn, yarn_type="Cotton", session=OWNER):
    return next(x for x in min_stock.report(conn, session).levels if x.yarn_type == yarn_type)


def bora(w, *bags, yarn_type="Cotton", lot="L"):
    """One Tana line of 100 Pounds bags per number given."""
    lines = [w.line(f"{yarn_type}-{lot}-{n}", "Tana") | {"bags": str(b), "yarn_type": yarn_type}
             for n, b in enumerate(bags)]  # fmt: skip
    return w.bora(lines=lines)


def test_the_owner_sets_a_limit_and_it_is_queued_and_survives_a_restart(conn, w, db_path):
    limit(conn, 100)
    limit(conn, 80)
    assert min_stock.minimums(conn) == {"Cotton": 80}
    queued = conn.execute("SELECT count(*) FROM outbox WHERE entity='setting' AND entity_id='min_bag_stock'")
    assert queued.fetchone()[0] >= 1
    again = connect(db_path)
    assert min_stock.minimums(again) == {"Cotton": 80}
    again.close()
    limit(conn, None)
    assert min_stock.minimums(conn) == {}


@pytest.mark.parametrize("role", ["manager", "accountant", "viewer"])
def test_nobody_but_the_owner_changes_a_limit(conn, role):
    with pytest.raises(PermissionDenied):
        limit(conn, 5, session=Session.builtin(role, "u9"))
    assert min_stock.minimums(conn) == {}


@pytest.mark.parametrize(("yarn_type", "bags"), [("Cotton", -1), ("Cotton", "2.5"), ("Silk-none", 5)])
def test_a_bad_limit_is_refused(conn, yarn_type, bags):
    with pytest.raises(ValidationError):
        limit(conn, bags, yarn_type)


@pytest.mark.parametrize(
    ("minimum", "status", "shortage"),
    [(5, min_stock.HEALTHY, 0), (10, min_stock.AT, 0), (25, min_stock.BELOW, 15)],
)
def test_status_and_shortage(conn, w, minimum, status, shortage):
    bora(w, 4, 6)  # ten bags in two lots
    limit(conn, minimum)
    found = level(conn)
    assert (found.bags, found.status, found.shortage) == (Decimal(10), status, shortage)


def test_each_yarn_type_is_judged_on_its_own_stock(conn, w):
    bora(w, 10)
    bora(w, 2, yarn_type="PC")
    limit(conn, 5)
    limit(conn, 5, "PC")
    limit(conn, 1, "Polyester")  # a limit and no stock at all
    got = {x.yarn_type: (x.bags, x.status) for x in min_stock.report(conn, OWNER).levels}
    assert got == {
        "Cotton": (Decimal(10), min_stock.HEALTHY),
        "PC": (Decimal(2), min_stock.BELOW),
        "Polyester": (Decimal(0), min_stock.BELOW),
    }


def test_the_alert_follows_replenishment_edit_and_cancel(conn, w):
    limit(conn, 8)
    doc = bora(w, 5)
    assert level(conn).status == min_stock.BELOW
    bora(w, 5, lot="M")  # replenished: the alert clears by itself
    assert (level(conn).bags, len(min_stock.report(conn, OWNER).alerts)) == (10, 0)
    entry = w.svc.get(doc)
    data = entry["data"]
    data["lines"][0]["bags"] = "1"
    del data["lines"][0]["weighed_lbs"], data["lines"][0]["total_lbs"]  # as the form: not weighed apart
    w.svc.save("bora_entry", data, doc_id=doc, based_on=entry["revision"], reason="count", accept_warnings=True)
    assert (level(conn).bags, len(min_stock.report(conn, OWNER).alerts)) == (6, 1)  # short again: active again
    w.svc.cancel(doc, "wrong")
    assert level(conn).bags == 5


def test_a_lot_in_kilograms_counts_in_bags(conn, w):
    line = w.line("K-1", "Tana") | {"weight_unit": "kg", "unit_per_bag": "45", "bags": "5"}
    del line["lbs_per_bag"]
    w.bora(lines=[line])
    limit(conn, 5)
    assert (level(conn).bags, level(conn).status) == (Decimal("5.00"), min_stock.AT)


def test_counting_changes_nothing_and_matches_the_yarn_stock_screen(conn, w):
    bora(w, 4, 6)
    limit(conn, 3)
    before = stock.yarn_stock(conn, OWNER)
    rows = conn.execute("SELECT count(*) FROM stock_movement").fetchone()[0]
    for _ in range(3):
        assert len(min_stock.report(conn, OWNER).levels) == 1
    assert stock.yarn_stock(conn, OWNER) == before
    assert conn.execute("SELECT count(*) FROM stock_movement").fetchone()[0] == rows
    assert level(conn).bags == sum(r["balance"] for r in before) / 100


def test_no_alert_before_the_first_sync_and_unsynced_entries_are_said(conn, w):
    limit(conn, 100)
    conn.execute("INSERT INTO app_setting (key, value) VALUES ('bound_server', 'https://x')")
    found = min_stock.report(conn, OWNER)
    assert found.problem and not found.alerts
    conn.execute("INSERT INTO app_setting (key, value) VALUES ('last_synced_at', '2026-12-30T00:00:00')")
    found = min_stock.report(conn, OWNER)
    assert found.alerts and "not synced" in found.note


def test_stock_under_a_lot_this_pc_lacks_raises_no_alert(conn, w):
    doc = bora(w, 4)
    limit(conn, 100)
    conn.execute("DELETE FROM document WHERE id=?", (doc,))  # as on a PC that never downloaded it
    found = min_stock.report(conn, OWNER)
    assert found.problem and not found.alerts


def test_the_switch_and_the_dashboard_card(conn, w):
    assert "low_bags" not in {c.key for c in cards(conn, OWNER)}  # no limit set
    bora(w, 2)
    limit(conn, 5)
    card = {c.key: c for c in cards(conn, OWNER)}["low_bags"]
    assert (card.value, card.rows[0]["shortage"]) == ("1", 3)
    assert min_stock.offered(conn, MANAGER) and level(conn, session=MANAGER).status == min_stock.BELOW
    conn.execute(
        "INSERT OR REPLACE INTO feature_switch (key, enabled, version, updated_at) VALUES ('min_bag_alerts', 0, 2, 'x')"
    )
    assert not min_stock.offered(conn, OWNER) and "low_bags" not in {c.key for c in cards(conn, OWNER)}


def test_the_screens(qtbot, conn, w):
    bora(w, 2)
    dialog = MinStockDialog(conn, OWNER)
    qtbot.addWidget(dialog)
    assert not dialog.editor.isHidden() and dialog.table.rowCount() == 0
    dialog.yarn_type.setCurrentIndex(dialog.yarn_type.findData("Cotton"))
    dialog.bags.setValue(5)
    dialog.save_btn.click()
    assert dialog.table.item(0, 4).text().endswith(min_stock.BELOW)
    other = MinStockDialog(conn, MANAGER)
    qtbot.addWidget(other)
    assert other.editor.isHidden() and other.table.rowCount() == 1
    window = MainWindow(conn, OWNER)
    qtbot.addWidget(window)
    assert window.low_stock_btn.text() == "Low bag stock (1)" and not window.low_stock_btn.isHidden()
    bora(w, 10, lot="M")
    window._update_low_stock()
    assert window.low_stock_btn.isHidden()
