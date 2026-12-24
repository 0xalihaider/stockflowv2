"""Row look for the list tables: alternating colours, roomier rows and a whole-row hover.

Only the two rows that change are repainted.
"""

from __future__ import annotations

from PySide6.QtCore import QEvent, QModelIndex, QObject, QPersistentModelIndex, Qt
from PySide6.QtGui import QBrush, QColor
from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QTableView

from stockflow.ui import theme

_ROW, _COLUMN = 32, 140


class _RowHover(QStyledItemDelegate):
    def __init__(self, table: QTableView) -> None:
        super().__init__(table)
        self.table, self.row = table, -1
        table.setMouseTracking(True)
        table.entered.connect(lambda index: self._move(index.row()))
        table.viewport().installEventFilter(self)

    def _move(self, row: int) -> None:
        if row == self.row:
            return
        old, self.row = self.row, row
        view = self.table.viewport()
        for n in (old, row):
            if n >= 0:
                view.update(0, self.table.rowViewportPosition(n), view.width(), self.table.rowHeight(n))

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Leave:
            self._move(-1)
        return False

    def initStyleOption(  # noqa: N802
        self, option: QStyleOptionViewItem, index: QModelIndex | QPersistentModelIndex
    ) -> None:
        super().initStyleOption(option, index)
        # a colour the model gives the row (option.backgroundBrush) wins over the hover
        if index.row() == self.row and option.backgroundBrush.style() == Qt.BrushStyle.NoBrush:
            option.backgroundBrush = QBrush(QColor(theme.HOVER))


def polish_table(table: QTableView) -> None:
    table.setAlternatingRowColors(True)
    table.setShowGrid(False)
    table.verticalHeader().setDefaultSectionSize(_ROW)
    table.verticalHeader().hide()  # row numbers are not data
    table.horizontalHeader().setDefaultSectionSize(_COLUMN)
    table.setItemDelegate(_RowHover(table))
