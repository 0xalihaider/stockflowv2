"""Inventory screens (PRD Part 6): Stock Summary tiles and one filtered, read-only list for the other views.

Nothing is typed here. A lot, beam or than row opens its own Detail View (Part 4 §4.1). A double click on a total (a
tile, a quality, a waste source) opens the movements behind it (INV-09). In Stock Movement History a row opens the
entry that made the movement.
"""

from __future__ import annotations

import sqlite3
import sys
from collections.abc import Callable
from dataclasses import dataclass
from datetime import date
from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPersistentModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QKeySequence, QShortcut, QShowEvent
from PySide6.QtWidgets import QLabel, QListView, QPushButton, QTableView, QTabWidget, QToolButton, QVBoxLayout, QWidget

from stockflow.domain.money import display, unit_label
from stockflow.domain.session import Session
from stockflow.services.detail_service import ITEMS, Ref
from stockflow.services.field_service import hidden
from stockflow.services.inventory import StockFilter, cloth, stock
from stockflow.services.ops import queries
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.forms import DropdownField, OptionalDateField
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.responsive import FlowLayout
from stockflow.ui.rows_model import RowsModel

_Index = QModelIndex | QPersistentModelIndex


def _dmy(value: str | None) -> str:
    return f"{date.fromisoformat(value):%d-%m-%Y}" if value else ""


@dataclass(frozen=True)
class View:
    key: str  # permission key, also the menu key
    columns: tuple[tuple[str, ...], ...]  # (field, title) or (field, title, cost tag)
    load: Callable[[sqlite3.Connection, Session, StockFilter, int, int], list[dict[str, Any]]]
    filters: tuple[str, ...]  # of: owner, lot, quality, count, date_from, date_to
    drill: Callable[[dict[str, Any]], StockFilter | None] = lambda row: None
    shade: Callable[[dict[str, Any]], str | None] = lambda row: None
    paged: bool = False
    opens: str = ""  # a row is this record: it opens its Detail View, not the movements
    title: str = ""
    totals: tuple[str, ...] = ()


def _all(fn: Callable[..., list[dict[str, Any]]]) -> Callable[..., list[dict[str, Any]]]:
    """Views that read everything in one go: the page is a slice."""
    return lambda conn, session, f, offset, limit: fn(conn, session, f)[offset : offset + limit]


def _movements(conn: sqlite3.Connection, session: Session, f: StockFilter, offset: int, limit: int) -> list[Any]:
    rows, _total = stock.movements(conn, session, f, offset, limit)
    for row in rows:
        row["date"] = _dmy(row["date"])
    return rows


def _red_when_negative(row: dict[str, Any]) -> str | None:
    return "#ef9a9a" if row.get("negative") else None


