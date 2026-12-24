"""PF-09: the ⓘ icon and the F1 help pop-up in the shared widgets (PRD Part 4 §4.4; BR-18, PERM-13; CC-73)."""

import pytest
from ops_support import OWNER, World
from PySide6.QtCore import QPoint, Qt
from PySide6.QtGui import QFontDatabase
from test_operation_pages import page_of, window

from stockflow.domain.field_help import DEFAULTS
from stockflow.services.field_service import FieldService
from stockflow.ui import field_help
from stockflow.ui.field_help import ScreenHelp, first_sentence, urdu_font
from stockflow.ui.pages.operations import BeamEndDialog

F1 = Qt.Key.Key_F1


@pytest.fixture
def w(conn):
    return World(conn)


def hide(conn, key):
    FieldService(conn, OWNER).set(key, "hidden", role="owner")


def quality_page(qtbot, conn):
    page = page_of(window(qtbot, conn), "masters.qualities")
    page.window().show()
    return page


def press_f1(qtbot, widget):
    qtbot.keyClick(widget, F1)
    return widget.window().help_popup


def test_f1_in_a_field_opens_both_texts_and_urdu_is_right_to_left_cc73(qtbot, w):
    page = quality_page(qtbot, w.conn)
    popup = press_f1(qtbot, page.form.field("ppi").editor)
    assert popup.isVisible() and not popup.isModal()
    assert popup.title.text() == "ⓘ PPI"
    assert popup.english.text() == DEFAULTS["quality.ppi"].english
    assert popup.urdu.text() == DEFAULTS["quality.ppi"].urdu
    assert popup.urdu.layoutDirection() == Qt.LayoutDirection.RightToLeft
    assert popup.example.text() == "Example: 68"
    assert "Type: Input" in popup.footer.text() and "Who can edit: you can edit" in popup.footer.text()
    assert popup.layout().indexOf(popup.english) < popup.layout().indexOf(popup.urdu)


def test_the_icon_opens_the_popup_and_the_tooltip_is_one_sentence_cc73(qtbot, w):
    page = quality_page(qtbot, w.conn)
    button = page.form.help_button("ppi")
    assert button.isVisible() and button.text() == "ⓘ"
    first = "How many bana (weft) threads are packed into one inch of cloth along its length."
    assert button.toolTip() == first and page.form.field("ppi").editor.toolTip() == first
    button.click()
    assert button.window().help_popup.english.text().startswith(first)


def test_first_sentence():
    assert first_sentence("Most a party may owe. Days to pay.") == "Most a party may owe."
    assert first_sentence("Higher count = finer, e.g. 40 is finer than 30") == (
        "Higher count = finer, e.g. 40 is finer than 30"
    )
    assert first_sentence("") == ""


def test_a_hidden_field_has_no_icon_and_no_popup(qtbot, w):
    hide(w.conn, "quality.sale_rate")
    page = quality_page(qtbot, w.conn)
    assert page.form.help_button("sale_rate") is None or not page.form.help_button("sale_rate").isVisible()
    assert ScreenHelp(w.conn, OWNER, "quality").show(page, "sale_rate", "Sale rate") is None


