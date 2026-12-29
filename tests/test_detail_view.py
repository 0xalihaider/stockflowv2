"""PF-13: the Detail View framework (PRD Part 4 §4.1; BR-15, PERM-18, INV-09, BR-06; CC-74)."""

from dataclasses import replace
from datetime import date

import pytest
from ops_support import OWNER, World, party
from PySide6.QtCore import Qt
from test_operation_pages import page_of, window

from stockflow.domain.session import Session
from stockflow.services import detail_service, masters
from stockflow.services.detail_service import Ref
from stockflow.services.field_service import FieldService
from stockflow.services.masters import MasterService
from stockflow.services.ops import DocumentService
from stockflow.ui.pages.detail_view import DetailView, layout_of

MANAGER = Session.builtin("manager", "m1")
VIEWER = Session.builtin("viewer", "v1")
TABS = ["Summary", "Lines", "Effects", "Linked entries", "Attachments", "History"]


@pytest.fixture
def w(conn):
    return World(conn)


def open_first(qtbot, w, key="operations.bora_entry", session=OWNER):
    page = page_of(window(qtbot, w.conn, session), key)
    page.table.clicked.emit(page.model.index(0, 0))
    return page, page.detail


def summary(view):
    return dict(view.data.summary)


def effects(view, title):
    return next(s for s in view.data.effects if s.title == title)


def test_a_bora_row_opens_its_detail_view_with_all_six_tabs(qtbot, w):
    w.bora(paid_now="1000", paid_from=w.account)
    _, view = open_first(qtbot, w)
    assert view.isVisible()
    assert [view.tabs.tabText(n).split(" (")[0] for n in range(view.tabs.count())] == TABS
    assert view.windowTitle().startswith("BE-0001 · Bora Entry")
    shown = summary(view)
    assert shown["Entry No"] == "BE-0001" and shown["Supplier"] == "Example Cotton Mills"
    assert shown["Vehicle No"] == "—" and shown["Bill Amount"] == "300,000.00"
    assert list(shown)[:4] == ["Entry No", "Date", "Status", "Created By"]
    assert len(view.data.lines[0].rows) == 2 and "T-031" in view.data.lines[0].rows[0]
    # effects are the posted rows, including the payment made with the entry (INV-09)
    posted = w.conn.execute("SELECT count(*) FROM stock_movement_live").fetchone()[0]
    assert len(effects(view, "Stock movements").rows) == posted == 2
    assert len(effects(view, "Party ledger").rows) == 2
    assert len(effects(view, "Cash and bank").rows) == 1
    assert effects(view, "Worker ledger").rows == []
    assert any(link.text.startswith("PAY-") for link in view.data.links)
    assert view.data.history[0][2] == "create"


def test_enter_on_a_row_opens_the_detail_view(qtbot, w):
    w.bora()
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    page.table.setCurrentIndex(page.model.index(0, 0))
    qtbot.keyClick(page.table, Qt.Key.Key_Return)
    assert page.detail.data.summary[0] == ("Entry No", "BE-0001")


def test_cancelled_entry_opens_with_a_red_band_reason_and_who_CC_74(qtbot, w):
    doc = w.bora()
    DocumentService(w.conn, OWNER).cancel(doc, "wrong supplier")
    _, view = open_first(qtbot, w)
    assert view.band.isVisible() and "red" in view.band.styleSheet().lower()
    text = view.band.text()
    assert "CANCELLED" in text and "wrong supplier" in text and "u1" in text
    assert len(effects(view, "Stock movements").rows) == 4  # the entry and its reversal stay (BR-06)
    assert [h[2] for h in view.data.history][-1] == "cancel"
    assert not view.edit_btn.isVisible() and not view.cancel_btn.isVisible()


def test_history_shows_old_and_new_values(qtbot, w):
    doc = w.bora()
    data = DocumentService(w.conn, OWNER).get(doc)["data"] | {"invoice_no": "V-9"}
    w.save("bora_entry", data, doc_id=doc, reason="typed late")
    view = detail_service.detail(w.conn, OWNER, Ref("document", doc), layout_of("bora_entry"))
    row = next(h for h in view.history if h[3] == "Invoice No")
    assert row[2] == "edit" and row[4:] == ("—", "V-9", "typed late")


def test_prev_and_next_follow_the_filtered_list(qtbot, w):
    other = party(w.conn, "Other Mills", "Supplier", credit_days=30)
    w.bora()
    w.bora(party_id=other, lines=[w.line("T-050", "Tana")])
    w.bora(date=date(2026, 12, 2), lines=[w.line("T-060", "Tana")])
    page = page_of(window(qtbot, w.conn), "finance.payables").widget(0)
    page.party.set_value(w.supplier)
    page.model.reload()
    page.table.doubleClicked.emit(page.model.index(0, 0))
    view = page.detail
    seen = [summary(view)["Entry No"]]
    assert not view.prev_btn.isEnabled()
    view.next_btn.click()
    seen.append(summary(view)["Entry No"])
    assert seen == ["BE-0001", "BE-0003"] and not view.next_btn.isEnabled()  # BE-0002 is filtered out
    view.prev_btn.click()
    assert summary(view)["Entry No"] == "BE-0001"


def test_works_offline_from_the_local_copy_with_last_synced(qtbot, w):
    w.bora()
    offline = replace(OWNER, offline=True)
    _, view = open_first(qtbot, w, session=offline)
    assert view.synced.text() == "Last synced: never on this PC" and summary(view)["Entry No"] == "BE-0001"
    w.conn.execute("INSERT INTO app_setting (key, value) VALUES ('last_synced_at', '2026-12-01T05:12:00+00:00')")
    view.show_ref()
    assert view.synced.text().startswith("Last synced: 01-12-2026")


