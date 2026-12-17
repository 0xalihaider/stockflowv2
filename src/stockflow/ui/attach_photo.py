"""The Photo field shared by every screen that has one (SYNC-14).

The screen disables Save while `busy`, and calls `queue()` inside its Save transaction. Nothing here touches the
network: the sync worker uploads the file later.
"""

from __future__ import annotations

import sqlite3
from pathlib import Path

from PySide6.QtCore import Qt, Signal, Slot
from PySide6.QtGui import QPixmap
from PySide6.QtWidgets import QFileDialog, QHBoxLayout, QLabel, QPushButton, QVBoxLayout, QWidget

from stockflow.infrastructure.images import Prepared, prepare
from stockflow.sync import uploads
from stockflow.ui.workers import Task, run_in_background

PREVIEW = 240
_FILTER = "Pictures and PDF (*.jpg *.jpeg *.png *.webp *.bmp *.pdf)"


class AttachPhoto(QWidget):
    changed = Signal()

    def __init__(self, store: Path, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.store = store  # AppPaths.attachments_dir
        self.file: Prepared | None = None
        self.busy = False
        self._name = ""
        self._task: Task | None = None
        self.preview = QLabel()
        self.preview.setWordWrap(True)
        self.choose_btn = QPushButton("Attach photo")
        self.remove_btn = QPushButton("Remove")
        self.choose_btn.clicked.connect(self._choose)
        self.remove_btn.clicked.connect(self.clear)
        buttons = QHBoxLayout()
        buttons.addWidget(self.choose_btn)
        buttons.addWidget(self.remove_btn)
        buttons.addStretch(1)
        layout = QVBoxLayout(self)
        layout.setContentsMargins(0, 0, 0, 0)
        layout.addWidget(self.preview)
        layout.addLayout(buttons)
        self.clear()

    def _choose(self) -> None:
        name, _ = QFileDialog.getOpenFileName(self, "Attach photo", "", _FILTER)
        if name:
            self.attach(Path(name))

    def attach(self, source: Path) -> None:
        self.busy, self.file, self._name = True, None, source.name
        self.choose_btn.setEnabled(False)
        self.preview.setText("Preparing...")
        self.changed.emit()
        self._task = run_in_background(prepare, source, self.store, on_result=self._ready, on_error=self._failed)

    @Slot(object)
    def _ready(self, file: Prepared) -> None:
        self.file = file
        if file.path.suffix == ".pdf":
            self.preview.setText(f"PDF attached: {self._name}")
        else:  # already shrunk to 1600 px, so loading it here is quick
            size = Qt.AspectRatioMode.KeepAspectRatio, Qt.TransformationMode.SmoothTransformation
            self.preview.setPixmap(QPixmap(str(file.path)).scaled(PREVIEW, PREVIEW, *size))
        self._finished()

    @Slot(str)
    def _failed(self, message: str) -> None:
        self.preview.setText(message)
        self._finished()

    def _finished(self) -> None:
        self.busy = False
        self.choose_btn.setEnabled(True)
        self.remove_btn.setVisible(self.file is not None)
        self.changed.emit()

    def clear(self) -> None:
        self.file = None
        self.preview.setText("No photo")
        self.remove_btn.hide()
        self.changed.emit()

    def queue(self, conn: sqlite3.Connection, *, entity: str, entity_id: str, author_id: str | None) -> None:
        if self.file is not None:
            uploads.queue(conn, self.file, entity=entity, entity_id=entity_id, author_id=author_id)
