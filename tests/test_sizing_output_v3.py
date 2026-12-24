"""Sizing Output v3 (P6R-12, PRD Part 6 §2.4): close checkbox, wastage at close, open-order alert, claim (PD-75)."""

from datetime import date, timedelta
from decimal import Decimal

import pytest
from ops_support import OWNER, World
from PySide6.QtCore import Qt

from stockflow.domain.errors import ValidationError
from stockflow.services import books
from stockflow.services.ops import queries
from stockflow.services.reconciliation import reconcile
from stockflow.services.settings_service import SettingsService
from stockflow.ui.pages.operations import SPECS, SizingOutputPage

D = Decimal


@pytest.fixture
def w(conn):
    return World(conn)


def order(w, **over):
    w.bora()
    return w.sizing_input(beams="3", weight="500", **over)


def beam(n):
    return [{"beam_no": f"BM-{n}", "ends": "4788", "length": "720"}]


def receive(w, si, n, **over):
    return w.sizing_output(si, **({"beams_in": beam(n), "returned": "0", "close": None, "bill": "1000"} | over))


def data(w, doc):
    return w.svc.get(doc)["data"]


def debits(w):
    return [
        D(str(r[0]))
        for r in w.conn.execute(
            "SELECT debit FROM ledger_line_live AS l WHERE source_type='debit_note' AND reverses_id IS NULL "
            "AND NOT EXISTS (SELECT 1 FROM ledger_line_live AS r WHERE r.reverses_id = l.id)"
        )
    ]


def test_cc05_three_partial_receipts_waste_posted_only_on_the_closing_one(w):
    si = order(w)
    first, second = receive(w, si, 1), receive(w, si, 2)
    for so in (first, second):
        assert (data(w, so)["close"], data(w, so)["wastage"]) == (False, "0")
    assert w.stock("waste", waste_source="sizing") == 0
    last = receive(w, si, 3)  # all ordered beams are in: the box is ticked
    assert data(w, last)["close"] is True
    used = sum(D(data(w, so)["beams_in"][0]["yarn_lbs"]) for so in (first, second, last))
    assert D(data(w, last)["wastage"]) == 500 - used == w.stock("waste", waste_source="sizing")  # F-08, INV-R2
    assert reconcile(w.conn) == []


def test_cc06_claim_on_close_posts_one_debit_note_off_the_bill(w):
    si = order(w)
    so = receive(w, si, 1, close=True, claim_unreturned=True)
    d = data(w, so)
    value = D(d["wastage"]) * 300  # lot T-031: 3000 per 10 lbs
    assert D(d["claim_expected"]) == D(d["claim_amount"]) == value
    assert d["debit_note_no"].startswith("DN-") and debits(w) == [value]
    # the sizing bill takes what it can; the rest is an advance on the next bill (PD-76)
    used = w.conn.execute("SELECT dsum(amount) FROM bill_allocation_live WHERE source_id=?", (d["debit_note_id"],))
    assert D(str(used.fetchone()[0])) == 1000
    assert books.party_balance(w.conn, w.sizer) == value - 1000
    w.svc.cancel(so, "wrong")
    assert not debits(w) and books.party_balance(w.conn, w.sizer) == 0
    assert reconcile(w.conn) == []


def test_cc06_order_closed_with_no_beams_and_no_bill_can_still_be_claimed(w):
    si = order(w)
    so = w.sizing_output(si, beams_in=[], returned="0", bill=None, claim_unreturned=True, claim_amount="900")
    assert data(w, so)["wastage"] == "500" and debits(w) == [900]
    assert books.party_balance(w.conn, w.sizer) == 900


def test_claim_is_optional_and_needs_wastage_at_close(w):
    si = order(w)
    with pytest.raises(ValidationError, match="unreturned"):
        receive(w, si, 1, claim_unreturned=True)  # the order stays open: nothing is wasted yet
    so = receive(w, si, 1, close=True)
    assert data(w, so)["claim_amount"] == "0" and not debits(w)


def test_claim_amount_must_be_typed_when_this_pc_has_no_yarn_cost(w):
    si = order(w)
    w.conn.execute(
        "UPDATE document SET data=json_remove(data, '$.lines[0].cost_per_lb', '$.lines[0].rate_per_10') "
        "WHERE doc_type='bora_entry'"
    )
    with pytest.raises(ValidationError, match="type the amount"):
        receive(w, si, 1, close=True, claim_unreturned=True)
    so = receive(w, si, 1, close=True, claim_unreturned=True, claim_amount="50")
    assert data(w, so)["claim_expected"] is None and debits(w) == [50]


def _days_ago(w, days):
    return w.sizing_input(date=date.today() - timedelta(days=days))


def test_cc06_order_open_16_days_raises_the_alert(w):
    w.bora()
    si = _days_ago(w, 16)
    assert [(a["id"], a["days"]) for a in queries.sizing_alerts(w.conn, date.today())] == [(si, 16)]
    out = {"date": date.today(), "input_id": si, "beams_in": beam(1), "close": False, "bill": "1"}
    assert any("open 16 days" in x for x in w.svc.preview("sizing_output", out)[1])
    w.sizing_output(si, date=date.today())
    assert not queries.sizing_alerts(w.conn, date.today())


def test_the_alert_days_come_from_settings(w):
    w.bora()
    si = _days_ago(w, 15)
    assert not queries.sizing_alerts(w.conn, date.today())
    SettingsService(w.conn, OWNER).set("sizing_open_alert_days", 10)
    assert [a["id"] for a in queries.sizing_alerts(w.conn, date.today())] == [si]


def test_screen_ticks_close_when_all_beams_are_in_and_lists_old_orders(qtbot, w):
    w.bora()
    si = _days_ago(w, 16)
    page = SizingOutputPage(w.conn, OWNER, SPECS["sizing_output"])
    qtbot.addWidget(page)
    page.confirm = lambda warnings: True
    assert "SI-001" in page.extra_info.text() and "16 days" in page.extra_info.text()
    box = page.form.field("close")
    assert next(f.label for f in page.spec.fields if f.name == "close") == "Close Sizing Input?"
    page.form.field("input_id").set_value(si)

    def add(n):
        page.grid.add_line()
        row = page.grid.model.rowCount() - 1
        for name, value in (("beam_no", f"BM-{n}"), ("length", D("1080"))):
            column = [c.name for c in page.grid.model.columns].index(name)
            page.grid.model.setData(page.grid.model.index(row, column), value, Qt.ItemDataRole.EditRole)

    add(1)
    assert box.value() is False and page.summary_text("wastage") == "0.00"
    add(2)
    assert box.value() is True and page.summary_text("wastage") != "0.00"
    box.editor.click()  # the person's own choice stays
    assert box.value() is False and page.summary_text("wastage") == "0.00"
    box.editor.click()
    page.form.field("claim_unreturned").set_value(True)
    assert page.summary_text("claim_amount") not in ("", "0.00")
    page.save()
    assert page.message.text() == "Saved SO-001", page.message.text()
    page.load(page.model.row(0)["id"])
    assert box.value() is True and page.form.field("claim_unreturned").value() is True
    assert page.form.field("claim_amount").value() in ("", None)  # follows the wastage on an edit
    assert page.summary_text("debit_note_no").startswith("DN-")
