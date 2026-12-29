"""Common list behaviour (PRD Part 4 §4.5, BR-19): one component, every built list."""

from __future__ import annotations

import os
import sys
from datetime import date
from decimal import Decimal

import pytest
from openpyxl import load_workbook
from ops_support import OWNER, World
from PySide6.QtPdf import QPdfDocument
from PySide6.QtPrintSupport import QPrinter
from PySide6.QtWidgets import QTableView
from test_operation_pages import page_of, window

from stockflow.domain.session import Session
from stockflow.services.field_service import FieldService
from stockflow.ui.list_view import ListView
from stockflow.ui.rows_model import RowsModel

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

ROWS = [
    {"no": "A-1", "date": "03-01-2026", "party": "Akram", "amount": Decimal("10.10"), "rate": Decimal("2.5")},
    {"no": "A-2", "date": "01-02-2026", "party": "=Bashir", "amount": Decimal("0.20"), "rate": Decimal("7")},
    {"no": "A-3", "date": "15-03-2026", "party": "Akram", "amount": None, "rate": Decimal("1")},
]


ACCOUNTANT = Session.builtin("accountant", "u3")


@pytest.fixture
def w(conn):
    return World(conn)


def make(qtbot, rows=ROWS, *, gone=frozenset(), page_size=2, **options):
    columns = [("no", "No"), ("date", "Date"), ("party", "Party"), ("amount", "Amount"), ("rate", "Rate")]
    model = RowsModel(columns, lambda off, lim: rows[off : off + lim], page_size=page_size)
    table = QTableView()
    table.setModel(model)
    options = {"date_key": "date", "filters": ("party",), "totals": ("amount",)} | options
    view = ListView(table, title="Test list", gone=lambda: set(gone), **options)
    qtbot.addWidget(view)
    model.reload()
    qtbot.waitUntil(lambda: model.complete, timeout=60_000)
    return view


def shown(view, key="no"):
    return [view.model.row(n)[key] for n in range(view.model.rowCount())]


def export(qtbot, view, tmp_path, kind):
    path = tmp_path / ("out.xlsx" if kind == "excel" else "out.pdf")
    view.ask_path = lambda _kind: str(path)
    getattr(view, f"{kind}_btn").click()
    qtbot.waitUntil(lambda: view.excel_btn.isEnabled(), timeout=60_000)
    return path


def sheet(path):
    return [[c for c in row] for row in load_workbook(path).active.iter_rows(values_only=True)]


def pdf_text(path):
    doc = QPdfDocument()
    doc.load(str(path))
    text = "".join(doc.getAllText(page).text() for page in range(doc.pageCount()))
    return "".join(text.split())  # the extractor breaks between glyphs


def test_search_filters_and_date_range_narrow_the_rows_and_totals(qtbot):
    view = make(qtbot)
    assert view.total("amount") == Decimal("10.30") and "3 rows" in view.totals_label.text()
    view.search.setText("akr")
    assert shown(view) == ["A-1", "A-3"] and view.total("amount") == Decimal("10.10")
    view.search.setText("")
    combo = view.filter_boxes["party"]
    combo.setCurrentIndex(combo.findData("=Bashir"))
    assert shown(view) == ["A-2"] and view.total("amount") == Decimal("0.20")
    combo.setCurrentIndex(0)
    view.date_from.set_value(date(2026, 2, 1))
    view.date_to.set_value(date(2026, 2, 28))
    assert shown(view) == ["A-2"]


def test_a_header_click_sorts_numbers_and_dates_by_value(qtbot):
    view = make(qtbot)
    header = view.table.horizontalHeader()
    header.sectionClicked.emit(3)
    assert shown(view) == ["A-3", "A-2", "A-1"]
    header.sectionClicked.emit(3)
    assert shown(view) == ["A-1", "A-2", "A-3"]
    header.sectionClicked.emit(1)
    assert shown(view) == ["A-1", "A-2", "A-3"]
    view.model.reload()  # the order survives a refresh
    qtbot.waitUntil(lambda: view.model.complete)
    assert shown(view) == ["A-1", "A-2", "A-3"]


