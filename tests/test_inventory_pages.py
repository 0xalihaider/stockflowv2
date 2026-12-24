"""P6-02, 04, 06, 08, 10, 12: the Inventory screens show the service's figures, drill to movements and hide costs."""

from datetime import date

import pytest
from ops_support import OWNER, World
from PySide6.QtCore import Qt

from stockflow.domain.session import Session
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.stock_page import StockPage

_WINDOWS = []  # qtbot keeps only a weak reference


def window(qtbot, conn, session=OWNER):
    win = MainWindow(conn, session)
    _WINDOWS.append(win)
    qtbot.addWidget(win)
    return win


def grid(page):
    model = page.model
    return [[model.index(r, c).data() for c in range(model.columnCount())] for r in range(model.rowCount())]


def headers(page):
    return [page.model.headerData(c, Qt.Orientation.Horizontal) for c in range(page.model.columnCount())]


@pytest.fixture
def w(conn):
    world = World(conn)
    world.chain_to_loom()
    world.production()
    world.save("doffing", {"date": date(2026, 12, 11), "loom_id": world.loom, "meters": "100", "grade": "A",
                           "weight_kg": "25"})  # fmt: skip
    return world


def test_stock_summary_tiles_and_their_movements(qtbot, w):
    win = window(qtbot, w.conn)
    win.open_page("inventory.stock_summary")
    page = win.page("inventory.stock_summary")
    texts = [page.card_text(n) for n in range(page.model.rowCount())]
    assert any(t.startswith("Grey Cloth") and "100.00 m" in t for t in texts)
    assert any(t.startswith("Ready Beams") and "1 beams" in t and "1,080 m" in t for t in texts)
    assert any(t.startswith("Stock Value (Own)") for t in texts)  # the Owner holds view_costs_profit
    index = page.model.index([t.startswith("Grey Cloth") for t in texts].index(True))
    page.view.doubleClicked.emit(index)  # a double click opens the movements behind the card
    assert win.current_key() == "inventory.movement_history"
    history = win.page("inventory.movement_history")
    rows = grid(history)
    assert rows and {r[1] for r in rows} == {"Grey cloth"} and rows[0][7] == "Doffing"


def test_manager_sees_no_value_tile_and_no_money_columns(qtbot, w):
    win = window(qtbot, w.conn, Session.builtin("manager", "u2"))
    win.open_page("inventory.stock_summary")
    page = win.page("inventory.stock_summary")
    assert not any("Value" in page.card_text(n) for n in range(page.model.rowCount()))
    win.open_page("inventory.yarn_stock")
    yarn = win.page("inventory.yarn_stock")
    assert "Rate per lb" not in headers(yarn) and "Value" not in headers(yarn)
    win.open_page("inventory.beam_stock")
    assert "Beam Cost" not in headers(win.page("inventory.beam_stock"))


def test_yarn_stock_page_shades_negative_rows_and_filters(qtbot, w):
    w.conn.execute(
        "INSERT INTO stock_movement (id, move_date, place, lot_id, owner, quantity, unit, source_type, source_id, "
        "source_no, created_at) VALUES ('m-x', '2026-12-12', 'bana_store', ?, 'own', '-900', 'lbs', 'production', "
        "'s-x', 'PR-X', '2026-12-12T00:00:00')",
        (w.lot("B-032"),),
    )
    win = window(qtbot, w.conn)
    win.open_page("inventory.yarn_stock")
    page = win.page("inventory.yarn_stock")
    page.reload()
    by_lot = {r[0]: r for r in grid(page)}
    assert set(by_lot) == {"T-031", "B-032"} and by_lot["T-031"][12] == "38.00"
    negative = [n for n, r in enumerate(grid(page)) if r[0] == "B-032"][0]
    assert page.model.index(negative, 0).data(Qt.ItemDataRole.BackgroundRole) is not None
    page.bar.lot.set_value(w.lot("T-031"))
    assert [r[0] for r in grid(page)] == ["T-031"]


def test_beam_and_cloth_pages(qtbot, w):
    win = window(qtbot, w.conn)
    beams = page_rows(win, "inventory.beam_stock")
    assert {r[0]: r[7] for r in beams} == {"BM-0101": "On loom L-07", "BM-0102": "Ready"}
    cloth = win.page("inventory.grey_cloth_stock")
    cloth.reload()
    grey = cloth.widget(0)  # one tab per stage, then Where-Is
    by_quality, by_than = grey.widget(0), grey.widget(1)
    assert [r[1:5] for r in grid(by_quality)] == [["A", "Own", "1", "100.00"]]
    assert grid(by_than)[0][0].startswith("TH") and grid(by_than)[0][-1] == "In stock"


def page_rows(win, key):
    win.open_page(key)
    page = win.page(key)
    page.reload()
    return grid(page)


def test_waste_page_lists_waste_by_source(qtbot, w):
    win = window(qtbot, w.conn)
    win.open_page("inventory.waste")
    stock_tab = win.page("inventory.waste").widget(0)
    stock_tab.reload()
    rows = {r[0]: r for r in grid(stock_tab)}
    assert {"Sizing", "Bana", "Beam ends"} <= set(rows) and rows["Sizing"][5] == "13.19"


def test_the_reference_in_movement_history_opens_the_entry(qtbot, w):
    win = window(qtbot, w.conn)
    win.open_page("inventory.movement_history")
    history = win.page("inventory.movement_history")
    history.reload()
    assert isinstance(history, StockPage) and history.model.rowCount() > 5
    first_doffing = [n for n, r in enumerate(grid(history)) if r[7] == "Doffing"][0]
    history.table.doubleClicked.emit(history.model.index(first_doffing, 8))
    view = history.detail  # the Detail View, not the entry form (Part 4 §4.1)
    assert view.data.title.startswith("TH-") or "Doffing" in view.data.title
    assert win.current_key() == "inventory.movement_history"
    view.edit_btn.click()
    assert win.current_key() == "operations.doffing"


def test_waste_sale_and_adjustment_screens(qtbot, w):
    from ops_support import legacy_waste_sale, party

    buyer = party(w.conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)
    legacy_waste_sale(w.conn)
    win = window(qtbot, w.conn)
    win.open_page("inventory.waste")
    tabs = win.page("inventory.waste")
    sale = tabs.widget(2)  # after Waste Stock and Disposal
    sale.confirm = lambda warnings: True
    sale.form.field("date").set_value(date(2026, 12, 12))
    sale.form.field("party_id").set_value(buyer)
    sale.form.field("weight").set_value("1")
    sale.form.field("rate").set_value("40")
    sale.save()
    assert sale.message.text().startswith("Saved WS-"), sale.message.text()
    assert sale.model.rowCount() == 1

    win.open_page("inventory.stock_adjustment")
    page = win.page("inventory.stock_adjustment")
    page.confirm = lambda warnings: True
    page.form.field("place").set_value("waste")
    page.form.field("waste_source").set_value("sizing")
    page.form.field("counted").set_value("0")
    page.form.field("adjust_reason").set_value("")
    page.save()
    assert "Reason" in page.message.text()
    assert not page.form.isRowVisible("lot_id") and page.form.isRowVisible("waste_source")


def test_a_manager_cannot_open_stock_adjustment(qtbot, w):
    manager = Session.builtin("manager", "u2")
    win = window(qtbot, w.conn, manager)
    assert not manager.permissions.can("inventory.stock_adjustment", "view")
    with pytest.raises(KeyError):  # the menu entry is not there for a Manager
        win.page("inventory.stock_adjustment")
