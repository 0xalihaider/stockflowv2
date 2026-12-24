"""The left menu: module headings (capitals, chevron, divider) above indented sub-menus.

The item texts stay the menu labels; only the painting differs.
"""

from __future__ import annotations

from PySide6.QtCore import QModelIndex, QPersistentModelIndex, QSize, Qt
from PySide6.QtGui import QColor, QFont, QPainter
from PySide6.QtWidgets import QStyledItemDelegate, QStyleOptionViewItem, QTreeWidget, QTreeWidgetItem

from stockflow.ui import theme

_Index = QModelIndex | QPersistentModelIndex


class _NavDelegate(QStyledItemDelegate):
    def __init__(self, tree: QTreeWidget) -> None:
        super().__init__(tree)
        self.tree = tree

    def initStyleOption(self, option: QStyleOptionViewItem, index: _Index) -> None:  # noqa: N802
        super().initStyleOption(option, index)
        if index.parent().isValid():
            return
        option.font.setWeight(QFont.Weight.Bold)
        if index.model().hasChildren(index):
            option.text = option.text.upper()
            option.font.setPointSizeF(option.font.pointSizeF() * 0.85)
            option.palette.setColor(option.palette.ColorRole.Text, QColor(theme.TEXT))

    def sizeHint(self, option: QStyleOptionViewItem, index: _Index) -> QSize:  # noqa: N802
        size = super().sizeHint(option, index)
        size.setHeight(30 if index.parent().isValid() else 38)
        return size

    def paint(self, painter: QPainter, option: QStyleOptionViewItem, index: _Index) -> None:
        super().paint(painter, option, index)
        if index.parent().isValid() or not index.model().hasChildren(index):
            return
        painter.save()
        if index.row():
            painter.setPen(QColor(theme.BORDER))
            painter.drawLine(option.rect.topLeft(), option.rect.topRight())
        painter.setPen(QColor(theme.MUTED))
        mark = "▾" if self.tree.isExpanded(index) else "▸"
        painter.drawText(
            option.rect.adjusted(0, 0, -10, 0), Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, mark
        )
        painter.restore()


def nav_tree() -> QTreeWidget:
    tree = QTreeWidget()
    tree.setObjectName("nav")
    tree.setHeaderHidden(True)
    tree.setRootIsDecorated(False)
    tree.setIndentation(14)
    tree.setExpandsOnDoubleClick(False)
    tree.setMinimumWidth(220)
    tree.setMaximumWidth(300)
    tree.setItemDelegate(_NavDelegate(tree))
    tree.itemClicked.connect(_toggle)
    return tree


def _toggle(item: QTreeWidgetItem, _column: int) -> None:
    if item.childCount():
        item.setExpanded(not item.isExpanded())
