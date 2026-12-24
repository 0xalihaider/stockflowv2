"""Loom Status Board (§2.9): one read-only tile per loom. A tile opens the loom's Detail View; the buttons open
the Loom Status form (BR-29)."""

from __future__ import annotations

import sqlite3
from datetime import date, datetime
from typing import Any

from PySide6.QtCore import QAbstractListModel, QModelIndex, QPersistentModelIndex, QSize, Qt, Signal
from PySide6.QtGui import QBrush, QColor, QShowEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QListView, QPushButton, QVBoxLayout, QWidget

from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.detail_service import Ref
from stockflow.services.feature_service import is_on
from stockflow.services.ops import board
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.pages.operations import loom_entry

_Index = QModelIndex | QPersistentModelIndex


def _text(tile: dict[str, Any]) -> str:
    lines = [f"{tile['loom_no']}  -  {tile['status']}", tile["loom_type"]]
    if tile["stopped_since"] or tile["stop_reason"]:
        since = f" since {tile['stopped_since']:%d-%m-%Y %H:%M}" if tile["stopped_since"] else ""
        lines.append(f"{tile['stop_reason'] or ''}{since}".strip())
    if tile["beams"]:
        lines.append(tile["quality"])
        for beam in tile["beams"]:
            left = "" if beam["meters_left"] is None else f": {display(beam['meters_left'], 1)} m left"
            lines.append(f"Beam {beam['beam_no']}{left}")
    if tile["cloth_on_loom"] is not None and (tile["beams"] or tile["cloth_on_loom"]):
        lines.append(f"On loom since last doff {display(tile['cloth_on_loom'], 1)} m")
    if tile["today_meters"] is not None:
        lines.append(f"Today {display(tile['today_meters'], 1)} m")
    if tile["last_efficiency"] is not None:
        lines.append(f"Last shift {display(tile['last_efficiency'], 1)}%")
    lines += tile["weaver"].split(" · ")  # one line per shift
    if tile["expected_finish"]:
        lines.append(f"Finish {date.fromisoformat(tile['expected_finish']):%d-%m-%Y}")
    return "\n".join(line for line in lines if line)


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

    def canFetchMore(self, parent: _Index = QModelIndex()) -> bool:  # noqa: B008, N802
        return False  # every loom is loaded at once

    def row(self, number: int) -> dict[str, Any]:
        return self.tiles[number]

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
    status_requested = Signal(str, str)  # loom id, state

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.model = TileModel()
        self.view = QListView()
        self.view.setViewMode(QListView.ViewMode.IconMode)
        self.view.setResizeMode(QListView.ResizeMode.Adjust)
        self.view.setMovement(QListView.Movement.Static)
        self.view.setSpacing(8)
        self.view.setGridSize(QSize(270, 250))
        self.view.setModel(self.model)
        self.view.clicked.connect(self._open)
        self.view.activated.connect(self._open)  # Enter
        self.detail: DetailView | None = None
        self.message = QLabel()
        bar = QHBoxLayout()
        for state in ("Stopped", "Repair", "Running"):
            button = QPushButton(state)
            button.clicked.connect(lambda _=False, state=state: self.set_state(state))
            bar.addWidget(button)
            button.setVisible(session.permissions.can("operations.loom_status", "add"))  # PERM-19
        self.entry_buttons: dict[str, QPushButton] = {}
        for doc_type, label in (("beam_transfer", "Beam Transfer"), ("bana_issue", "Bana Issue to Loom")):
            button = QPushButton(label)
            button.clicked.connect(lambda _=False, doc_type=doc_type: self.open_entry(doc_type))
            bar.addWidget(button)
            button.setVisible(session.permissions.can("operations.beam_loading", "add"))
            self.entry_buttons[doc_type] = button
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
        self.message.setText("")
        self.status_requested.emit(self.model.tiles[index.row()]["loom_id"], state)

    def open_entry(self, doc_type: str) -> None:
        """From the chosen tile's loom."""
        index = self.view.currentIndex()
        if not index.isValid():
            self.message.setText("Choose a loom first")
            return
        self.message.setText("")
        loom_id = self.model.tiles[index.row()]["loom_id"]
        loom_entry(self, self.conn, self.session, doc_type, loom_id=loom_id).exec()
        self.reload()

    def _open(self, index: QModelIndex) -> None:
        """The loom's Detail View, with its history (§2.9)."""
        at = rows_of(self.model, lambda tile: Ref("loom", tile["loom_id"]))
        show_detail(self, self.conn, self.session, at, index.row())

    def reload(self) -> None:
        bana = self.entry_buttons["bana_issue"]  # BR-34
        allowed = self.session.permissions.can("operations.beam_loading", "add")
        bana.setVisible(allowed and not is_on(self.conn, "daily_production"))
        self.model.set_tiles(board.tiles(self.conn, self.session, datetime.now()))

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
