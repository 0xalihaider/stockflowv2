"""P5 and P8 screens: entering the PRD examples through the widgets, permissions and unsynced state."""

from datetime import date

import pytest
from ops_support import OWNER, World
from test_ops_rules import build

from stockflow.domain.session import Session
from stockflow.services.masters import LOOM, MasterService
from stockflow.services.ops import DocumentService, queries
from stockflow.ui.main_window import MainWindow

D1 = date(2026, 12, 1)


@pytest.fixture
def w(conn):
    return World(conn)


_WINDOWS = []  # qtbot keeps only a weak reference


def window(qtbot, conn, session=OWNER):
    win = MainWindow(conn, session)
    _WINDOWS.append(win)
    qtbot.addWidget(win)
    return win


def page_of(win, key):
    win.open_page(key)
    page = win.page(key)
    page.reload()
    page.confirm = lambda warnings: True
    return page


def put(page, **values):
    for name, value in values.items():
        page.form.field(name).set_value(value)


def cell(model, row, name, value):
    column = [c.name for c in model.columns].index(name)
    assert model.setData(model.index(row, column), value), (name, value)


def add_line(grid, **values):
    grid.add_line()
    for name, value in values.items():
        cell(grid.model, grid.model.rowCount() - 1, name, value)


def bora_form(w, page):
    put(page, date=D1, party_id=w.supplier)
    for lot, use in (("T-031", "Tana"), ("B-032", "Bana")):
        add_line(page.grid, yarn_type="Cotton", count="30", use=use, lot_no=lot, bags="5", lbs_per_bag="100",
                 rate_per_10="3000")  # fmt: skip


