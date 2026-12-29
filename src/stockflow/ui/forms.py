"""Form widgets for the PRD field types: Input, Date, Dropdown, Default, Calc and Linked (also Auto-no.).

A Default field is any field given `default`. Errors show beside the field. `Form.values()` gives typed values:
text, Decimal or None, date, or a dropdown's id.
"""

from __future__ import annotations

from collections.abc import Callable, Mapping, Sequence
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
    QPlainTextEdit,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display, to_decimal
from stockflow.ui import freshness
from stockflow.ui.field_help import ScreenHelp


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

    def narrow(self, width: int) -> None:
        """A short value (a number, a date) does not stretch across the form."""
        self.editor.setMaximumWidth(width)
        row = self.layout()
        assert isinstance(row, QHBoxLayout)
        row.addStretch(1)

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


class LinesField(Field):
    """Several texts, one per line."""

    def __init__(self) -> None:
        super().__init__(QPlainTextEdit())
        self.editor.setMaximumHeight(90)
        self.editor.setTabChangesFocus(True)
        self.editor.textChanged.connect(self.changed.emit)

    def value(self) -> list[str]:
        return [line.strip() for line in self.editor.toPlainText().splitlines() if line.strip()]

    def set_value(self, value: Any) -> None:
        self.editor.setPlainText("\n".join(value or ()))


class ShiftWeaversField(Field):
    """Weavers by shift: {shift code: [employee id]}, one ticked list per shift. `source(value)` gives
    (shift code, shift name, [(id, name)]) and must offer everything in `value`."""

    def __init__(self, source: Callable[[dict[str, list[str]]], list[tuple[str, str, list[tuple[str, str]]]]]) -> None:
        super().__init__(QWidget())
        self._source = source
        self._lists: dict[str, QListWidget] = {}
        QVBoxLayout(self.editor).setContentsMargins(0, 0, 0, 0)
        self.set_value({})

    def value(self) -> dict[str, list[str]]:
        out = {}
        for code, box in self._lists.items():
            items = (box.item(i) for i in range(box.count()))
            ticked = [i.data(Qt.ItemDataRole.UserRole) for i in items if i.checkState() == Qt.CheckState.Checked]
            if ticked:
                out[code] = ticked
        return out

    def labels(self, code: str) -> list[str]:
        box = self._lists[code]
        return [box.item(i).text() for i in range(box.count())]

    def set_value(self, value: Any) -> None:
        chosen: dict[str, list[str]] = value or {}
        layout = self.editor.layout()
        while layout.count():
            widget = layout.takeAt(0).widget()
            widget.hide()
            widget.deleteLater()
        self._lists = {}
        for code, name, people in self._source(chosen):
            box = QListWidget()
            box.setMaximumHeight(80)
            for person_id, person in people:
                item = QListWidgetItem(person)
                item.setData(Qt.ItemDataRole.UserRole, person_id)
                item.setFlags(item.flags() | Qt.ItemFlag.ItemIsUserCheckable)
                ticked = person_id in chosen.get(code, ())
                item.setCheckState(Qt.CheckState.Checked if ticked else Qt.CheckState.Unchecked)
                box.addItem(item)
            box.itemChanged.connect(lambda _: self.changed.emit())
            layout.addWidget(QLabel(name))
            layout.addWidget(box)
            self._lists[code] = box


class DropdownField(Field):
    """Only from the list: (id, label) pairs from a master. Nothing is chosen until the person chooses."""

    def __init__(self, options: list[tuple[str, str]], default: str | None = None) -> None:
        super().__init__(QComboBox())
        self.editor.setSizeAdjustPolicy(QComboBox.SizeAdjustPolicy.AdjustToMinimumContentsLengthWithIcon)
        self.editor.setMinimumContentsLength(12)  # a long name never widens the form
        self.set_options(options)
        self.set_value(default)
        self.editor.currentIndexChanged.connect(lambda _: self.changed.emit())

    def set_options(self, options: list[tuple[str, str]]) -> None:
        self.editor.clear()
        for key, label in options:
            self.editor.addItem(label, key)
        self.editor.setCurrentIndex(-1)
        freshness.mark(self.editor)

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


