"""The Dashboard (PRD Part 5): a tile per card; a click lists what is behind it, a row opens its Detail View."""

from __future__ import annotations

import sqlite3
from typing import Any

from PySide6.QtCore import QModelIndex, QSize, Qt
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QGridLayout,
    QLabel,
    QPushButton,
    QScrollArea,
    QSizePolicy,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.session import Session
from stockflow.services import dashboard
from stockflow.ui.field_help import ScreenHelp
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.rows_model import RowsModel

_ACROSS = 4


class _Card(QPushButton):
    """A button sized by its labels. Its own size hint knows only its (empty) text, so tall cards overlapped."""

    def sizeHint(self) -> QSize:  # noqa: N802
        layout = self.layout()
        return layout.totalMinimumSize() if layout else super().sizeHint()

    def minimumSizeHint(self) -> QSize:  # noqa: N802
        return self.sizeHint()


def _tile(title: str, value: str) -> QPushButton:
    """A card: small muted title over the figure. The labels let the clicks through to the button."""
    tile = _Card()
    tile.setObjectName("card")
    tile.setAccessibleName(f"{title}: {value}")
    tile.setSizePolicy(QSizePolicy.Policy.Preferred, QSizePolicy.Policy.Expanding)  # one height along a row
    layout = QVBoxLayout(tile)
    layout.setContentsMargins(14, 10, 14, 10)
    layout.setSpacing(2)
    for text, name in ((title, "cardTitle"), (value, "cardValue")):
        label = QLabel(text)
        label.setObjectName(name)
        label.setAttribute(Qt.WidgetAttribute.WA_TransparentForMouseEvents)
        label.ensurePolished()  # the stylesheet font, before the height is asked for
        layout.addWidget(label)
    layout.addStretch(1)
    return tile


class DashboardPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.help = ScreenHelp(conn, session, "dashboard")
        self.cards: dict[str, dashboard.Card] = {}
        self.open_key = ""
        # one scroll area for the whole page: the cards keep their full height and the open list sits below them
        self.grid = QGridLayout()
        self.grid.setSpacing(10)
        self.heading = QLabel("Click a card to see the list behind it")
        self.heading.setObjectName("sectionTitle")
        self.body = QWidget()
        self.layout_ = QVBoxLayout(self.body)
        self.layout_.setContentsMargins(0, 0, 0, 0)
        self.layout_.addLayout(self.grid)
        self.layout_.addWidget(self.heading)
        self.layout_.addStretch(1)
        self.area = QScrollArea()
        self.area.setWidget(self.body)
        self.area.setWidgetResizable(True)
        self.area.setFrameShape(QScrollArea.Shape.NoFrame)
        outer = QVBoxLayout(self)
        outer.setContentsMargins(0, 0, 0, 0)
        outer.addWidget(self.area)
        self._to_list = False  # a card was clicked and its list is not yet in the scroll range
        self.area.verticalScrollBar().rangeChanged.connect(self._scroll_to_list)
        self.list_view: ListView | None = None

    def reload(self) -> None:
        self.cards = {card.key: card for card in dashboard.cards(self.conn, self.session)}
        while item := self.grid.takeAt(0):
            widget = item.widget()
            if widget:
                widget.deleteLater()
        for number, card in enumerate(self.cards.values()):
            tile = _tile(card.title, card.value)
            tile.clicked.connect(lambda _=False, key=card.key: self.open_card(key, scroll=True))
            self.help.attach(tile, card.key, card.title)
            self.grid.addWidget(tile, number // _ACROSS, number % _ACROSS)
        if self.open_key:
            self.open_card(self.open_key)

    def open_card(self, key: str, scroll: bool = False) -> None:
        if self.list_view:
            self.list_view.hide()
            self.list_view.deleteLater()
            self.list_view = None
        card = self.cards.get(key)
        self.open_key = key if card else ""
        if card is None:
            self.heading.setText("Click a card to see the list behind it")
            return
        self.heading.setText(card.title)
        rows = [dict(row) for row in card.rows]

        def fetch(offset: int, limit: int) -> list[dict[str, Any]]:
            return rows[offset : offset + limit]

        model = RowsModel(list(card.columns), fetch, page_size=500)
        table = QTableView()
        table.setModel(model)
        table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        table.horizontalHeader().setStretchLastSection(True)

        def show(index: QModelIndex) -> None:
            at = rows_of(model, lambda row: row.get("ref"))
            show_detail(self, self.conn, self.session, at, index.row(), changed=self.reload)

        table.doubleClicked.connect(show)
        self.list_view = ListView(table, title=card.title)
        self.list_view.setMinimumHeight(360)
        self.layout_.insertWidget(2, self.list_view, 1)
        model.reload()
        if scroll:
            self._to_list = True
            self.area.verticalScrollBar().setValue(self.heading.y())

    def _scroll_to_list(self, _low: int, high: int) -> None:
        if self._to_list and high:
            self._to_list = False
            self.area.verticalScrollBar().setValue(self.heading.y())

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
