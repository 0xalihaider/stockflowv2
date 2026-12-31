"""Yarn Stock > Minimum Bags (client, 30 Dec 2026): the alerts, and for the Owner the limits behind them."""

from __future__ import annotations

import sqlite3

from PySide6.QtGui import QColor
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QHBoxLayout,
    QHeaderView,
    QLabel,
    QPushButton,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services import min_stock
from stockflow.services.masters import list_options

COLUMNS = ("Yarn Type", "Current Bags", "Minimum Bags", "Shortage", "Status")
_SHADE = {min_stock.BELOW: "#ffcdd2", min_stock.AT: "#ffe0b2", min_stock.HEALTHY: "#c8e6c9"}
_MARK = {min_stock.BELOW: "\u26a0 ", min_stock.AT: "! ", min_stock.HEALTHY: ""}


class MinStockDialog(QDialog):
    def __init__(self, conn: sqlite3.Connection, session: Session, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.conn, self.session = conn, session
        self.setWindowTitle("Minimum Bag Stock")
        self.resize(720, 460)
        layout = QVBoxLayout(self)
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout.addWidget(self.message)
        self.table = QTableWidget(0, len(COLUMNS))
        self.table.setHorizontalHeaderLabels(list(COLUMNS))
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.setSelectionBehavior(QTableWidget.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        self.table.itemSelectionChanged.connect(self._picked)
        layout.addWidget(self.table)
        self.editor = QWidget()
        row = QHBoxLayout(self.editor)
        row.setContentsMargins(0, 0, 0, 0)
        self.yarn_type = QComboBox()
        self.bags = QSpinBox()
        self.bags.setRange(0, 1_000_000)
        self.save_btn = QPushButton("Save limit")
        self.save_btn.clicked.connect(lambda: self._set(self.bags.value()))
        self.remove_btn = QPushButton("Remove limit")
        self.remove_btn.clicked.connect(lambda: self._set(None))
        for item in (QLabel("Yarn Type"), self.yarn_type, QLabel("Minimum bags"), self.bags, self.save_btn,
                     self.remove_btn):  # fmt: skip
            row.addWidget(item)
        row.addStretch(1)
        layout.addWidget(self.editor)
        self.editor.setVisible(session.role == "owner")  # the service and the server refuse others too
        self.codes: list[str] = []
        self.reload()

    def reload(self) -> None:
        chosen = self.yarn_type.currentData()
        self.yarn_type.clear()
        for code, name in list_options(self.conn, "yarn_type"):
            self.yarn_type.addItem(name, code)
        self.yarn_type.setCurrentIndex(max(self.yarn_type.findData(chosen), 0))
        found = min_stock.report(self.conn, self.session)
        self.codes = [x.yarn_type for x in found.levels]
        self.table.setRowCount(len(found.levels))
        for number, level in enumerate(found.levels):
            cells = (level.name, f"{level.bags:,}", f"{level.minimum:,}", f"{level.shortage:,}",
                     _MARK[level.status] + level.status)  # fmt: skip
            for column, text in enumerate(cells):
                item = QTableWidgetItem(text)
                item.setBackground(QColor(_SHADE[level.status]))
                item.setForeground(QColor("#000000"))
                self.table.setItem(number, column, item)
        lines = [found.problem, found.note]
        if not found.levels and not found.problem:
            lines.append("No minimum is set yet.")
        self.message.setText(" ".join(x for x in lines if x))
        self.message.setVisible(bool(self.message.text()))

    def _picked(self) -> None:
        number = self.table.currentRow()
        if 0 <= number < len(self.codes):
            self.yarn_type.setCurrentIndex(max(self.yarn_type.findData(self.codes[number]), 0))
            self.bags.setValue(min_stock.minimums(self.conn).get(self.codes[number], 0))

    def _set(self, bags: int | None) -> None:
        try:
            min_stock.set_minimum(self.conn, self.session, self.yarn_type.currentData(), bags)
        except DomainError as error:
            self.message.setText(str(error))
            self.message.setVisible(True)
            return
        self.reload()