YARN = View(
    "inventory.yarn_stock",
    (("lot_no", "Lot No"), ("owner", "Owner"), ("yarn_type", "Yarn Type"), ("count", "Count"), ("use", "Use"),
     ("opening", "Opening"), ("received", "Received Pounds"), ("sent", "Sent to Sizing"), ("returned", "Returned"),
     ("issued", "Issued to Looms"), ("purchase_return", "Purchase Return"), ("use_change", "Use Change"),
     ("adjusted", "Adjusted"),
     ("balance", "Balance Pounds"),
     ("rate_per_lb", "Rate per Pound", "cost"), ("value", "Value", "cost"), ("days", "Days in Stock")),
    _all(lambda conn, session, f: stock.yarn_stock(conn, session, f)),
    ("owner", "lot", "count", "date_to"),
    opens="yarn_lot",
    shade=_red_when_negative,
    title="Yarn Stock",
    totals=("opening", "received", "sent", "returned", "issued", "adjusted", "balance", "value"),
)  # fmt: skip
BEAMS = View(
    "inventory.beam_stock",
    (("beam_no", "Beam No"), ("owner", "Owner"), ("quality", "Quality"), ("lot_no", "Lot"),
     ("source", "Source"), ("sizing_output", "Entry"), ("length", "Beam Length"), ("status", "Status"),
     ("meters_left", "Meters of Tana Left"), ("expected_cloth", "Expected Cloth Left"),
     ("beam_cost", "Beam Cost", "cost")),
    _all(lambda conn, session, f: stock.beam_stock(conn, session, f)),
    ("owner", "lot", "quality", "count"),
    opens="beam",
    title="Beam Stock",
    totals=("length", "meters_left", "expected_cloth", "beam_cost"),
)  # fmt: skip
CLOTH_BY_QUALITY = View(
    "inventory.grey_cloth_stock",
    (("quality", "Quality"), ("grade", "Grade"), ("owner", "Owner"), ("thans", "Thans"), ("meters", "Meters"),
     ("value", "Value", "cost")),
    _all(lambda conn, session, f: stock.grey_cloth_by_quality(conn, session, f)),
    ("owner", "quality", "date_to"),
    drill=lambda row: StockFilter(quality_id=row["quality_id"], places=("grey_cloth",)),
    title="Grey Cloth by Quality",
    totals=("thans", "meters", "value"),
)  # fmt: skip
CLOTH_BY_THAN = View(
    "inventory.grey_cloth_stock",
    (("than_no", "Than No"), ("quality", "Quality"), ("grade", "Grade"), ("owner", "Owner"), ("meters", "Meters"),
     ("loom_no", "Loom"), ("beam_no", "Beam"), ("doffed_on", "Doffed On"), ("days", "Days in Stock"),
     ("status", "Status")),
    _all(lambda conn, session, f: [
        {**r, "doffed_on": _dmy(r["doffed_on"])} for r in stock.grey_cloth_by_than(conn, session, f)]),
    ("owner", "quality", "date_to"),
    opens="than",
    title="Grey Cloth by Than",
    totals=("meters",),
)  # fmt: skip


def _lot_views(stage: str, title: str) -> tuple[View, View]:
    """The by-quality and by-lot views of one processed stage (Part 8 §4.4)."""
    quality = View(
        "inventory.grey_cloth_stock",
        (("quality", "Quality"), ("design", "Design"), ("grade", "Grade"), ("owner", "Owner"), ("lots", "Lots"),
         ("quantity", "Quantity"), ("unit", "Unit"), ("value", "Value", "cost")),
        _all(lambda conn, session, f: cloth.by_quality(conn, session, stage, f)),
        ("owner", "quality", "date_to"),
        drill=lambda row: StockFilter(quality_id=row["quality_id"], places=(cloth.STAGES[stage][0],)),
        title=f"{title} by Quality",
        totals=("lots", "quantity", "value"),
    )  # fmt: skip
    item = View(
        "inventory.grey_cloth_stock",
        (("item_no", "Lot No"), ("quality", "Quality"), ("design", "Design"), ("grade", "Grade"), ("owner", "Owner"),
         ("quantity", "Quantity"), ("unit", "Unit"), ("source", "Source"), ("made_on", "Made On"),
         ("days", "Days in Stock"), ("status", "Status")),
        _all(lambda conn, session, f: [
            {**r, "made_on": _dmy(r["made_on"])} for r in cloth.by_item(conn, session, stage, f)]),
        ("owner", "quality", "date_to"),
        title=f"{title} by Lot",
        totals=("quantity",),
    )  # fmt: skip
    return quality, item


