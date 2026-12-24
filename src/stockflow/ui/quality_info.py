"""The Quality Info panel (PRD Part 12 §8.2, BR-83): the recipe shown beside a form once its quality is known."""

from __future__ import annotations

import sqlite3

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QFormLayout, QGroupBox, QLabel, QWidget

from stockflow.domain.session import Session
from stockflow.services.quality_info import quality_info
from stockflow.ui.field_help import ScreenHelp


class QualityInfo(QGroupBox):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__("Quality Info")
        self.conn, self.session = conn, session
        self.help = ScreenHelp(conn, session, "quality")
        self.quality_id: str | None = None
        self.values: dict[str, QLabel] = {}  # by field name
        self._layout = QFormLayout(self)
        self.setMinimumWidth(240)
        self.hide()

    def show_quality(self, quality_id: str | None) -> None:
        if quality_id == self.quality_id:
            return
        self.quality_id = quality_id
        while self._layout.rowCount():
            self._layout.removeRow(0)
        self.values = {}
        rows = quality_info(self.conn, self.session, quality_id) if quality_id else []
        for name, label, text in rows:
            value = QLabel(text)
            value.setWordWrap(True)
            value.setTextInteractionFlags(Qt.TextInteractionFlag.TextSelectableByMouse)
            self.values[name] = value
            title: QWidget = self.help.labelled(name, label, value)[0] if name else QLabel(label)
            self._layout.addRow(title, value)
        self.setVisible(bool(rows))

    def refresh(self) -> None:
        """Stock and rates may have changed since the panel was filled."""
        chosen, self.quality_id = self.quality_id, None
        self.show_quality(chosen)
