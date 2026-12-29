from PySide6.QtCore import Qt

from stockflow.domain.menu import MENU
from stockflow.domain.session import Session
from stockflow.services.feature_service import apply_server_row
from stockflow.services.party_service import PartyService
from stockflow.ui.main_window import MainWindow
from stockflow.ui.pages.parties import PartiesPage


def test_main_window_shows_prd_modules(qtbot, conn):
    w = MainWindow(conn, Session.builtin("owner"))
    qtbot.addWidget(w)
    w.show()
    tree = w.nav
    assert [tree.topLevelItem(i).text(0) for i in range(tree.topLevelItemCount())] == [m.label for m in MENU]
    assert len(MENU) == 10
    labels = [m.label for m in MENU]
    assert "Processing" in labels and "Workers and Payroll" in labels and "Gate" not in labels
    w.on_sync_status({"online": False, "pending": 3, "rejected": 1, "conflict": 0, "message": "retry"})
    assert "Offline" in w.sync_label.text() and "3" in w.sync_label.text()


def test_parties_page_saves_and_lists(qtbot, conn):
    w = MainWindow(conn, Session.builtin("owner"))
    qtbot.addWidget(w)
    w.open_page("masters.parties")
    page = w.pages.currentWidget()
    page.name.setText("Example Textiles")
    page.roles.item(1).setCheckState(Qt.CheckState.Checked)
    page.save()
    assert page.model.rowCount() == 1
    assert PartyService(conn, Session.builtin("owner")).list_page()[0]["party_name"] == "Example Textiles"


def test_large_list_loads_incrementally(qtbot, conn):
    svc = PartyService(conn, Session.builtin("owner"))
    conn.execute("BEGIN")
    conn.executemany(
        "INSERT INTO party (id, party_name, party_type, created_at, updated_at) VALUES (?,?,?,?,?)",
        [(f"id{i:05d}", f"Party {i:05d}", "Company", "t", "t") for i in range(5000)],
    )
    conn.execute("COMMIT")
    w = MainWindow(conn, Session.builtin("owner"))
    qtbot.addWidget(w)
    page = w.page("masters.parties")
    assert page.model.rowCount() == 200  # first page only; the rest loads on scroll
    page.model.fetchMore()
    assert page.model.rowCount() == 400
    assert len(svc.list_page(4900, 200)) == 100


def test_every_prd_sub_menu_has_its_own_page(qtbot, conn):
    apply_server_row(conn, {"key": "payment_authorization", "enabled": True, "version": 2})  # starts off
    w = MainWindow(conn, Session.builtin("owner"))
    qtbot.addWidget(w)
    keys = [sub.key for module in MENU for sub in module.subs]
    assert len(keys) == len(set(keys)) == 73
    opened = []
    for key in keys:
        w.open_page(key)
        assert w.current_key() == key
        opened.append(w.pages.currentWidget())
    assert len({id(p) for p in opened}) == len(keys)
    w.open_page("masters.parties")
    assert isinstance(w.pages.currentWidget(), PartiesPage)
    assert w.nav.currentItem().parent().text(0) == "Masters"
