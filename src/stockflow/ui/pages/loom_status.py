"""Operations 2.9: the Loom Status Board and, beside it, the small Loom Status form that records stops (BR-29)."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import datetime
from typing import Any

from PySide6.QtWidgets import QTabWidget

from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.ops import queries
from stockflow.ui.pages.document_page import DocumentPage
from stockflow.ui.pages.loom_board import LoomBoardPage
from stockflow.ui.pages.operations import SPECS


class LoomStatusPage(DocumentPage):
    """The form. It says whether the chosen loom is down now, since when and why."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["loom_state"], **kw)
        self.form.changed.connect(self._show_stoppage)

    def start(self, loom_id: str, state: str) -> None:
        """A new record for this loom, now."""
        self.new()
        self.form.field("loom_id").set_value(loom_id)
        self.form.field("state").set_value(state)
        self._show_stoppage()

    def new(self) -> None:
        super().new()
        self._show_stoppage()

    def _show_stoppage(self) -> None:
        loom_id = self.form.field("loom_id").value()
        stop = queries.stoppages(self.conn, datetime.now()).get(loom_id) if loom_id else None
        said = ""
        if stop:
            names = dict(masters.list_options(self.conn, "stop_reason", stop["reason"]))
            why = f" ({names.get(stop['reason'], stop['reason'])})" if stop["reason"] else ""
            said = f"{stop['state']} since {stop['since']:%d-%m-%Y %H:%M}{why}, {stop['minutes']} min"
        self.extra_info.setText(said)


class LoomStatusTabs(QTabWidget):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        super().__init__()
        self.board = LoomBoardPage(conn, session)
        self.form = LoomStatusPage(conn, session, changed=changed)
        self.addTab(self.board, "Board")
        self.addTab(self.form, "Loom Status")
        self.board.status_requested.connect(self._record)

    def _record(self, loom_id: str, state: str) -> None:
        self.setCurrentWidget(self.form)
        self.form.start(loom_id, state)

    def reload(self) -> None:
        self.board.reload()
        self.form.reload()
