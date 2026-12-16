from __future__ import annotations

from PySide6.QtCore import Qt
from PySide6.QtWidgets import QLabel, QVBoxLayout, QWidget


class PlaceholderPage(QWidget):
    def __init__(self, title: str, sub_menus: list[str]) -> None:
        super().__init__()
        layout = QVBoxLayout(self)
        heading = QLabel(f"<h2>{title}</h2>")
        items = "".join(f"<li>{s}</li>" for s in sub_menus)
        body = QLabel(f"<p>Sub-menus from PRD Part 3 (not built yet):</p><ul>{items}</ul>")
        body.setTextFormat(Qt.TextFormat.RichText)
        layout.addWidget(heading)
        layout.addWidget(body)
        layout.addStretch()
