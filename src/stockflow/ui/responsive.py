"""Layouts that fit small laptop screens: wrapping toolbars, stacking splitters, dialogs kept on screen."""

from __future__ import annotations

from PySide6.QtCore import QEvent, QObject, QPoint, QRect, QSize, Qt, QTimer
from PySide6.QtGui import QResizeEvent
from PySide6.QtWidgets import (
    QApplication,
    QDialog,
    QHeaderView,
    QLayout,
    QLayoutItem,
    QSplitter,
    QTableView,
    QWidget,
)

STACK_BELOW = 760  # page width, in logical pixels
WIDEST_COLUMN = 400  # a long note is cut here; the user can still drag it wider


class FlowLayout(QLayout):
    """A row that wraps onto the next line instead of widening the window."""

    def __init__(self, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self._items: list[QLayoutItem] = []
        self._glued: list[QWidget] = []  # labels that stay on the line of what follows them
        self.setContentsMargins(0, 0, 0, 0)
        self.setSpacing(6)

    def addLabelled(self, label: QWidget, field: QWidget) -> None:  # noqa: N802
        self._glued.append(label)
        self.addWidget(label)
        self.addWidget(field)

    def addItem(self, item: QLayoutItem) -> None:  # noqa: N802
        self._items.append(item)

    def count(self) -> int:
        return len(self._items)

    def itemAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        return self._items[index] if 0 <= index < len(self._items) else None

    def takeAt(self, index: int) -> QLayoutItem | None:  # noqa: N802
        return self._items.pop(index) if 0 <= index < len(self._items) else None

    def expandingDirections(self) -> Qt.Orientation:  # noqa: N802
        return Qt.Orientation(0)  # a toolbar takes only the height it needs

    def hasHeightForWidth(self) -> bool:  # noqa: N802
        return True

    def heightForWidth(self, width: int) -> int:  # noqa: N802
        return self._arrange(QRect(0, 0, width, 0), move=False)

    def setGeometry(self, rect: QRect) -> None:  # noqa: N802
        super().setGeometry(rect)
        self._arrange(rect, move=True)

    def sizeHint(self) -> QSize:  # noqa: N802
        return self.minimumSize()

    def minimumSize(self) -> QSize:  # noqa: N802
        size = QSize()
        for item in self._items:
            size = size.expandedTo(item.minimumSize())
        return size

    def _arrange(self, rect: QRect, *, move: bool) -> int:
        x, y, line = rect.x(), rect.y(), 0
        for index, item in enumerate(self._items):
            if item.isEmpty():  # a hidden widget takes no room
                continue
            size = item.sizeHint()
            needed = size.width()
            if item.widget() in self._glued and index + 1 < len(self._items):
                needed += self.spacing() + self._items[index + 1].sizeHint().width()
            if x > rect.x() and x + needed > rect.right() + 1:
                x, y, line = rect.x(), y + line + self.spacing(), 0
            if move:
                item.setGeometry(QRect(QPoint(x, y), size))
            x, line = x + size.width() + self.spacing(), max(line, size.height())
        return y + line - rect.y()


class StackingSplitter(QSplitter):
    """Side by side on a wide page, one above the other on a narrow one."""

    def __init__(self) -> None:
        super().__init__()
        self.setMinimumSize(1, 1)  # or the side-by-side width would hold the window open
        self.setChildrenCollapsible(False)

    def resizeEvent(self, event: QResizeEvent) -> None:  # noqa: N802
        wanted = Qt.Orientation.Vertical if event.size().width() < STACK_BELOW else Qt.Orientation.Horizontal
        if wanted != self.orientation():
            self.setOrientation(wanted)
        super().resizeEvent(event)


class ColumnFit(QObject):
    """Widens a table's columns to their heading and text. A column the user has dragged keeps the user's width."""

    def __init__(self, table: QTableView) -> None:
        super().__init__(table)
        self.table = table
        self.dragged: set[int] = set()
        self._fitting = False
        self._timer = QTimer(self)  # one pass for a burst of changes
        self._timer.setSingleShot(True)
        self._timer.timeout.connect(self.fit)
        table.horizontalHeader().sectionResized.connect(self._resized)
        model = table.model()
        for signal in (model.modelReset, model.layoutChanged, model.rowsInserted, model.dataChanged):
            signal.connect(self.later)
        self.later()

    def later(self, *_: object) -> None:
        self._timer.start(0)

    def _resized(self, column: int, _old: int, _new: int) -> None:
        if not self._fitting and QApplication.mouseButtons() & Qt.MouseButton.LeftButton:
            self.dragged.add(column)

    def fit(self) -> None:
        header = self.table.horizontalHeader()
        self._fitting = True
        for column in range(header.count()):
            if column in self.dragged or header.isSectionHidden(column):
                continue
            if header.sectionResizeMode(column) != QHeaderView.ResizeMode.Interactive:
                continue
            wanted = max(header.sectionSizeHint(column), self.table.sizeHintForColumn(column))
            header.resizeSection(column, max(header.defaultSectionSize(), min(wanted, WIDEST_COLUMN)))
        self._fitting = False


class FitToScreen(QObject):
    """Installed on the application: no dialog opens larger than the screen, and table columns fit their text."""

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.Show and isinstance(watched, QDialog):
            fit(watched)
        elif event.type() == QEvent.Type.Show and isinstance(watched, QTableView) and watched.model() is not None:
            found = watched.findChild(ColumnFit)
            if found is None:
                ColumnFit(watched)
            else:
                found.later()
        return False


def fit(window: QWidget) -> None:
    screen = window.screen()
    if screen is None:
        return
    room = screen.availableGeometry().adjusted(8, 32, -8, -8)  # title bar and borders
    size = window.size().boundedTo(room.size())
    if size != window.size():
        window.resize(size)
        window.move(room.topLeft())
