"""The ⓘ icon, F1 and the help pop-up for every shared widget (PRD Part 4 §4.4; BR-18).

`ScreenHelp(conn, session, screen)` answers for one screen; a name is a field of it, or a full `screen.field` key.
A name that is not a registered field has no help, and neither has a field hidden from this user (PERM-13): no icon,
no tooltip, no pop-up. The texts are read when asked, so an Owner's edit shows at once.
"""

from __future__ import annotations

import re
import sqlite3
from collections.abc import Callable, Sequence
from typing import Any

from PySide6.QtCore import QEvent, QObject, QSize, Qt
from PySide6.QtGui import (
    QColor,
    QFont,
    QFontDatabase,
    QIcon,
    QKeyEvent,
    QMouseEvent,
    QPainter,
    QPixmap,
)
from PySide6.QtWidgets import (
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QStyleOptionHeader,
    QTableView,
    QTableWidget,
    QToolButton,
    QToolTip,
    QVBoxLayout,
    QWidget,
)

from stockflow import branding
from stockflow.domain.fields import FIELDS
from stockflow.domain.session import Session
from stockflow.domain.urdu_labels import localized
from stockflow.services.field_help_service import HelpEntry, help_for

ICON = "ⓘ"
_MISSING = {"english": "No help text yet.", "urdu": "ابھی مدد دستیاب نہیں"}


def help_order(session: Session) -> tuple[str, ...]:
    """Which language comes first in the pop-up: the user's choice (§4.4 rule 3)."""
    return ("urdu", "english") if session.help_order == "ur_first" else ("english", "urdu")


def first_sentence(text: str) -> str:
    """For the tooltip (§4.4 rule 6). "e.g. 40" does not end a sentence: the next one starts with a capital."""
    return re.split(r"(?<=[.!?])\s+(?=[A-Z])", text.strip(), maxsplit=1)[0]


def urdu_font() -> QFont:
    """An installed Nastaliq font; else the application's font, which Qt falls back from on its own."""
    font = QFont()
    nastaliq = sorted((f for f in QFontDatabase.families() if "nastaliq" in f.lower()), key=len)
    if nastaliq:
        font.setFamilies([nastaliq[0]])
    font.setPointSize(13)
    return font