def test_a_rule_made_while_the_page_is_open_takes_the_icon_away(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.job_work_orders")
    page.window().show()
    assert page.form.help_button("notes").isVisible()
    hide(w.conn, "job_order.notes")
    page.reload()
    assert not page.form.help_button("notes").isVisible()
    FieldService(w.conn, OWNER).set("job_order.notes", "view", role="owner")
    page.reload()
    assert page.form.help_button("notes").isVisible() and page.form.help_button("notes").isEnabled()
    assert "you can view only" in ScreenHelp(w.conn, OWNER, "job_order").show(page, "notes", "Notes").footer.text()


def test_urdu_comes_first_when_the_help_order_says_so(qtbot, w, monkeypatch):
    monkeypatch.setattr(field_help, "help_order", lambda session: ("urdu", "english"))
    page = quality_page(qtbot, w.conn)
    popup = press_f1(qtbot, page.form.field("ppi").editor)
    assert popup.layout().indexOf(popup.urdu) < popup.layout().indexOf(popup.english)


def test_nastaliq_is_used_when_installed_else_the_default_font(qapp, monkeypatch):
    monkeypatch.setattr(QFontDatabase, "families", lambda *a: ["Sans", "Noto Nastaliq Urdu"])
    assert urdu_font().families()[0] == "Noto Nastaliq Urdu"
    monkeypatch.setattr(QFontDatabase, "families", lambda *a: ["Sans"])
    assert urdu_font().family() == qapp.font().family()


def test_a_missing_text_says_so_cc73(qtbot, w, monkeypatch):
    monkeypatch.delitem(DEFAULTS, "job_order.notes")  # every key ships with a text; take one away
    page = page_of(window(qtbot, w.conn), "operations.job_work_orders")
    popup = ScreenHelp(w.conn, OWNER, "job_order").show(page, "notes", "Notes")
    assert popup.english.text() == "No help text yet." and popup.urdu.text() == "ابھی مدد دستیاب نہیں"


def header_of(table):
    return table.horizontalHeader()


def test_list_column_headers_have_icons_tooltips_click_and_f1(qtbot, w):
    page = quality_page(qtbot, w.conn)
    header = header_of(page.table)
    keys = [c[0] for c in page._columns()]
    name, rate = keys.index("quality_name"), keys.index("sale_rate")
    assert header.has_help(name) and not header.has_help(keys.index("sync_state"))
    assert header.tooltip(name) == first_sentence(DEFAULTS["quality.quality_name"].english)
    middle = header.sectionViewportPosition(name) + 15
    qtbot.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(middle, 5))
    assert getattr(page.window(), "help_popup", None) is None  # a click on the heading sorts
    assert page.model.order == ("quality_name", False)
    icon = header.sectionViewportPosition(name) + header.sectionSize(name) - 8
    qtbot.mouseClick(header.viewport(), Qt.MouseButton.LeftButton, pos=QPoint(icon, 5))
    assert page.window().help_popup.english.text() == DEFAULTS["quality.quality_name"].english
    page.window().help_popup.close()
    page.table.setCurrentIndex(page.model.index(0, rate))
    assert press_f1(qtbot, page.table).english.text() == DEFAULTS["quality.sale_rate"].english


def test_line_grid_headers_and_the_calculated_summary_have_help(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    page.window().show()
    names = [c.name for c in page.grid.model.columns]
    header = header_of(page.grid.view)
    assert header.has_help(names.index("lot_no"))
    page.grid.add_line()
    page.grid.view.setCurrentIndex(page.grid.model.index(0, names.index("count")))
    assert press_f1(qtbot, page.grid.view).english.text() == DEFAULTS["bora_entry.count"].english
    assert page.form.help_button("reason") is None  # not a registered field
    assert page.summary_help["bill_total"].isVisible()


def test_hidden_grid_column_has_no_icon(qtbot, w):
    hide(w.conn, "bora_entry.bill_lbs")
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    names = [c.name for c in page.grid.model.columns]
    assert not header_of(page.grid.view).has_help(names.index("bill_lbs"))


def test_report_filters_have_help(qtbot, w):
    page = page_of(window(qtbot, w.conn), "inventory.yarn_stock")
    page.window().show()
    assert page.bar.help_buttons["owner"].isVisible()
    popup = press_f1(qtbot, page.bar.owner.editor)
    assert popup.title.text() == "ⓘ Owner"
    assert header_of(page.table).has_help(0)


def test_detail_view_summary_and_lines_have_help(qtbot, w):
    w.bora()
    page = page_of(window(qtbot, w.conn), "operations.bora_entry")
    page.table.clicked.emit(page.model.index(0, 0))
    view = page.detail
    summary = view.summary_grid
    labels = [summary.item(r, 0).text() for r in range(summary.rowCount())]
    row = labels.index("Vehicle No")
    assert not summary.item(row, 0).icon().isNull()
    summary.setCurrentCell(row, 1)
    assert press_f1(qtbot, summary).title.text() == "ⓘ Vehicle No"
    view.help_popup.close()
    summary.cellClicked.emit(row, 0)
    assert view.help_popup.isVisible()
    assert view.tabs.widget(1).widget().findChildren(type(view.summary_grid))[0].horizontalHeader().has_help(0)


def test_beam_finished_dialog_has_help(qtbot, w):
    dialog = BeamEndDialog(help=ScreenHelp(w.conn, OWNER, "beam_finish"))
    qtbot.addWidget(dialog)
    dialog.show()
    assert press_f1(qtbot, dialog.beam_end).title.text() == "ⓘ Yarn left on the beam"
    assert dialog.help_buttons["last_than_crosses"].isVisible()


def test_shift_grid_date_has_help(qtbot, w):
    page = page_of(window(qtbot, w.conn), "operations.daily_production")
    page.window().show()
    assert press_f1(qtbot, page.date.editor).title.text() == "ⓘ Date"