PRINTED_VIEWS = _lot_views("printed", "Printed Cloth")
PACKED_VIEWS = _lot_views("packed", "Packed Goods")
FENT_VIEWS = _lot_views("fents", "Fents")
WHERE_IS = View(
    "inventory.grey_cloth_stock",
    (("quality", "Quality"), ("owner", "Owner"), ("grey", "Grey in Factory"), ("grey_out", "Grey at Printers"),
     ("printed", "Printed in Factory"), ("printed_out", "Printed at Packers"), ("packed", "Packed (pcs)"),
     ("fents", "Fents"), ("sold", "Sold Awaiting Dispatch")),
    _all(lambda conn, session, f: cloth.where_is(conn, session, f)),
    ("owner", "quality", "date_to"),
    drill=lambda row: StockFilter(quality_id=row["quality_id"]),
    title="Where-Is",
    totals=("grey", "grey_out", "printed", "printed_out", "packed", "fents", "sold"),
)  # fmt: skip
WASTE = View(
    "inventory.waste",
    (("label", "Source"), ("in_lbs", "Received Pounds"), ("sold", "Sold Pounds"), ("disposed", "Disposed Pounds"),
     ("adjusted", "Adjusted"),
     ("balance", "Balance Pounds")),
    _all(lambda conn, session, f: stock.waste_by_source(conn, session, f)),
    ("owner", "date_to"),
    drill=lambda row: StockFilter(places=("waste",)),
    title="Waste Stock",
    totals=("in_lbs", "sold", "disposed", "adjusted", "balance"),
)  # fmt: skip
MOVEMENTS = View(
    "inventory.movement_history",
    (("date", "Date"), ("place", "Place"), ("item", "Lot / Beam / Than"), ("quality", "Quality"),
     ("owner", "Owner"), ("quantity", "+ / - Quantity"), ("unit", "Unit"), ("source", "Source"),
     ("reference", "Reference No"), ("user", "User")),
    _movements,
    ("owner", "lot", "quality", "count", "date_from", "date_to"),
    paged=True,
    title="Stock Movement History",
    totals=("quantity",),
)  # fmt: skip