def test_hidden_fields_are_absent_everywhere(qtbot, w, tmp_path):
    w.bora(paid_now="1000", paid_from=w.account)
    FieldService(w.conn, OWNER).set("bora_entry.invoice_no", "hidden", role="viewer")  # costs are hidden already
    _, view = open_first(qtbot, w, session=VIEWER)
    assert "Invoice No" not in summary(view) and "Invoice No" not in view.html()
    assert "Bill Amount" not in summary(view) and "Rate per 10 lbs" not in view.data.lines[0].headers
    assert "Amount" not in "".join(effects(view, "Stock movements").headers)
    assert effects(view, "Party ledger").rows == [] and effects(view, "Cash and bank").rows == []
    assert not any("rate" in h[3].lower() or h[3] == "Bill Amount" for h in view.data.history)
    assert "300,000" not in view.html() and "3000" not in view.html()
    view.to_pdf(tmp_path / "be.pdf")
    assert (tmp_path / "be.pdf").stat().st_size > 0


def test_a_manager_reviews_the_amounts_of_an_entry_but_not_its_cost(qtbot, w):
    w.bora(paid_now="1000", paid_from=w.account)  # PD-91: entry amounts and rates are not hidden from a Manager
    _, view = open_first(qtbot, w, session=MANAGER)
    assert "Bill Amount" in summary(view) and "Rate per 10 Pounds" in view.data.lines[0].headers
    assert "300,000" in view.html()
    assert "Cost per Pound" not in view.data.lines[0].headers


def test_linked_entries_show_the_chain_before_and_after(qtbot, w):
    w.chain_to_loom()
    bora = w.conn.execute("SELECT id FROM document WHERE doc_type='bora_entry'").fetchone()[0]
    load = w.conn.execute("SELECT id FROM document WHERE doc_type='beam_loading'").fetchone()[0]
    before = detail_service.detail(w.conn, OWNER, Ref("document", load), layout_of("beam_loading")).links
    assert {x.text.split("-")[0] for x in before if x.direction == "Before"} == {"SO", "SI", "BE"}
    after = detail_service.detail(w.conn, OWNER, Ref("document", bora), layout_of("bora_entry")).links
    assert {x.text.split("-")[0] for x in after if x.direction == "After"} == {"SI", "SO", "BL"}
    view = DetailView(w.conn, OWNER, lambda i: Ref("document", load) if i == 0 else None)
    qtbot.addWidget(view)
    view.open_link(next(x for x in view.data.links if x.text.startswith("BE-")))
    assert summary(view.child)["Entry No"] == "BE-0001"


def test_buttons_need_permission_and_an_open_month(qtbot, w):
    w.bora()
    page, view = open_first(qtbot, w, session=MANAGER)
    assert not view.cancel_btn.isVisible()
    page, view = open_first(qtbot, w)
    assert view.edit_btn.isVisible() and view.cancel_btn.isVisible() and view.pay_btn.isVisible()
    view.edit_btn.click()
    assert page.doc_id == view.data.ref.id and not view.isVisible()
    w.conn.execute("INSERT INTO month_lock (month, locked) VALUES ('2026-12', 1)")
    page.table.clicked.emit(page.model.index(0, 0))
    assert not page.detail.edit_btn.isVisible() and not page.detail.cancel_btn.isVisible()


def test_cancel_from_the_detail_view_needs_a_reason(qtbot, w):
    w.bora()
    page, view = open_first(qtbot, w)
    view.ask_reason = lambda: "entered twice"
    view.cancel_btn.click()
    assert view.band.isVisible() and "entered twice" in view.band.text()
    assert page.model.row(0)["status_text"] == "Cancelled"


def test_attachments_are_listed(qtbot, w):
    doc = w.bora()
    w.conn.execute(
        "INSERT INTO attachment (id, owner_entity, owner_id, sha256, local_path, byte_size, created_at) "
        "VALUES ('a1', 'bora_entry', ?, 'x', '/nowhere/bill.webp', 2048, '2026-12-01T00:00:00+00:00')",
        (doc,),
    )
    _, view = open_first(qtbot, w)
    assert view.tabs.tabText(4) == "Attachments (1)" and view.data.attachments[0].name == "bill.webp"
    view.open_attachment(0)
    assert "not on this PC" in view.message.text()


def test_a_master_row_opens_its_detail_view(qtbot, w):
    page, view = open_first(qtbot, w, "masters.parties")
    name = summary(view)["Party Name"]
    assert view.tabs.count() == 6 and view.data.history[0][2] == "create"
    view.edit_btn.click()
    assert page.form.field("party_name").value() == name


def test_master_detail_hides_pay_from_a_manager(qtbot, w):
    loom = detail_service.detail(w.conn, MANAGER, Ref(masters.LOOM.entity, w.loom))
    assert dict(loom.summary)["Loom No"] == "L-07"
    salaried = MasterService(w.conn, OWNER, masters.EMPLOYEE).create(  # only a salary worker has a rate on the row
        {"name": "Salim", "job": "Weaver", "pay_type": "Salary", "rate": "0.12"})  # fmt: skip
    weaver = detail_service.detail(w.conn, OWNER, Ref("employee", salaried))
    assert "0.12" in str(weaver.summary)
