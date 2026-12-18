"""Read-only grid model used by the list screens."""

from __future__ import annotations

from collections.abc import Callable
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor

from stockflow.domain.money import display

_Index = QModelIndex | QPersistentModelIndex


class RowsModel(QAbstractTableModel):
    """Read-only grid model with Qt's fetch-more pattern; data() stays cheap."""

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
        self._rows: list[Any] = []
        self._exhausted = False

    def row(self, number: int) -> Any:
        return self._rows[number]

    def reload(self) -> None:
        self.beginResetModel()
        self._rows, self._exhausted = [], False
        self.endResetModel()
        if self.canFetchMore():
            self.fetchMore()

    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._rows)

    def columnCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self._cols)

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        value = self._rows[index.row()][self._cols[index.column()][0]]
        if role == Qt.ItemDataRole.DisplayRole:
            if isinstance(value, Decimal):
                return display(value)
            return "" if value is None else str(value)
        if role == Qt.ItemDataRole.BackgroundRole and self._shade is not None:
            colour = self._shade(self._rows[index.row()])
            return QBrush(QColor(colour)) if colour else None
        if role == Qt.ItemDataRole.ForegroundRole and self._shade is not None and self._shade(self._rows[index.row()]):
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
        batch = self._fetch(len(self._rows), self._page)
        if len(batch) < self._page:
            self._exhausted = True
        if batch:
            self.beginInsertRows(QModelIndex(), len(self._rows), len(self._rows) + len(batch) - 1)
            self._rows.extend(batch)
            self.endInsertRows()