class FilterBar(FlowLayout):
    """The shared filters of Part 6. Each page shows the ones it can use."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        wanted: tuple[str, ...],
        changed: Callable[[], None],
        help: ScreenHelp | None = None,
    ) -> None:
        super().__init__()
        self.help_buttons: dict[str, QToolButton] = {}
        self.conn, self.wanted = conn, wanted
        self.owner = DropdownField([])
        self.lot = DropdownField([])
        self.quality = DropdownField([])
        self.count_of = DropdownField([])
        self.date_from, self.date_to = OptionalDateField(), OptionalDateField()
        self.fields: dict[str, Any] = {
            "owner": self.owner,
            "lot": self.lot,
            "quality": self.quality,
            "count": self.count_of,
            "date_from": self.date_from,
            "date_to": self.date_to,
        }
        titles = {"owner": "Owner", "lot": "Lot", "quality": "Quality", "count": "Count", "date_from": "From",
                  "date_to": "Up to"}  # fmt: skip
        registered = {"lot": "lot_no", "date_from": "date", "date_to": "date"}
        for key in wanted:
            box: QWidget = QLabel(titles[key])
            if help:
                box, button = help.labelled(registered.get(key, key), titles[key], self.fields[key])
                if button:
                    self.help_buttons[key] = button
            self.addLabelled(box, self.fields[key])
        self.refresh_options()
        for key in wanted:
            self.fields[key].changed.connect(changed)

    def refresh_options(self) -> None:
        """Refill the lists. No change is signalled, or each step would read the stock again: callers reload once."""
        lists = [self.owner, self.lot, self.quality, self.count_of]
        for field in lists:
            field.blockSignals(True)
        try:
            self._fill_lists()
        finally:
            for field in lists:
                field.blockSignals(False)

    def _fill_lists(self) -> None:
        keep = {key: self.fields[key].value() for key in self.wanted if key in ("owner", "lot", "quality", "count")}
        conn = self.conn
        self.owner.set_options([("", "All owners"), ("own", "Own"), *queries.choices(conn, "clients")])
        self.lot.set_options([("", "All lots")] + [(r[0], r[1]) for r in conn.execute(
            "SELECT id, lot_no FROM yarn_lot ORDER BY lot_no")])  # fmt: skip
        self.quality.set_options([("", "All qualities"), *queries.choices(conn, "qualities")])
        counts = sorted({r[0] for r in conn.execute("SELECT count FROM yarn_lot")}, key=float)
        self.count_of.set_options([("", "All counts"), *((c, c) for c in counts)])
        for key, value in keep.items():
            self.fields[key].set_value(value or "")
        for key in ("owner", "lot", "quality", "count"):
            if self.fields[key].value() is None:
                self.fields[key].set_value("")

    def value(self) -> StockFilter:
        return StockFilter(
            owner=self.owner.value() or "",
            lot_id=self.lot.value() or "",
            quality_id=self.quality.value() or "",
            count=self.count_of.value() or "",
            date_from=self.date_from.value(),
            date_to=self.date_to.value(),
        )

    def set_filter(self, f: StockFilter) -> None:
        self.owner.set_value(f.owner)
        self.lot.set_value(f.lot_id)
        self.quality.set_value(f.quality_id)
        self.count_of.set_value(f.count)
        self.date_from.set_value(f.date_from)
        self.date_to.set_value(f.date_to)


class StockPage(QWidget):
    """One list of Part 6 with its filters."""

    drill_requested = Signal(object)  # a StockFilter for Stock Movement History
    source_requested = Signal(str)  # the id of the entry that made a movement

    def __init__(self, conn: sqlite3.Connection, session: Session, view: View) -> None:
        super().__init__()
        self.conn, self.session, self.view = conn, session, view
        self.extra = StockFilter()  # set by a drill: places, a than, a beam
        screen = view.key.split(".")[1]
        screen = "waste_stock" if screen == "waste" else screen
        help = ScreenHelp(conn, session, screen)
        self.bar = FilterBar(conn, view.filters, self._filters_changed, help)
        self.note = QLabel()
        gone = hidden(conn, session, screen)
        columns = [(c[0], c[1]) for c in view.columns if c[0] not in gone]
        self._all_rows: list[dict[str, Any]] = []  # a view read in one go, handed out in pages
        self.model = RowsModel(columns, self._fetch, page_size=500, shade=view.shade)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        HelpHeader(self.table, help, [key for key, _ in columns])
        self.list_view = ListView(
            self.table,
            title=view.title,
            gone=lambda: hidden(conn, session, screen),
            totals=view.totals,
            unit_key="unit" if view is MOVEMENTS else "",
        )
        self.detail: DetailView | None = None
        if view.opens:  # the record's Detail View on a click or Enter (Part 4 §4.1)
            self.table.clicked.connect(self._open)
            self.table.activated.connect(self._open)
        else:
            self.table.doubleClicked.connect(self._double_clicked)
        if view is MOVEMENTS:  # the row's entry opens on a click or Enter too
            self.table.clicked.connect(self._double_clicked)
            self.table.activated.connect(self._double_clicked)
        elif not view.opens:
            QShortcut(
                QKeySequence(Qt.Key.Key_Return), self.table, context=Qt.ShortcutContext.WidgetShortcut
            ).activated.connect(lambda: self._double_clicked(self.table.currentIndex()))
        layout = QVBoxLayout(self)
        layout.addLayout(self.bar)
        layout.addWidget(self.note)
        layout.addWidget(self.list_view, 1)  # spare height goes to the list, not the filters
        self.model.reload()

    def add_action(self, text: str, run: Callable[[], None]) -> QPushButton:
        """A button above the list, for a screen that belongs to this one."""
        button = QPushButton(text)
        button.clicked.connect(lambda _=False: run())
        layout = self.layout()
        assert isinstance(layout, QVBoxLayout)
        layout.insertWidget(1, button, 0, Qt.AlignmentFlag.AlignLeft)
        return button

    def current_filter(self) -> StockFilter:
        from dataclasses import replace

        shown = self.bar.value()
        return replace(shown, places=self.extra.places, than_id=self.extra.than_id, beam_id=self.extra.beam_id)

    def apply(self, f: StockFilter) -> None:
        """Show these movements (a drill from another screen)."""
        self.extra = f
        self.bar.set_filter(f)
        self.model.reload()

    def _filters_changed(self) -> None:
        self.extra = StockFilter()  # a drill's extra narrowing ends when the person changes a filter
        self.model.reload()

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        if self.view.paged:
            f = self.current_filter()
            if not offset:
                self.note.setText(f"{stock.movements(self.conn, self.session, f, 0, 1)[1]:,} movements")
            return self.view.load(self.conn, self.session, f, offset, limit)
        if not offset:
            rows = self.view.load(self.conn, self.session, self.current_filter(), 0, sys.maxsize)
            self._all_rows = rows
            if rows and "meters" in rows[0]:  # not there when Field Visibility hides it
                self.note.setText(f"Total {display(sum((r['meters'] for r in rows), stock.ZERO))} m")
        return self._all_rows[offset : offset + limit]

    def _open(self, index: QModelIndex) -> None:
        kind = self.view.opens
        at = rows_of(self.model, lambda row: Ref(kind, row[ITEMS[kind].column]))
        show_detail(self, self.conn, self.session, at, index.row())

    def _double_clicked(self, index: QModelIndex) -> None:
        if not index.isValid():
            return
        row = self.model.row(index.row())
        if self.view is MOVEMENTS:
            self.table.setCurrentIndex(index)
            self.source_requested.emit(row["source_id"])
            return
        wanted = self.view.drill(row)
        if wanted is not None:
            self.drill_requested.emit(wanted)

    def reload(self) -> None:
        self.bar.refresh_options()
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)


class CardModel(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.cards: list[dict[str, Any]] = []

    def set_cards(self, cards: list[dict[str, Any]]) -> None:
        self.beginResetModel()
        self.cards = cards
        self.endResetModel()

    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self.cards)

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        card = self.cards[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return card_text(card)
        if role == Qt.ItemDataRole.BackgroundRole:
            return QBrush(QColor("#ef9a9a" if card["value"] < 0 else "#e3f2fd"))
        if role == Qt.ItemDataRole.ForegroundRole:
            return QBrush(QColor("#111111"))
        if role == Qt.ItemDataRole.ToolTipRole:
            return card.get("note", "")
        return None


def card_text(card: dict[str, Any]) -> str:
    places = 1 if card["unit"] == "beams" else 2
    text = f"{card['title']}\n{display(card['value'], 0 if places == 1 else 2)} {unit_label(card['unit'])}"
    if card.get("second") is not None:
        text += f"\n{display(card['second'], 0)} {card['second_unit']}"
    if card.get("partial"):
        text += "\n(yarn only)"
    return text


class SummaryPage(QWidget):
    """Stock Summary (§3.1): one tile per stock place. Double click a tile for its movements."""

    drill_requested = Signal(object)

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.bar = FilterBar(conn, ("owner", "date_to"), self.reload)
        self.model = CardModel()
        self.view = QListView()
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setSpacing(8)
        self.view.setGridSize(QSize(230, 100))
        self.view.setModel(self.model)
        self.view.doubleClicked.connect(self._double_clicked)
        layout = QVBoxLayout(self)
        layout.addLayout(self.bar)
        layout.addWidget(self.view)
        self.reload()

    def card_text(self, number: int) -> str:
        return str(self.model.index(number).data())

    def _double_clicked(self, index: QModelIndex) -> None:
        card = self.model.cards[index.row()]
        if card["places"]:
            from dataclasses import replace

            self.drill_requested.emit(replace(self.bar.value(), places=card["places"]))

    def reload(self) -> None:
        self.model.set_cards(stock.summary(self.conn, self.session, self.bar.value()))

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.bar.refresh_options()
        self.reload()
        super().showEvent(event)


class StockTabs(QTabWidget):
    """A screen of Part 6 with more than one view (Grey Cloth: by quality and by than)."""

    drill_requested = Signal(object)
    source_requested = Signal(str)

    def __init__(self, *tabs: tuple[str, QWidget]) -> None:
        super().__init__()
        for title, page in tabs:
            self.addTab(page, title)
            if isinstance(page, StockPage | StockTabs):
                page.drill_requested.connect(self.drill_requested)
                page.source_requested.connect(self.source_requested)

    def reload(self) -> None:
        for number in range(self.count()):
            page = self.widget(number)
            reload = getattr(page, "reload", None)
            if callable(reload):
                reload()
