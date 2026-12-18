"""Form widgets for the PRD field types: Input, Date, Dropdown, Default, Calc and Linked (also Auto-no.).

A Default field is any field given `default`. Errors show beside the field. `Form.values()` gives typed values:
text, Decimal or None, date, or a dropdown's id.
"""

from __future__ import annotations

from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QDate, Qt, Signal
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDateEdit,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QListWidget,
    QListWidgetItem,
    QWidget,
)

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display, to_decimal


class Field(QWidget):
    changed = Signal()

    def __init__(self, editor: QWidget) -> None:
        super().__init__()
        self.editor: Any = editor
        self.error = QLabel()
        self.error.setStyleSheet("color: #b00020")
        layout = QHBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(editor, 1)
        layout.addWidget(self.error)

    def value(self) -> Any:
        raise NotImplementedError

    def set_value(self, value: Any) -> None:
        raise NotImplementedError


class TextField(Field):  # Input
    def __init__(self, default: str = "") -> None:
        super().__init__(QLineEdit(default))
        self.editor.textChanged.connect(lambda _: self.changed.emit())

    def value(self) -> str:
        return str(self.editor.text()).strip()

    def set_value(self, value: Any) -> None:
        self.editor.setText("" if value is None else str(value))


class NumberField(TextField):
    """An exact number. Text that is not one is shown as an error and has no value."""

    def __init__(self, default: str = "") -> None:
        super().__init__(default)
        self.editor.textChanged.connect(lambda _: self._check())

    def value(self) -> Decimal | None:  # type: ignore[override]
        try:
            return to_decimal(self.editor.text()) if super().value() else None
        except ValidationError:
            return None

    @property
    def invalid(self) -> bool:
        """Something is typed that is not a number: a screen must not save it as blank."""
        return bool(str(self.editor.text()).strip()) and self.value() is None

    def _check(self) -> None:
        self.error.setText("enter a number" if self.invalid else "")
        self.changed.emit()


class DateField(Field):
    def __init__(self, default: date | None = None) -> None:
        super().__init__(QDateEdit())
        self.editor.setCalendarPopup(True)
        self.editor.setDisplayFormat("dd-MM-yyyy")
        self.set_value(default or date.today())
        self.editor.dateChanged.connect(lambda _: self.changed.emit())

    def value(self) -> date:
        return self.editor.date().toPython()

    def set_value(self, value: date) -> None:
        self.editor.setDate(QDate(value.year, value.month, value.day))


class OptionalDateField(DateField):
    """A date that may be left blank."""

    _BLANK = QDate(1900, 1, 1)

    def __init__(self) -> None:
        super().__init__()
        self.editor.setMinimumDate(self._BLANK)
        self.editor.setSpecialValueText(" ")
        self.set_value(None)

    def value(self) -> date | None:  # type: ignore[override]
        return None if self.editor.date() == self._BLANK else super().value()

    def set_value(self, value: date | None) -> None:
        if value is None:
            self.editor.setDate(self._BLANK)
        else:
            super().set_value(value)


class CheckField(Field):
    def __init__(self, default: bool = False) -> None:
        super().__init__(QCheckBox())
        self.editor.setChecked(default)
        self.editor.toggled.connect(lambda _: self.changed.emit())

    def value(self) -> bool:
        return bool(self.editor.isChecked())

    def set_value(self, value: Any) -> None:
        self.editor.setChecked(bool(value))


class MultiField(Field):
    """Any number of the listed values, ticked."""

    def __init__(self, options: list[str]) -> None:
        super().__init__(QListWidget())
        for text in options:
            item = QListWidgetItem(text)
            item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
            item.setCheckState(Qt.CheckState.Unchecked)
            self.editor.addItem(item)
        self.editor.setMaximumHeight(130)
        self.editor.itemChanged.connect(lambda _: self.changed.emit())

    def _items(self) -> list[QListWidgetItem]:
        return [self.editor.item(i) for i in range(self.editor.count())]

    def value(self) -> list[str]:
        return [i.text() for i in self._items() if i.checkState() == Qt.CheckState.Checked]

    def set_value(self, value: Any) -> None:
        for item in self._items():
            item.setCheckState(Qt.CheckState.Checked if item.text() in (value or ()) else Qt.CheckState.Unchecked)


class DropdownField(Field):
    """Only from the list: (id, label) pairs from a master. Nothing is chosen until the person chooses."""

    def __init__(self, options: list[tuple[str, str]], default: str | None = None) -> None:
        super().__init__(QComboBox())
        self.set_options(options)
        self.set_value(default)
        self.editor.currentIndexChanged.connect(lambda _: self.changed.emit())

    def set_options(self, options: list[tuple[str, str]]) -> None:
        self.editor.clear()
        for key, label in options:
            self.editor.addItem(label, key)
        self.editor.setCurrentIndex(-1)

    def value(self) -> str | None:
        return self.editor.currentData()

    def set_value(self, value: str | None) -> None:
        self.editor.setCurrentIndex(-1 if value is None else self.editor.findData(value))


class LinkedField(Field):
    """Copied from a record picked earlier, or the Auto-no. The person cannot type in it."""

    def __init__(self) -> None:
        super().__init__(QLineEdit())
        self.editor.setReadOnly(True)
        self._value: Any = ""

    def value(self) -> Any:
        return self._value

    def set_value(self, value: Any) -> None:
        self._value = value
        self.editor.setText(display(value) if isinstance(value, Decimal) else str(value if value is not None else ""))
        self.changed.emit()


class CalcField(LinkedField):
    """`calc` gets the other values; return None while an input is missing."""

    def __init__(self, calc: Callable[[dict[str, Any]], Any], places: int = 2) -> None:
        super().__init__()
        self.calc, self.places = calc, places
        self._value = None

    def set_value(self, value: Any) -> None:
        super().set_value(value)
        if isinstance(value, Decimal):
            self.editor.setText(display(value, self.places))


class Form(QWidget):
    changed = Signal()

    def __init__(self) -> None:
        super().__init__()
        self._fields: dict[str, Field] = {}
        self._layout = QFormLayout(self)

    def add(self, name: str, label: str, field: Field) -> Field:
        self._fields[name] = field
        self._layout.addRow(label, field)
        if not isinstance(field, CalcField):
            field.changed.connect(self.recalculate)
        self.recalculate()
        return field

    def isRowVisible(self, name: str) -> bool:  # noqa: N802
        return self._layout.isRowVisible(self._fields[name])

    def set_visible(self, name: str, visible: bool) -> None:
        self._layout.setRowVisible(self._fields[name], visible)

    def field(self, name: str) -> Field:
        return self._fields[name]

    def values(self) -> dict[str, Any]:
        return {name: field.value() for name, field in self._fields.items()}

    def recalculate(self) -> None:
        """Calc fields in the order added, so one may use an earlier one. Also call when a line grid changes."""
        for field in self._fields.values():
            if isinstance(field, CalcField):
                try:
                    field.set_value(field.calc(self.values()))
                except KeyError, ValidationError:  # an input it needs is not added yet, or is not usable
                    field.set_value(None)
        self.changed.emit()

    def show_error(self, error: ValidationError) -> bool:
        """Beside its field. False when no field has that name, so the screen can show it elsewhere."""
        field = self._fields.get(error.field)
        if field:
            field.error.setText(error.message)
        return field is not None

    def clear_errors(self) -> None:
        for field in self._fields.values():
            field.error.setText("")
