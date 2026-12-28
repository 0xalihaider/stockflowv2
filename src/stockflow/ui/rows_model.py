"""Read-only grid model used by the list screens.

Rows arrive in pages (Qt's fetch-more pattern). With `drain()` switched on (every screen with a ListView does) the
rest of the pages are read one per turn of the event loop, so search, sort and totals cover the whole list without
freezing the screen. `row(n)` is the n-th row as shown: searched, filtered and sorted.
"""

from __future__ import annotations

import logging
import re
import sqlite3
from collections.abc import Callable, Collection
from datetime import date
from decimal import Decimal, InvalidOperation
from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt, QTimer, Signal
from PySide6.QtGui import QBrush, QColor

from stockflow.domain.errors import DomainError
from stockflow.domain.money import display, places_of, unit_label

_Index = QModelIndex | QPersistentModelIndex
_DMY = re.compile(r"(\d{2})-(\d{2})-(\d{4})$")
log = logging.getLogger(__name__)


def number_of(value: Any) -> Decimal | None:
    """The exact number in a cell ("1,234.50" counts), or None."""
    if isinstance(value, bool) or value is None:
        return None
    try:
        number = Decimal(str(value).replace(",", ""))
    except InvalidOperation:
        return None
    return number if number.is_finite() else None


def date_of(value: Any) -> date | None:
    """A cell as the lists show dates (dd-mm-yyyy), or ISO."""
    if isinstance(value, date):
        return value
    text = str(value or "")
    found = _DMY.match(text)
    try:
        return date(int(found[3]), int(found[2]), int(found[1])) if found else date.fromisoformat(text)
    except ValueError:
        return None


def text_of(value: Any, column: str = "") -> str:
    if isinstance(value, Decimal):
        return display(value, places_of(column))
    return "" if value is None else unit_label(value) if value == "lbs" else str(value)


def _sort_key(value: Any) -> tuple[int, Any]:
    if value is None or value == "":
        return (0, 0)
    if (day := date_of(value)) is not None:
        return (2, day)
    if (number := number_of(value)) is not None:
        return (1, number)
    return (3, str(value).casefold())


class RowsModel(QAbstractTableModel):
    """Read-only grid model with Qt's fetch-more pattern; data() stays cheap."""

    changed = Signal()  # the rows shown, or how far loading got

    def __init__(
        self,
        columns: list[tuple[str, str]],
        fetch_page: Callable[[int, int], list[Any]],
        page_size: int = 200,
        shade: Callable[[Any], str | None] | None = None,
    ) -> None:
        super().__init__()
        self._cols, self._fetch, self._page = columns, fetch_page, page_size
        self._shade = shade  # a colour name for a row, or None
        self._rows: list[Any] = []  # everything read so far, in the order it came
        self._shown: list[Any] = []
        self._exhausted = False
        self._needle = ""
        self._picked: dict[str, str] = {}
        self._dates: tuple[str, date | None, date | None] = ("", None, None)
        self._order: tuple[str, bool] | None = None  # (column key, descending)
        self.excluded: Collection[str] = ()  # columns this user may not see: never searched
        self._timer: QTimer | None = None

    @property
    def columns(self) -> list[tuple[str, str]]:
        return self._cols

    @property
    def complete(self) -> bool:
        return self._exhausted

    def row(self, number: int) -> Any:
        return self._shown[number]

    def shown(self) -> list[Any]:
        return self._shown

    def loaded(self) -> list[Any]:
        return self._rows

    def drain(self) -> None:
        """Read the remaining pages in the background of the event loop."""
        if self._timer is None:
            self._timer = QTimer(self)
            self._timer.timeout.connect(self._next_page)

    def _next_page(self) -> None:
        try:
            self.fetchMore()
        except sqlite3.Error, DomainError:  # the database closed, or the right was taken away
            log.exception("list loading stopped")
            self._exhausted = True
        if self._exhausted and self._timer:
            self._timer.stop()

    def reload(self) -> None:
        self.beginResetModel()
        self._rows, self._shown, self._exhausted = [], [], False
        self.endResetModel()
        if self.canFetchMore():
            self.fetchMore()
        if self._timer:
            if self._exhausted:
                self._timer.stop()
            else:
                self._timer.start(0)

    # -- narrowing and order ---------------------------------------------------------------------------------------
    def set_search(self, text: str) -> None:
        self._needle = text.strip().casefold()
        self._arrange()

    def set_pick(self, key: str, value: str) -> None:
        self._picked = {k: v for k, v in (self._picked | {key: value}).items() if v}
        self._arrange()

    def set_dates(self, key: str, start: date | None, end: date | None) -> None:
        self._dates = (key, start, end)
        self._arrange()

    def sort_by(self, key: str, descending: bool) -> None:
        self._order = (key, descending)
        self._arrange()

    @property
    def order(self) -> tuple[str, bool] | None:
        return self._order

    def _matches(self, row: Any) -> bool:
        if any(text_of(row.get(key)) != value for key, value in self._picked.items()):
            return False
        key, start, end = self._dates
        if start or end:
            day = date_of(row.get(key))
            if day is None or (start and day < start) or (end and day > end):
                return False
        if not self._needle:
            return True
        return any(self._needle in text_of(row.get(k)).casefold() for k, _ in self._cols if k not in self.excluded)

    def _arrange(self) -> None:
        self.beginResetModel()
        self._shown = [r for r in self._rows if self._matches(r)]
        if self._order:
            key, descending = self._order
            self._shown.sort(key=lambda r: _sort_key(r.get(key)), reverse=descending)
        self.endResetModel()
        self.changed.emit()

    # -- Qt ---------------------------------------------------------------------------------------------------------
    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._shown)

    def columnCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._cols)

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        row = self._shown[index.row()]
        key = self._cols[index.column()][0]
        value = None if key in self.excluded else row.get(key)
        if role == Qt.ItemDataRole.DisplayRole:
            return text_of(value)
        if role == Qt.ItemDataRole.BackgroundRole and self._shade is not None:
            colour = self._shade(row)
            return QBrush(QColor(colour)) if colour else None
        if role == Qt.ItemDataRole.ForegroundRole and self._shade is not None and self._shade(row):
            return QBrush(QColor("#111111"))
        if role == Qt.ItemDataRole.TextAlignmentRole and isinstance(value, Decimal):
            return int(Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter)
        return None

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self._cols[section][1]
        return None

    def canFetchMore(self, parent: _Index = QModelIndex()) -> bool:  # noqa: B008
        return not parent.isValid() and not self._exhausted

    def fetchMore(self, parent: _Index = QModelIndex()) -> None:  # noqa: B008
        if self._exhausted:
            return
        batch = self._fetch(len(self._rows), self._page)
        if len(batch) < self._page:
            self._exhausted = True
        self._rows.extend(batch)
        matching = [r for r in batch if self._matches(r)]
        if matching:  # appended: the selection and the scroll position stay
            first = len(self._shown)
            self.beginInsertRows(QModelIndex(), first, first + len(matching) - 1)
            self._shown.extend(matching)
            self.endInsertRows()
        if self._exhausted and self._order:
            self._arrange()
        else:
            self.changed.emit()
