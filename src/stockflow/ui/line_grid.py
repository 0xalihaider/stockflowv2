"""The lines of a document: editable model/view grid with calculated columns and totals."""

from __future__ import annotations

from collections.abc import Callable, Mapping
from dataclasses import dataclass, field
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QAbstractItemModel, QAbstractTableModel, QModelIndex, QPersistentModelIndex, Qt, Signal
from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QAbstractItemView,
    QComboBox,
    QHBoxLayout,
    QLabel,
    QPushButton,
    QStyledItemDelegate,
    QStyleOptionViewItem,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display, to_decimal
from stockflow.ui import freshness
from stockflow.ui.field_help import HelpHeader, ScreenHelp

_Index = QModelIndex | QPersistentModelIndex


@dataclass(frozen=True)
class Column:
    name: str
    label: str
    kind: str = "text"  # text, number, dropdown, calc, linked, linked_text
    options: list[tuple[str, str]] = field(default_factory=list)
    calc: Callable[[dict[str, Any]], Any] | None = None
    total: bool = False
    source: str = ""  # typing here records the column's name under this row key
    row_options: Callable[[dict[str, Any]], list[tuple[str, str]]] | None = None  # a dropdown that differs by row
    default: str | None = None  # what a new line starts with
    exact: bool = False  # never round what is shown (a weight typed in tonnes has more than 2 decimals)