def test_the_chooser_hides_a_column_from_the_table_and_the_export(qtbot, tmp_path):
    view = make(qtbot)
    assert view.column_titles() == ["No", "Date", "Party", "Amount", "Rate"]
    view.set_column("rate", False)
    assert view.table.isColumnHidden(4)
    assert sheet(export(qtbot, view, tmp_path, "excel"))[0] == ["No", "Date", "Party", "Amount"]


def test_a_hidden_field_is_absent_everywhere(qtbot, tmp_path):
    view = make(qtbot, gone={"amount"})
    assert "Amount" not in view.column_titles() and view.table.isColumnHidden(3)
    assert "Amount" not in view.totals_label.text() and view.total("amount") is None
    view.search.setText("10.10")
    assert shown(view) == []
    view.search.setText("")
    rows = sheet(export(qtbot, view, tmp_path, "excel"))
    assert "Amount" not in rows[0] and 10.1 not in rows[1]
    assert "Amount" not in pdf_text(export(qtbot, view, tmp_path, "pdf"))


def test_excel_reopens_with_exact_values_and_the_same_totals(qtbot, tmp_path):
    view = make(qtbot)
    rows = sheet(export(qtbot, view, tmp_path, "excel"))
    assert [Decimal(str(r[3])) for r in rows[1:3]] == [Decimal("10.1"), Decimal("0.2")]
    assert rows[1][1].date() == date(2026, 1, 3)
    assert rows[2][2] == "=Bashir"  # text, never a formula
    assert rows[-1][0] == "Total" and Decimal(str(rows[-1][3])) == view.total("amount")


@pytest.mark.skipif(
    sys.platform == "win32" and os.environ.get("QT_QPA_PLATFORM") == "offscreen",
    reason="BUG-18: the offscreen platform has no fonts on Windows",
)
def test_pdf_reopens_with_the_same_totals_and_print_uses_the_same_pages(qtbot, tmp_path):
    view = make(qtbot)
    text = pdf_text(export(qtbot, view, tmp_path, "pdf"))
    assert "Testlist" in text and "A-3" in text and "10.30" in text
    printer = QPrinter()
    printer.setOutputFormat(QPrinter.OutputFormat.PdfFormat)
    printer.setOutputFileName(str(tmp_path / "printed.pdf"))
    view.choose_printer = lambda: printer
    view.print_btn.click()
    qtbot.waitUntil(lambda: view.excel_btn.isEnabled(), timeout=60_000)
    assert "10.30" in pdf_text(tmp_path / "printed.pdf")


def test_quantities_in_different_units_are_not_added(qtbot):
    rows = [{"no": "1", "q": Decimal(2), "unit": "m"}, {"no": "2", "q": Decimal(3), "unit": "lbs"}]
    model = RowsModel([("no", "No"), ("q", "Qty")], lambda off, lim: rows[off : off + lim])
    table = QTableView()
    table.setModel(model)
    view = ListView(table, title="x", totals=("q",), unit_key="unit")
    qtbot.addWidget(view)
    model.reload()
    qtbot.waitUntil(lambda: model.complete)
    assert view.total("q") is None
    view.search.setText("lbs")  # not a column: nothing matches
    assert view.model.rowCount() == 0


def test_50000_rows_page_without_freezing(qtbot):
    asked: list[int] = []
    rows = [{"no": str(n), "amount": Decimal("0.01")} for n in range(50_000)]

    def fetch(offset, limit):
        asked.append(limit)
        return rows[offset : offset + limit]

    model = RowsModel([("no", "No"), ("amount", "Amount")], fetch, page_size=500)
    table = QTableView()
    table.setModel(model)
    view = ListView(table, title="Big", totals=("amount",))
    qtbot.addWidget(view)
    model.reload()
    assert model.rowCount() == 500 and not model.complete  # the screen is usable at once
    assert not view.excel_btn.isEnabled()  # no partial export
    qtbot.waitUntil(lambda: model.complete, timeout=120_000)
    assert model.rowCount() == 50_000 and max(asked) == 500
    assert view.total("amount") == Decimal("500.00")
    view.search.setText("49999")
    assert model.rowCount() == 1


