"""Sizing Output: beams back from the sizing unit, and ready beams a job work client sends (PD-15)."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from pathlib import Path

from PySide6.QtWidgets import QTabWidget, QVBoxLayout, QWidget

from stockflow.domain.session import Session
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.operations import SPECS, SizingOutputPage


class SizingOutputTabs(QWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        *,
        store: Path | None = None,
        changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.received = SizingOutputPage(conn, session, SPECS["sizing_output"], store=store, changed=changed)
        self.client = DocumentPage(conn, session, SPECS["client_beams"], changed=changed)
        tabs = QTabWidget()
        tabs.addTab(self.received, "From sizing")
        tabs.addTab(self.client, "Client beams")
        QVBoxLayout(self).addWidget(tabs)

    def reload(self) -> None:
        self.received.reload()
        self.client.reload()
