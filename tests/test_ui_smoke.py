from PySide6.QtCore import Qt

from stockflow.services.party_service import PartyService
from stockflow.ui.main_window import MODULES, MainWindow


def test_main_window_shows_prd_modules(qtbot, conn):
    w = MainWindow(conn, "owner", None)
    qtbot.addWidget(w)
    w.show()
    assert [w.nav.item(i).text() for i in range(w.nav.count())] == list(MODULES)
    assert len(MODULES) == 9
    w.on_sync_status({"online": False, "pending": 3, "rejected": 1, "conflict": 0, "message": "retry"})
    assert "Offline" in w.sync_label.text() and "3" in w.sync_label.text()


def test_parties_page_saves_and_lists(qtbot, conn):
    w = MainWindow(conn, "owner", None)
    qtbot.addWidget(w)
    w.nav.setCurrentRow(list(MODULES).index("Masters"))
    page = w.pages.currentWidget()
    page.name.setText("Example Textiles")
    page.roles.item(1).setCheckState(Qt.CheckState.Checked)
    page.save()
    assert page.model.rowCount() == 1
    assert PartyService(conn, "owner", None).list_page()[0]["party_name"] == "Example Textiles"


def test_large_list_loads_incrementally(qtbot, conn):
    svc = PartyService(conn, "owner", None)
    conn.execute("BEGIN")
    conn.executemany(
        "INSERT INTO party (id, party_name, party_type, created_at, updated_at) VALUES (?,?,?,?,?)",
        [(f"id{i:05d}", f"Party {i:05d}", "Company", "t", "t") for i in range(5000)],
    )
    conn.execute("COMMIT")
    w = MainWindow(conn, "owner", None)
    qtbot.addWidget(w)
    page = w.pages.widget(list(MODULES).index("Masters"))
    assert page.model.rowCount() == 200  # first page only; the rest loads on scroll
    page.model.fetchMore()
    assert page.model.rowCount() == 400
    assert len(svc.list_page(4900, 200)) == 100