class HelpPopup(QDialog):
    def __init__(
        self, label: str, entry: HelpEntry, order: Sequence[str], parent: QWidget, *, urdu: bool = True
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle(label)
        self.title = QLabel(f"{ICON} {label}")
        self.title.setStyleSheet("font-weight: bold")
        self.english = self._text(entry.english or _MISSING["english"])
        self.english.setLayoutDirection(Qt.LayoutDirection.LeftToRight)
        self.urdu = self._text(entry.urdu or _MISSING["urdu"])
        self.urdu.setLayoutDirection(Qt.LayoutDirection.RightToLeft)
        self.urdu.setAlignment(Qt.AlignmentFlag.AlignLeading | Qt.AlignmentFlag.AlignTop)  # leading = right here
        self.urdu.setFont(urdu_font())
        self.example = self._text(f"Example: {entry.example}" if entry.example else "")
        self.used_in = self._text(f"Used in: {entry.used_in}" if entry.used_in else "")
        can = "calculated" if entry.type == "Calc" else "you can edit" if entry.editable else "you can view only"
        self.footer = self._text(f"Formula: {entry.formula or '—'} · Type: {entry.type or '—'} · Who can edit: {can}")
        layout = QVBoxLayout(self)
        layout.addWidget(self.title)
        self.urdu.setVisible(urdu)
        for language in order:
            layout.addWidget(getattr(self, language))
        for extra in (self.example, self.used_in, self.footer):
            layout.addWidget(extra)
            extra.setVisible(bool(extra.text()))
        self.setMinimumWidth(420)

    def _text(self, text: str) -> QLabel:
        label = QLabel(text)
        label.setTextFormat(Qt.TextFormat.PlainText)  # help is typed by the Owner: never markup
        label.setWordWrap(True)
        return label


class _F1(QObject):
    """F1 on the widget, or passed up from the editor inside it."""

    def __init__(self, parent: QWidget, pressed: Callable[[], object]) -> None:
        super().__init__(parent)
        self.pressed = pressed
        parent.installEventFilter(self)

    def eventFilter(self, watched: QObject, event: QEvent) -> bool:  # noqa: N802
        if isinstance(event, QKeyEvent) and event.type() == QEvent.Type.KeyPress and event.key() == Qt.Key.Key_F1:
            return self.pressed() is not None
        return False


class ScreenHelp:
    def __init__(self, conn: sqlite3.Connection, session: Session, screen: str = "") -> None:
        self.conn, self.session, self.screen = conn, session, screen

    def key(self, name: str) -> str:
        return name if "." in name else f"{self.screen}.{name}"

    def label(self, name: str, english: str) -> str:
        """The field's label in this user's language."""
        return localized(self.key(name), english, self.session.label_language)

    def entry(self, name: str) -> HelpEntry | None:
        key = self.key(name)
        return help_for(self.conn, self.session, key) if key in FIELDS else None

    def tooltip(self, name: str) -> str:
        entry = self.entry(name)
        return first_sentence(entry.english) if entry else ""

    def show(self, owner: QWidget, name: str, label: str) -> HelpPopup | None:
        """Open the pop-up (not modal). It is kept as `help_popup` on the owner's window, one at a time."""
        entry = self.entry(name)
        if entry is None:
            return None
        window: Any = owner.window()
        previous = getattr(window, "help_popup", None)
        if isinstance(previous, HelpPopup):
            previous.close()
        # public/branding.json can hide Urdu for English users; a user set to Urdu or Both always gets it
        urdu = branding.current.help_urdu or self.session.label_language != "en"
        popup = HelpPopup(self.label(name, label), entry, help_order(self.session), window, urdu=urdu)
        window.help_popup = popup
        popup.show()
        return popup

    def attach(self, widget: QWidget, name: str, label: str) -> None:
        """F1 while in `widget` opens this field's help."""
        if self.key(name) in FIELDS:
            _F1(widget, lambda: self.show(widget, name, label))

    def button(self, name: str, label: str) -> QToolButton | None:
        """The ⓘ to put beside a label. None for a name that is not a field. `refresh` shows or hides it."""
        if self.key(name) not in FIELDS:
            return None
        button = QToolButton()
        button.setText(ICON)
        button.setAutoRaise(True)
        button.setFocusPolicy(Qt.FocusPolicy.NoFocus)  # Tab goes from field to field, not to icons
        button.setAccessibleName(f"Help: {label}")
        button.clicked.connect(lambda: self.show(button, name, label))
        return button

    def refresh(self, name: str, button: QToolButton, *tipped: QWidget) -> None:
        """Follow the field rules as they stand now."""
        entry = self.entry(name)
        button.setVisible(entry is not None)
        tip = first_sentence(entry.english) if entry else ""
        for widget in (button, *tipped):
            widget.setToolTip(tip)

    def labelled(self, name: str, label: str, widget: QWidget) -> tuple[QWidget, QToolButton | None]:
        """`label` with its ⓘ for the widget, F1 and tooltip wired. Returns (label widget, icon)."""
        box = QWidget()
        row = QHBoxLayout(box)
        row.setContentsMargins(0, 0, 0, 0)
        row.setSpacing(2)
        text = QLabel(self.label(name, label))
        row.addWidget(text)
        button = self.button(name, label)
        if button:
            row.addWidget(button)
            self.attach(widget, name, label)
            self.refresh(name, button, text, getattr(widget, "editor", widget))
        row.addStretch(1)
        return box, button


def _icon() -> QIcon:
    picture = QPixmap(16, 16)
    picture.fill(QColor(0, 0, 0, 0))
    painter = QPainter(picture)
    painter.setPen(QColor("#1565c0"))
    painter.drawText(picture.rect(), Qt.AlignmentFlag.AlignCenter, ICON)
    painter.end()
    return QIcon(picture)


class HelpHeader(QHeaderView):
    """A table's column header with the ⓘ. `names` follow the model's columns; a click on a heading with help, or F1
    in the table (the current column), opens it. In a sortable list (`on_sort`) a click sorts, except on the ⓘ."""

    _ROOM = 16

    def __init__(self, table: QTableView, help: ScreenHelp, names: Sequence[str]) -> None:
        super().__init__(Qt.Orientation.Horizontal, table)
        self.help, self.names, self.table = help, list(names), table
        self._shown: frozenset[int] = frozenset()
        old = table.horizontalHeader()  # replaced: keep its sizing
        stretch, width = old.stretchLastSection(), old.defaultSectionSize()
        table.setHorizontalHeader(self)
        self.setStretchLastSection(stretch)
        self.setDefaultSectionSize(width)
        self.setSectionsClickable(True)
        self.setHighlightSections(True)
        self.on_sort: Callable[[int], object] | None = None  # set by a ListView: then only the ⓘ opens the help
        self._pressed_x: float | None = None
        self.sectionClicked.connect(self._section_clicked)
        _F1(table, lambda: self.open(table.currentIndex().column()))
        self.refresh()

    def refresh(self) -> None:
        self._shown = frozenset(n for n, name in enumerate(self.names) if self.help.entry(name))
        self.viewport().update()

    def mousePressEvent(self, event: QMouseEvent) -> None:  # noqa: N802
        self._pressed_x = event.position().x()
        super().mousePressEvent(event)

    def _section_clicked(self, section: int) -> None:
        x, self._pressed_x = self._pressed_x, None
        if self.on_sort is None:
            self.open(section)
            return
        icon_from = self.sectionViewportPosition(section) + self.sectionSize(section) - self._ROOM - 4
        if x is not None and section in self._shown and x >= icon_from:
            self.open(section)
        else:
            self.on_sort(section)

    def has_help(self, section: int) -> bool:
        return section in self._shown

    def tooltip(self, section: int) -> str:
        return self.help.tooltip(self.names[section]) if section in self._shown else ""

    def open(self, section: int) -> HelpPopup | None:
        if section not in self._shown:
            return None
        label = self.table.model().headerData(section, Qt.Orientation.Horizontal)
        return self.help.show(self.table, self.names[section], str(label))

    def initStyleOptionForIndex(self, option: QStyleOptionHeader, logicalIndex: int) -> None:  # noqa: N802, N803
        super().initStyleOptionForIndex(option, logicalIndex)
        if 0 <= logicalIndex < len(self.names):
            option.text = self.help.label(self.names[logicalIndex], option.text)  # type: ignore[attr-defined]

    def paintSection(self, painter: QPainter, rect: Any, logical: int) -> None:  # noqa: N802
        painter.save()
        super().paintSection(painter, rect, logical)
        painter.restore()
        if logical in self._shown:
            right = rect.adjusted(0, 0, -2, 0)
            painter.drawText(right, Qt.AlignmentFlag.AlignRight | Qt.AlignmentFlag.AlignVCenter, ICON)

    def sectionSizeFromContents(self, logical: int) -> QSize:  # noqa: N802
        size = super().sectionSizeFromContents(logical)
        return QSize(size.width() + self._ROOM, size.height())

    def viewportEvent(self, event: QEvent) -> bool:  # noqa: N802
        if event.type() == QEvent.Type.ToolTip:
            pos = event.pos()  # type: ignore[attr-defined]
            section = self.logicalIndexAt(pos)
            if section >= 0:
                QToolTip.showText(event.globalPos(), self.tooltip(section), self)  # type: ignore[attr-defined]
                return True
        return super().viewportEvent(event)


def row_help(grid: QTableWidget, help: ScreenHelp, names: Sequence[str]) -> None:
    """The ⓘ on the first cell of each row of a Field/Value table; a click on that cell, or F1 on the row."""
    icon = _icon()

    def show(row: int) -> HelpPopup | None:
        if not 0 <= row < len(names):
            return None
        cell = grid.item(row, 0)
        return help.show(grid, names[row], cell.text()) if cell else None

    for row, name in enumerate(names):
        entry = help.entry(name)
        item = grid.item(row, 0)
        if item:
            item.setText(help.label(name, item.text()))
        if entry and item:
            item.setIcon(icon)
            item.setToolTip(first_sentence(entry.english))
    grid.cellClicked.connect(lambda row, column: show(row) if column == 0 else None)
    _F1(grid, lambda: show(grid.currentRow()))