class LinesText(Field):
    """Read-only text of several lines, wrapped, such as the rates of a quality."""

    def __init__(self) -> None:
        label = QLabel()
        label.setWordWrap(True)
        label.setTextFormat(Qt.TextFormat.PlainText)
        label.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
        super().__init__(label)

    def value(self) -> Any:
        return self.editor.text()

    def set_value(self, value: Any) -> None:
        self.editor.setText(str(value or ""))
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

    def __init__(self, help: ScreenHelp | None = None) -> None:
        super().__init__()
        self._help = help
        self._icons: dict[str, QToolButton] = {}
        self._fields: dict[str, Field] = {}
        self._wanted: dict[str, bool] = {}  # what the screen asked for; a field rule may still hide the row
        self._levels: dict[str, str] = {}
        self._layout = QFormLayout(self)
        self._layout.setRowWrapPolicy(QFormLayout.RowWrapPolicy.WrapLongRows)
        self._groups: list[tuple[QWidget, tuple[str, ...]]] = []  # heading of each group of `arrange`
        self._collapsed: dict[str, QToolButton] = {}  # field -> the button that shows its group

    def add(self, name: str, label: str, field: Field) -> Field:
        self._fields[name] = field
        if self._help:
            box, button = self._help.labelled(name, label, field)
            self._layout.addRow(box, field)
            if button:
                self._icons[name] = button
        else:
            self._layout.addRow(label, field)
        if not isinstance(field, CalcField):
            field.changed.connect(self.recalculate)
        self.recalculate()
        return field

    def arrange(
        self,
        sections: Sequence[tuple[str, Sequence[str]]],
        collapsed: Sequence[tuple[str, str, Sequence[str]]] = (),
    ) -> None:
        """Put the rows under headings. `collapsed` = (title, what its fields are, names): closed until clicked.
        A field not named goes to the end of the last open section. Call once, after every field is added."""
        labels: dict[str, QWidget] = {}
        for name, field in self._fields.items():
            label = self._layout.takeRow(field).labelItem.widget()
            assert label is not None
            labels[name] = label
        named = {name for _, names in sections for name in names} | {n for _, _, names in collapsed for n in names}
        rest = [name for name in self._fields if name not in named]
        for index, (title, names) in enumerate(sections):
            group = [*names, *(rest if index == len(sections) - 1 else ())]
            group = [n for n in group if n in self._fields]
            heading = QLabel(title)
            heading.setObjectName("sectionTitle")
            self._layout.addRow(heading)
            self._groups.append((heading, tuple(group)))
            for name in group:
                self._layout.addRow(labels[name], self._fields[name])
        for title, kind, names in collapsed:
            group = [n for n in names if n in self._fields]
            if not group:
                continue
            toggle = QToolButton()
            toggle.setObjectName("disclosure")
            toggle.setCheckable(True)
            toggle.setToolButtonStyle(Qt.ToolButtonStyle.ToolButtonTextBesideIcon)
            toggle.setArrowType(Qt.ArrowType.RightArrow)
            toggle.setProperty("title", title)
            toggle.setProperty("kind", kind)
            toggle.toggled.connect(lambda _: self._refresh_rows())
            self._layout.addRow(toggle)
            self._groups.append((toggle, tuple(group)))
            for name in group:
                self._collapsed[name] = toggle
                self._layout.addRow(labels[name], self._fields[name])
        self._refresh_rows()

    def mark(self, name: str, text: str, tone: str) -> None:
        """A small marker after the label: tone "required" (red) or "muted"."""
        label = self._layout.labelForField(self._fields[name])
        row = label.layout() if isinstance(label, QWidget) else None
        if not isinstance(row, QHBoxLayout):  # a form without field help has plain labels
            return
        marker = QLabel(text)
        marker.setObjectName(f"marker_{tone}")
        row.insertWidget(1, marker)

    def expand(self, expanded: bool = True) -> None:
        for toggle in dict.fromkeys(self._collapsed.values()):
            toggle.setChecked(expanded)

    def _applicable(self, name: str) -> bool:
        return self._wanted.get(name, True) and self._levels.get(name) != "hidden"

    def _refresh_rows(self) -> None:
        for name, field in self._fields.items():
            toggle = self._collapsed.get(name)
            self._layout.setRowVisible(field, self._applicable(name) and (toggle is None or toggle.isChecked()))
        for heading, names in self._groups:
            count = sum(self._applicable(name) for name in names)
            self._layout.setRowVisible(heading, count > 0)
            if isinstance(heading, QToolButton):
                kind = heading.property("kind")
                filled = sum(self._applicable(n) and self._filled(n) for n in names) if kind.endswith("field") else 0
                heading.setText(
                    f"{heading.property('title')}  ({count} {kind}{'' if count == 1 else 's'}"
                    f"{f', {filled} filled' if filled else ''})"
                )
                heading.setArrowType(Qt.ArrowType.DownArrow if heading.isChecked() else Qt.ArrowType.RightArrow)

    def _filled(self, name: str) -> bool:
        """Something is typed or chosen, so a closed group does not hide it without saying so."""
        value = self._fields[name].value()
        return not (value is None or value is False or (not isinstance(value, int | Decimal) and not value))

    def refresh_headings(self) -> None:
        self._refresh_rows()

    def help_button(self, name: str) -> QToolButton | None:
        return self._icons.get(name)

    def isRowVisible(self, name: str) -> bool:  # noqa: N802
        """The field belongs on this form now, even if its group is closed."""
        if name in self._collapsed:
            return self._applicable(name)
        return self._layout.isRowVisible(self._fields[name])

    def __contains__(self, name: str) -> bool:
        return name in self._fields

    def set_visible(self, name: str, visible: bool) -> None:
        """A field the role never had on this screen is simply not there."""
        if name in self._fields:
            self._wanted[name] = visible
            self._refresh_rows()

    def lock(self, levels: Mapping[str, str]) -> None:
        """Field rules (Part 4 §4.2): "hidden" takes the row, label and all, off the form; "view" shows it locked."""
        self._levels = dict(levels)
        for name, field in self._fields.items():
            field.setEnabled(self._levels.get(name) != "view")
            self.set_visible(name, self._wanted.get(name, True))
        for name, button in self._icons.items():
            assert self._help
            self._help.refresh(name, button, self._fields[name].editor)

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
        if self._collapsed:
            self._refresh_rows()  # the "filled" count on a closed group
        self.changed.emit()

    def show_error(self, error: ValidationError) -> bool:
        """Beside its field. False when no field has that name, so the screen can show it elsewhere."""
        field = self._fields.get(error.field)
        if field:
            field.error.setText(error.message)
            if error.field in self._collapsed:  # never leave an error inside a closed group
                self._collapsed[error.field].setChecked(True)
        return field is not None

    def clear_errors(self) -> None:
        for field in self._fields.values():
            field.error.setText("")