def test_bora_entry_screen(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    bora_form(w, page)
    assert page.summary_text("bill_total") == "300,000.00" and page.summary_text("due_date") == "31-12-2026"
    page.save()
    assert page.message.text() == "Saved BE-0001"
    row = page.model.row(0)
    assert (row["doc_no"], row["sync_text"]) == ("BE-0001", "Not yet synced")
    assert w.stock("tana_store") == 500
    page.load(row["id"])
    put(page, reason="one bag less")
    cell(page.grid.model, 0, "bags", "4")
    page.save()
    assert w.stock("tana_store") == 400, page.message.text()
    page.load(row["id"])
    put(page, reason="typed twice")
    page.cancel_entry()
    assert w.stock("tana_store") == 0 and page.model.row(0)["status_text"] == "Cancelled"


def test_cc01_short_weight_on_the_bora_screen(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    page.confirm = lambda warnings: True
    bora_form(w, page)
    put(page, driver_name="Aslam", driver_phone="0300-1234567")
    cell(page.grid.model, 0, "weighed_lbs", "492")
    assert page.grid.model.rows[0]["bill_lbs"] == 500 and page.grid.model.rows[0]["short_excess_lbs"] == -8
    assert page.summary_text("short_excess_lbs") == "-8.00" and "short 8" in page.message.text()
    page.save()
    assert page.message.text() == "Saved BE-0001" and w.stock("tana_store") == 492
    page.load(page.model.row(0)["id"])
    assert page.grid.model.rows[0]["weighed_lbs"] == 492
    assert page.grid.model.rows[1]["weighed_lbs"] is None  # same as billed: stays blank, so it follows the bags
    assert page.form.field("driver_phone").value() == "0300-1234567"


def test_errors_show_on_the_screen_and_nothing_is_saved(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    put(page, date=D1)
    page.save()
    assert page.message.text().startswith("Supplier: "), page.message.text()  # the screen's name, not the column's
    assert page.model.rowCount() == 0


def test_buttons_a_role_cannot_use_are_hidden(qtbot, w):
    viewer = page_of(window(qtbot, w.conn, Session.builtin("viewer", "u9")), "operations.bora_entry")
    assert viewer.form_box.isHidden()
    manager = page_of(window(qtbot, w.conn, Session.builtin("manager", "u2")), "operations.bora_entry")
    assert not manager.save_btn.isHidden() and manager.cancel_btn.isHidden()
    assert manager.form.field("paid_now").isHidden() or not manager.form.isRowVisible("paid_now")


def test_sizing_screens(qtbot, w):
    w.bora()
    win = window(qtbot, w.conn)
    page = page_of(win, "operations.sizing_input")
    assert [label for _, label in page.grid.model.columns[0].options] == ["T-031 (500.00 Pounds)"]
    add_line(page.grid, lot_id=w.lot("T-031"), weight="500")
    put(page, date=date(2026, 12, 3), party_id=w.sizer,
        quality_id=w.quality, beam_length="1080", beams="2", rate="20000")  # fmt: skip
    assert (page.summary_text("yarn_needed"), page.summary_text("spare")) == (
        "448.81",
        "51.19",
    )  # F-07; the PRD shows one decimal
    page.save()
    assert page.message.text() == "Saved SI-001"

    out = page_of(win, "operations.sizing_output").received
    out.reload()
    out.confirm = lambda warnings: True
    order = w.conn.execute("SELECT id FROM sizing_order").fetchone()[0]
    put(out, date=date(2026, 12, 8), input_id=order, returned="38", bill="40000")
    for n in (1, 2):
        add_line(out.grid, beam_no=f"BM-010{n}", length="1080", weight="248")
    assert [f"{r['yarn_lbs']:.1f}" for r in out.grid.model.rows] == ["224.4", "224.4"]
    assert f"{out.grid.model.rows[0]['pickup_pct']:.1f}" == "10.5"
    assert out.summary_text("wastage") == "13.19"  # 500 - 448.81 - 38
    out.save()
    assert out.message.text() == "Saved SO-001"


def test_loading_finishing_and_the_status_board(qtbot, w):
    w.bora()
    w.sizing_output(w.sizing_input())
    win = window(qtbot, w.conn)
    page = page_of(win, "operations.beam_loading")
    put(page, date=date(2026, 12, 9), loom_id=w.loom, beam_id=w.beam("BM-0101"))
    page.save()
    assert page.message.text() == "Saved BL-0001"
    assert page.form.field("loom_id").editor.count() == 0  # the loom is busy
    beams = page.form.field("beam_id").editor
    assert [beams.itemText(i)[:7] for i in range(beams.count())] == ["BM-0102"]
    tabs = page_of(win, "operations.loom_status")
    board = tabs.board
    assert "L-07" in board.tile_text(0) and "Running" in board.tile_text(0)
    board.select(0)
    board.set_state("Stopped")
    put(tabs.form, stop_reason="Power cut")
    tabs.form.save()
    board.reload()
    assert "Stopped" in board.tile_text(0)
    board.select(0)
    board.set_state("Running")
    tabs.form.save()
    page = page_of(win, "operations.beam_loading")
    page.load(page.model.row(0)["id"])
    page.ask_beam_end = lambda: ("waste", False)
    page.finish_beam()
    board.reload()
    assert "Beam change" in board.tile_text(0), page.message.text()


def test_shift_grid_enters_every_loom_by_keyboard(qtbot, w):
    w.chain_to_loom()
    page = page_of(window(qtbot, w.conn), "operations.daily_production")
    page.date.set_value(date(2026, 12, 10))
    page.shift.set_value("Morning")
    page.load_looms()
    assert [r["loom_no"] for r in page.grid.model.rows] == ["L-07"]
    for name, value in (("meters", "30"), ("bana_lot_id", w.lot("B-032")), ("bana_lbs", "6"), ("stop_min", "60"),
                        ("stop_reason", "Power cut")):  # fmt: skip
        cell(page.grid.model, 0, name, value)
    page.save_all()
    assert "1 saved" in page.message.text() and w.stock("bana_store") == 494
    page.load_looms()
    assert page.grid.model.rowCount() == 0  # already entered
    page.entries.reload()
    assert page.entries.model.row(0)["sync_text"] == "Not yet synced"


def test_doffing_and_its_label(qtbot, w, tmp_path):
    w.chain_to_loom()
    page = page_of(window(qtbot, w.conn), "operations.doffing")
    put(page, date=date(2026, 12, 11), loom_id=w.loom, meters="100", grade="A", weight_kg="19")
    page.save()
    assert page.message.text() == "Saved TH-0001"
    page.load(page.model.row(0)["id"])
    out = tmp_path / "label.pdf"
    page.print_label(to_pdf=out)
    assert out.stat().st_size > 500


def test_job_work_order_screen(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.job_work_orders")
    put(page, date=D1, party_id=w.client, quality_id=w.quality, meters="1000", rate="0.30")
    page.save()
    assert page.message.text() == "Saved JW-001"
    page.load(page.model.row(0)["id"])
    assert "Received" in page.extra_info.text()


def test_payables_pay_button_and_allocation_grid(qtbot, w):
    w.bora()
    win = window(qtbot, w.conn)
    payables = page_of(win, "finance.payables").widget(0)
    assert payables.model.row(0)["balance"] == 300000
    assert "300,000.00" in payables.totals.text()
    payables.status.set_value("Paid")
    assert payables.model.rowCount() == 0
    payables.status.set_value("")
    payables.table.selectRow(0)
    payables.pay()
    page = win.page("finance.make_payment")
    assert win.current_key() == "finance.make_payment"
    page.confirm = lambda warnings: True
    assert page.form.field("party_id").value() == w.supplier
    put(page, date=date(2026, 12, 2), amount="200000", account_id=w.account)
    assert page.grid.model.rows[0]["amount"] == 200000
    assert page.grid.model.rows[0]["bill_date"] == "01-12-2026"
    cell(page.grid.model, 0, "amount", "150000")
    page.save()
    assert page.message.text() == "Saved PAY-0001", page.message.text()
    assert queries.payables(w.conn, OWNER)[1]["owed"] == 150000
    assert page.model.row(0)["sync_text"] == "Not yet synced"
    manager = window(qtbot, w.conn, Session.builtin("manager", "u2"))
    assert "finance.payables" not in manager._items and "finance.make_payment" not in manager._items


def test_client_beams_tab(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.sizing_output").client
    page.confirm = lambda warnings: True
    put(page, date=D1, party_id=w.client, quality_id=w.quality)
    add_line(page.grid, beam_no="CB-1", length="900")
    page.save()
    assert page.message.text().startswith("Saved SO-"), page.message.text()
    assert DocumentService(w.conn, OWNER).entries("client_beams")


def test_the_shift_grid_is_typed_by_keyboard(qtbot, w):
    from PySide6.QtCore import Qt
    from PySide6.QtWidgets import QLineEdit

    w.chain_to_loom()
    win = window(qtbot, w.conn)
    page = page_of(win, "operations.daily_production")
    page.date.set_value(date(2026, 12, 10))
    page.shift.set_value("Morning")
    page.load_looms()
    win.show()
    view, model = page.grid.view, page.grid.model
    column = [c.name for c in model.columns].index("meters")
    view.setFocus()
    view.setCurrentIndex(model.index(0, column))
    qtbot.keyClick(view, Qt.Key.Key_3)  # typing starts the edit, no mouse needed
    editor = view.findChild(QLineEdit)  # offscreen windows never hold the focus
    assert editor is not None
    qtbot.keyClicks(editor, "0")
    qtbot.keyClick(editor, Qt.Key.Key_Return)
    qtbot.waitUntil(lambda: model.rows[0]["meters"] == 30)


def test_dates_filters_and_conflict_names_read_like_the_screen(qtbot, w):
    from types import SimpleNamespace

    from stockflow.ui.pages.conflicts import record_label

    w.bora()
    page = page_of(window(qtbot, w.conn), "finance.payables").widget(0)
    assert (page.model.row(0)["bill_date"], page.model.row(0)["due_date"]) == ("01-12-2026", "31-12-2026")
    assert page.party.editor.currentText() == "All parties" and page.status.editor.currentText() == "Any status"
    assert page.model.rowCount() == 1
    item = SimpleNamespace(entity="document", entity_id="x", payload={"doc_type": "bora_entry", "doc_no": "BE-0001"})
    assert record_label(item) == "Bora Entry: BE-0001"
    assert DocumentService(w.conn, OWNER).entries("bora_entry")[0]["status_text"] == "Saved"


SCREENS = {
    "bora_entry": ("operations.bora_entry", None),
    "sizing_input": ("operations.sizing_input", None),
    "sizing_output": ("operations.sizing_output", "received"),
    "client_beams": ("operations.sizing_output", "client"),
    "beam_loading": ("operations.beam_loading", None),
    "production": ("operations.daily_production", "entries"),
    "doffing": ("operations.doffing", None),
    "job_order": ("operations.job_work_orders", None),
    "payment": ("finance.make_payment", None),
}


@pytest.mark.parametrize("kind", SCREENS)
def test_every_screen_hides_buttons_and_shows_unsynced_entries(qtbot, w, kind):
    w.save(kind, build(w, kind))
    key, part = SCREENS[kind]

    def screen(session):
        win = window(qtbot, w.conn, session)
        if key not in win._items:
            return None
        page = page_of(win, key)
        return getattr(page, part) if part else page

    owner = screen(OWNER)
    assert owner.model.row(0)["sync_text"] == "Not yet synced"
    assert owner.save_btn.isHidden() == (kind == "client_beams")  # legacy tab: read and cancel only (ADR-0004)
    assert owner.cancel_btn.isHidden()  # nothing chosen yet
    owner.load(owner.model.row(0)["id"])
    assert not owner.cancel_btn.isHidden()
    viewer = screen(Session.builtin("viewer", "u9"))
    assert viewer is None or viewer.form_box.isHidden()
    manager = screen(Session.builtin("manager", "u2"))
    if manager is not None:
        manager.load(manager.model.row(0)["id"]) if manager.can_edit else None
        assert manager.cancel_btn.isHidden()


def test_the_shift_grid_takes_every_loom(qtbot, w):
    w.chain_to_loom()
    masters = MasterService(w.conn, OWNER, LOOM)
    first = w.conn.execute("SELECT * FROM loom WHERE id=?", (w.loom,)).fetchone()
    second = masters.create({"loom_no": "L-08", "loom_type": first["loom_type"], "rpm": first["rpm"],
                                      "width_in": first["width_in"]})  # fmt: skip
    w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": second, "beam_id": w.beam("BM-0102")})
    page = page_of(window(qtbot, w.conn), "operations.daily_production")
    page.date.set_value(date(2026, 12, 10))
    page.shift.set_value("Morning")
    page.load_looms()
    assert [r["loom_no"] for r in page.grid.model.rows] == ["L-07", "L-08"]
    for row in (0, 1):
        cell(page.grid.model, row, "meters", "30")
    page.save_all()
    assert page.message.text() == "2 saved"


def test_cc12_production_screens_offer_only_the_looms_bana(qtbot, w):
    w.chain_to_loom()
    w.bora(lines=[w.line("B-40", "Bana", count="40")])
    page = page_of(window(qtbot, w.conn), "operations.daily_production")
    page.date.set_value(date(2026, 12, 10))
    page.shift.set_value("Morning")
    page.load_looms()
    column = [c.name for c in page.grid.model.columns].index("bana_lot_id")
    index = page.grid.model.index(0, column)
    editor = page.grid.view.itemDelegateForColumn(column).createEditor(page, None, index)
    assert [editor.itemData(i) for i in range(editor.count())] == [w.lot("B-032")]
    assert not page.grid.model.setData(index, w.lot("B-40"))
    form = page.entries.form
    form.field("loom_id").set_value(w.loom)
    put(page.entries, meters="30")
    box = form.field("bana_lot_id")
    box.set_value(w.lot("B-40"))
    assert box.value() != w.lot("B-40")
    box.set_value(w.lot("B-032"))
    assert box.value() == w.lot("B-032")
    assert dict(page.entries.spec.summary)["picks"] == "Picks"
