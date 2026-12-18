"""Loom Status Board (§2.7): one read-only tile per loom. Stopped and Repair can be set by hand (BR-29)."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPersistentModelIndex, QSize, Qt
from PySide6.QtGui import QBrush, QColor, QShowEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListView, QPushButton, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.ops import DocumentService, queries

_Index = QModelIndex | QPersistentModelIndex


def _text(tile: dict[str, Any]) -> str:
    lines = [f"{tile['loom_no']}  -  {tile['status']}", tile["loom_type"]]
    if tile["beam_no"]:
        lines += [f"{tile['quality']}", f"Beam {tile['beam_no']}: {display(tile['meters_left'], 1)} m left"]
    lines.append(f"Today {display(tile['today_meters'], 1)} m")
    if tile["last_efficiency"] is not None:
        lines.append(f"Last shift {display(tile['last_efficiency'], 1)}%")
    if tile["weaver"]:
        lines.append(tile["weaver"])
    if tile["expected_finish"]:
        lines.append(f"Finish {date.fromisoformat(tile['expected_finish']):%d-%m-%Y}")
    return "\n".join(lines)


class TileModel(QAbstractListModel):
    def __init__(self) -> None:
        super().__init__()
        self.tiles: list[dict[str, Any]] = []

    def set_tiles(self, tiles: list[dict[str, Any]]) -> None:
        self.beginResetModel()
        self.tiles = tiles
        self.endResetModel()

    def rowCount(self, parent: _Index = QModelIndex()) -> int:  # noqa: B008
        return 0 if parent.isValid() else len(self.tiles)

    def data(self, index: _Index, role: int = Qt.ItemDataRole.DisplayRole) -> Any:
        if not index.isValid():
            return None
        tile = self.tiles[index.row()]
        if role == Qt.ItemDataRole.DisplayRole:
            return _text(tile)
        if role == Qt.ItemDataRole.BackgroundRole:  # red when stopped, amber below target
            if tile["status"] == "Stopped":
                return QBrush(QColor("#ef9a9a"))
            if tile["below_target"]:
                return QBrush(QColor("#ffcc80"))
            return QBrush(QColor("#c8e6c9" if tile["status"] == "Running" else "#eeeeee"))
        if role == Qt.ItemDataRole.ForegroundRole:
            return QBrush(QColor("#111111"))
        return None


class LoomBoardPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = DocumentService(conn, session)
        self.model = TileModel()
        self.view = QListView()
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setSpacing(8)
        self.view.setGridSize(QSize(240, 170))
        self.view.setModel(self.model)
        self.message = QLabel()
        bar = QHBoxLayout()
        for state in ("Stopped", "Repair", "Running"):
            button = QPushButton(state)
            button.clicked.connect(lambda _=False, state=state: self.set_state(state))
            bar.addWidget(button)
            button.setVisible(session.permissions.can("operations.beam_loading", "add"))  # PD-16
        bar.addStretch(1)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.view)
        layout.addWidget(self.message)
        self.reload()

    def select(self, number: int) -> None:
        self.view.setCurrentIndex(self.model.index(number))

    def tile_text(self, number: int) -> str:
        return str(self.model.index(number).data())

    def set_state(self, state: str) -> None:
        index = self.view.currentIndex()
        if not index.isValid():
            self.message.setText("Choose a loom first")
            return
        loom_id = self.model.tiles[index.row()]["loom_id"]
        number = index.row()
        try:
            self.service.save("loom_state", {"date": date.today(), "loom_id": loom_id, "state": state})
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        self.message.setText("")
        self.reload()
        self.select(number)

    def reload(self) -> None:
        self.model.set_tiles(queries.loom_board(self.conn, queries.work_date(self.conn, datetime.now())))

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
