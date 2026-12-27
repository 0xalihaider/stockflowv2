"""Client branding (`public/branding.json`) and the small-screen layouts."""

import json
from dataclasses import replace

import pytest
from ops_support import OWNER
from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QTableWidget, QTableWidgetItem, QWidget

from stockflow import branding
from stockflow.ui import theme
from stockflow.ui.field_help import ScreenHelp
from stockflow.ui.responsive import ColumnFit, FlowLayout, StackingSplitter


def test_the_shipped_branding_file_loads():
    shipped = branding.read(branding.public_dirs()[0])
    assert shipped.company_name and shipped.logo and shipped.logo.is_file()
    assert not shipped.help_urdu and "accent" in shipped.colors
    assert shipped.logo_data_url().startswith("data:image/webp;base64,")


def test_bad_values_are_ignored_not_fatal(tmp_path):
    (tmp_path / "branding.json").write_text("{not json", encoding="utf-8")
    assert branding.read(tmp_path) == branding.Branding()
    data = {"company_name": "X", "logo": "none.png", "colors": {"accent": "red", "text": "#000000"}}
    (tmp_path / "branding.json").write_text(json.dumps(data), encoding="utf-8")
    found = branding.read(tmp_path)
    assert found.logo is None and found.colors == {"text": "#000000"} and found.help_urdu


def test_colors_replace_the_theme(qapp, monkeypatch):
    before = theme.ACCENT
    monkeypatch.setattr(theme, "ACCENT", before)  # restored afterwards
    theme.apply(qapp, {"accent": "#123456", "_qss": "#000000"})
    assert theme.ACCENT == "#123456" and "#123456" in qapp.styleSheet()
    theme.apply(qapp, {"accent": before})


def test_a_toolbar_wraps_and_a_narrow_page_stacks(qtbot):
    bar_host = QWidget()
    qtbot.addWidget(bar_host)
    bar = FlowLayout(bar_host)
    for text in ("first label", "second label", "third label"):
        bar.addWidget(QLabel(text))
    assert bar.heightForWidth(1000) < bar.heightForWidth(100)

    split = StackingSplitter()
    qtbot.addWidget(split)
    split.show()
    split.resize(600, 500)
    qtbot.waitUntil(lambda: split.orientation() == Qt.Orientation.Vertical)
    split.resize(1200, 500)
    qtbot.waitUntil(lambda: split.orientation() == Qt.Orientation.Horizontal)


@pytest.mark.parametrize(("language", "shown"), [("en", False), ("ur", True), ("both", True)])
def test_hidden_urdu_help_still_shows_to_a_user_who_reads_urdu(qtbot, conn, monkeypatch, language, shown):
    monkeypatch.setattr(branding, "current", branding.Branding(help_urdu=False))
    owner = QWidget()
    qtbot.addWidget(owner)
    popup = ScreenHelp(conn, replace(OWNER, label_language=language), "quality").show(owner, "ppi", "PPI")
    assert popup.urdu.isVisibleTo(popup) == shown


def test_columns_grow_to_their_text_and_keep_a_dragged_width(qtbot):
    table = QTableWidget(1, 2)
    qtbot.addWidget(table)
    table.setHorizontalHeaderLabels(["A longer column heading", "B"])
    table.setItem(0, 1, QTableWidgetItem("x"))
    table.horizontalHeader().setDefaultSectionSize(60)
    table.setColumnWidth(0, 60)
    fitter = ColumnFit(table)
    fitter.fit()
    assert table.columnWidth(0) >= table.horizontalHeader().sectionSizeHint(0) > 60
    fitter.dragged.add(0)
    table.setColumnWidth(0, 50)
    fitter.fit()
    assert table.columnWidth(0) == 50