def test_without_a_list_view_the_model_still_pages_only_on_demand(qtbot):
    model = RowsModel([("no", "No")], lambda off, lim: [{"no": str(n)} for n in range(off, off + lim)], page_size=10)
    model.reload()
    qtbot.wait(50)
    assert model.rowCount() == 10


# -- adopted by the built lists --------------------------------------------------------------------------------------
def test_every_built_list_uses_the_component(qtbot, w):
    main = window(qtbot, w.conn)
    bare = []
    for key in list(main._items):
        page = main.page(key)
        for table in page.findChildren(QTableView):
            model = table.model()
            if isinstance(model, RowsModel) and not isinstance(table.parentWidget(), ListView):
                bare.append(key)
    assert bare == []
    assert main.page("masters.parties").findChildren(ListView)


def test_document_list_searches_filters_exports_and_opens_the_shown_row(qtbot, w, tmp_path):
    w.bora()
    w.bora(lines=[w.line("T-040", "Tana"), w.line("B-041", "Bana")])
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    view = page.list_view
    qtbot.waitUntil(lambda: page.model.complete)
    assert page.model.rowCount() == 2 and "2 rows" in view.totals_label.text()
    second = page.model.row(1)["doc_no"]
    view.search.setText(second)
    assert shown(view, "doc_no") == [second]
    page.table.clicked.emit(page.model.index(0, 0))
    assert second in page.detail.windowTitle() or second in str(page.detail.data.summary)
    page.detail.close()
    assert "status_text" in view.filter_boxes and view.date_key == "date_text"
    assert sheet(export(qtbot, view, tmp_path, "excel"))[1][0] == second


def test_master_list_totals_balances_and_hides_a_hidden_column_cc68(qtbot, w, tmp_path):
    FieldService(w.conn, OWNER).set("party.phone", "hidden", role="accountant")
    main = window(qtbot, w.conn, session=ACCOUNTANT)
    view = main.page("masters.parties").list_view
    qtbot.waitUntil(lambda: view.model.complete)
    assert "Phone" not in view.column_titles()
    rows = sheet(export(qtbot, view, tmp_path, "excel"))
    assert "Phone" not in rows[0] and "Current Balance" in rows[0]
    assert view.total("current_balance") is not None


def test_payables_totals_reopen_in_the_export(qtbot, w, tmp_path):
    w.bora()
    page = page_of(window(qtbot, w.conn), "finance.payables").widget(0)
    view = page.list_view
    qtbot.waitUntil(lambda: view.model.complete)
    assert view.total("balance") > 0
    rows = sheet(export(qtbot, view, tmp_path, "excel"))
    assert Decimal(str(rows[-1][rows[0].index("Balance")])) == view.total("balance")


def test_payables_with_the_balance_hidden_shows_no_total(qtbot, w, tmp_path):
    w.bora()
    FieldService(w.conn, OWNER).set("payables.balance", "hidden", role="accountant")
    page = page_of(window(qtbot, w.conn, session=ACCOUNTANT), "finance.payables").widget(0)
    view = page.list_view
    qtbot.waitUntil(lambda: view.model.complete)
    assert "Balance" not in view.column_titles() and view.total("balance") is None and page.totals.text() == ""
    assert "Balance" not in sheet(export(qtbot, view, tmp_path, "excel"))[0]


def test_movement_history_pages_are_read_in_index_order_without_sorting(w):
    plan = w.conn.execute(
        "EXPLAIN QUERY PLAN SELECT * FROM stock_movement_live "
        "ORDER BY move_date DESC, created_at DESC, id DESC LIMIT 500 OFFSET 49000"
    ).fetchall()
    detail = " ".join(r[-1] for r in plan)
    assert "stock_movement_newest" in detail and "TEMP B-TREE FOR ORDER BY" not in detail