class LineModel(QAbstractTableModel):
    totals_changed = Signal()

    def __init__(self, columns: list[Column]) -> None:
        super().__init__()
        self.columns = columns
        self.rows: list[dict[str, Any]] = []
        self.locked: frozenset[str] = frozenset()  # columns a field rule makes View only
        # column name -> whether an empty cell of this row is required (shown in the cell; the service enforces it)
        self.needed: dict[str, Callable[[dict[str, Any]], bool]] = {}

    def add_line(self, values: dict[str, Any] | None = None) -> None:
        row = {c.name: c.default for c in self.columns} | (values or {})
        self.beginInsertRows(QModelIndex(), len(self.rows), len(self.rows))
        self.rows.append(row)
        self._calculate(row)
        self.endInsertRows()
        self.totals_changed.emit()

    def remove_line(self, number: int) -> None:
        self.beginRemoveRows(QModelIndex(), number, number)
        del self.rows[number]
        self.endRemoveRows()
        self.totals_changed.emit()

    def set_linked(self, number: int, name: str, value: Any) -> None:
        """A value the service worked out; does not count as typing."""
        self.rows[number][name] = value
        column = [c.name for c in self.columns].index(name)
        self.dataChanged.emit(self.index(number, column), self.index(number, column))

    def clear(self) -> None:
        self.beginResetModel()
        self.rows.clear()
        self.endResetModel()
        self.totals_changed.emit()

    def total(self, name: str) -> Decimal:
        return sum((row[name] for row in self.rows if row[name] is not None), Decimal(0))

    def _calculate(self, row: dict[str, Any]) -> None:
        for column in self.columns:
            if column.calc is not None:
                row[column.name] = column.calc(row)

    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self.rows)

    def columnCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self.columns)

    def headerData(self, section: int, orientation: Qt.Orientation, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if role == Qt.ItemDataRole.DisplayRole and orientation == Qt.Orientation.Horizontal:
            return self.columns[section].label
        return None

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        column = self.columns[index.column()]
        value = self.rows[index.row()][column.name]
        if role == Qt.ItemDataRole.EditRole:
            return "" if value is None else str(value)
        if value is None and (check := self.needed.get(column.name)) and check(self.rows[index.row()]):
            if role == Qt.ItemDataRole.DisplayRole:
                return "Required *"
            if role == Qt.ItemDataRole.BackgroundRole:
                return QColor(220, 60, 60, 45)
            if role == Qt.ItemDataRole.ToolTipRole:
                return f"{column.label} is required for this line"
        if role == Qt.ItemDataRole.DisplayRole:
            if isinstance(value, Decimal):
                if column.exact and value != value.quantize(Decimal("0.01")):
                    return f"{value:,f}"
                return display(value)
            return dict(column.options).get(value, "" if value is None else str(value))
        return None

    def flags(self, index: _Index) -> Qt.ItemFlag:
        flags = super().flags(index)
        column = self.columns[index.column()] if index.isValid() else None
        if column and column.name not in self.locked and column.kind in ("text", "number", "dropdown"):
            flags |= Qt.ItemFlag.ItemIsEditable
        return flags

    def setData(self, index: _Index, value: Any, role: int = Qt.ItemDataRole.EditRole) -> bool:
        if role != Qt.ItemDataRole.EditRole or not self.flags(index) & Qt.ItemFlag.ItemIsEditable:
            return False
        column, row = self.columns[index.column()], self.rows[index.row()]
        text = "" if value is None else str(value).strip()
        if column.kind == "number" and text:
            try:
                row[column.name] = to_decimal(text)
            except ValidationError:
                return False  # the cell keeps what it had
        elif (
            column.kind == "dropdown"
            and text
            and text not in dict(column.row_options(row) if column.row_options else column.options)
        ):
            return False
        else:
            row[column.name] = text or None
        if column.source:
            row[column.source] = column.name
        self._calculate(row)
        self.dataChanged.emit(self.index(index.row(), 0), self.index(index.row(), len(self.columns) - 1))
        self.totals_changed.emit()
        return True


class _Choices(QStyledItemDelegate):
    def __init__(self, column: Column, model: LineModel, parent: QWidget) -> None:
        super().__init__(parent)
        self.column, self.model = column, model
        self.options = column.options

    def createEditor(self, parent: QWidget, option: QStyleOptionViewItem, index: _Index) -> QWidget:
        box = QComboBox(parent)
        narrow = self.column.row_options
        for key, label in narrow(self.model.rows[index.row()]) if narrow else self.options:
            box.addItem(label, key)
        freshness.mark(box)
        return box

    def setEditorData(self, editor: QWidget, index: _Index) -> None:
        assert isinstance(editor, QComboBox)
        editor.setCurrentIndex(editor.findData(index.data(Qt.ItemDataRole.EditRole)))

    def setModelData(self, editor: QWidget, model: QAbstractItemModel, index: _Index) -> None:
        assert isinstance(editor, QComboBox)
        model.setData(index, editor.currentData())


class LineGrid(QWidget):
    def __init__(self, columns: list[Column]) -> None:
        super().__init__()
        self.model = LineModel(columns)
        self.view = QTableView()
        self.view.setModel(self.model)
        triggers = QAbstractItemView.EditTrigger  # typing a figure starts the edit: no mouse, no F2
        self.view.setEditTriggers(triggers.AnyKeyPressed | triggers.EditKeyPressed | triggers.DoubleClicked)
        self.view.horizontalHeader().setStretchLastSection(True)
        for number, column in enumerate(columns):
            if column.kind == "dropdown":
                self.view.setItemDelegateForColumn(number, _Choices(column, self.model, self.view))
        self.totals = QLabel()
        self.totals.setWordWrap(True)  # many totals must not push the form off a laptop screen
        add, remove = QPushButton("Add line"), QPushButton("Remove line")
        add.clicked.connect(lambda: self.add_line())
        remove.clicked.connect(lambda: self.remove_line(self.view.currentIndex().row()))
        bar = QHBoxLayout()
        bar.addWidget(add)
        bar.addWidget(remove)
        bar.addStretch(1)
        layout = QVBoxLayout(self)
        layout.addWidget(self.view)
        layout.addWidget(self.totals)
        layout.addLayout(bar)
        self._hidden: frozenset[str] = frozenset()
        self._header: HelpHeader | None = None
        self.model.totals_changed.connect(self._show_totals)

    def lock(self, levels: Mapping[str, str]) -> None:
        """Field rules (Part 4 §4.2): a hidden column is not shown or totalled; a View only one cannot be typed."""
        self._hidden = frozenset(n for n, level in levels.items() if level == "hidden")
        self.model.locked = frozenset(n for n, level in levels.items() if level == "view")
        for number, column in enumerate(self.model.columns):
            self.view.setColumnHidden(number, column.name in self._hidden)
        if self._header:
            self._header.refresh()
        self._show_totals()

    def set_help(self, help: ScreenHelp) -> None:
        """The ⓘ on the column headers."""
        self._header = HelpHeader(self.view, help, [c.name for c in self.model.columns])

    def add_line(self, values: dict[str, Any] | None = None) -> None:
        self.model.add_line(values)

    def remove_line(self, number: int) -> None:
        if 0 <= number < self.model.rowCount():
            self.model.remove_line(number)

    def lines(self) -> list[dict[str, Any]]:
        return [dict(row) for row in self.model.rows]

    def total(self, name: str) -> Decimal:
        return self.model.total(name)

    def refresh_totals(self) -> None:
        """After calculated cells are set: that does not count as typing, so no signal is sent."""
        self._show_totals()

    def _show_totals(self) -> None:
        self.totals.setText(
            "   ".join(
                f"{c.label}: {display(self.total(c.name))}"
                for c in self.model.columns
                if c.total and c.name not in self._hidden
            )
        )
