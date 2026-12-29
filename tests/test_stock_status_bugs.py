"""BUG-09, 10, 11: opening yarn has its own column, a than that left says where to, sold waste is not cloth."""

from datetime import date
from decimal import Decimal

from ops_support import OWNER, World, party
from test_accept_op import on

from stockflow.services.inventory import cloth, stock
from stockflow.ui.pages.stock_page import YARN, StockPage

DAY = date(2026, 12, 20)


def woven(conn):
    """A world with one 100 m than in grey stock."""
    world = World(conn)
    world.chain_to_loom()
    world.production()
    world.than = world.save("doffing", {"date": date(2026, 12, 11), "loom_id": world.loom, "meters": "100",
                                        "grade": "A", "weight_kg": "25"})  # fmt: skip
    [(than,)] = conn.execute("SELECT id FROM than").fetchall()
    return world, than


def opening_yarn(world):
    line = {"lot_no": "OY-1", "yarn_type": "Cotton", "count": "30", "total_lbs": "400", "cost_per_lb": "300"}
    world.save("opening_yarn", {"date": date(2026, 12, 1), "lines": [line]})


def status(conn, than):
    return stock.than_status(conn, than)[0]


def test_bug10_a_split_than_says_split(conn):
    w, than = woven(conn)
    w.save("than_tool", {"date": DAY, "than_id": w.than, "tool_reason": "Checked", "tool": "split",
                         "pieces": [{"meters": "60"}, {"meters": "40"}]})  # fmt: skip
    assert status(conn, than) == "Split"


def test_bug10_a_than_marked_fent_says_so(conn):
    w, than = woven(conn)
    w.save("than_tool", {"date": DAY, "than_id": w.than, "tool_reason": "Checked", "tool": "fent"})
    assert status(conn, than) == "Marked fent"


def test_bug10_a_than_sent_for_processing_never_says_adjusted_out(conn):
    w, than = woven(conn)
    on(conn, "processing")
    w.save("process_issue", {"date": DAY, "process_type_id": "5f000008-0000-4000-8000-000000000001",
                             "party_id": party(conn, "Example Printers", "Printer"), "rate": "30",
                             "lines": [{"item_id": than}]})  # fmt: skip
    assert status(conn, than) == "At processor"


def test_bug11_sold_waste_waiting_for_dispatch_is_not_in_the_cloth_view(conn):
    conn.execute(
        "INSERT INTO stock_movement (id, move_date, place, waste_source, sale_id, owner, quantity, unit, source_type, "
        "source_id, source_no, created_by, created_at) VALUES ('m1', '2026-12-20', 'sold_awaiting_dispatch', "
        "'sizing', 's1', 'own', '25', 'lbs', 'sale', 's1', 'X-1', 'u1', '2026-12-20T00:00:00Z')"
    )
    assert cloth.where_is(conn, OWNER) == []


def test_bug09_opening_yarn_is_shown_as_opening(conn):
    w = World(conn)
    opening_yarn(w)
    [row] = [r for r in stock.yarn_stock(conn, OWNER) if r["lot_no"] == "OY-1"]
    assert (row["opening"], row["received"], row["balance"]) == (Decimal(400), 0, Decimal(400))


def test_bug19_opening_a_stock_page_reads_the_stock_once(qtbot, conn, monkeypatch):
    """Refilling the filter lists used to read the whole stock once per step (13 times for Yarn Stock)."""
    w = World(conn)
    opening_yarn(w)
    page = StockPage(conn, OWNER, YARN)
    qtbot.addWidget(page)
    calls = []
    real = stock.yarn_stock
    monkeypatch.setattr(stock, "yarn_stock", lambda *a, **k: calls.append(1) or real(*a, **k))
    page.reload()
    assert len(calls) == 1 and page.model.rowCount() == 1
