"""Daily Production: a grid of every running loom for one shift, typed by keyboard, and the saved entries."""

from __future__ import annotations

import sqlite3
import uuid
from collections.abc import Callable
from datetime import datetime
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import QHBoxLayout, QLabel, QPushButton, QTabWidget, QVBoxLayout, QWidget

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.field_service import Locks
from stockflow.services.ops import DocumentService, NeedsConfirmation, queries
from stockflow.ui.field_help import ScreenHelp
from stockflow.ui.forms import DateField, DropdownField
from stockflow.ui.line_grid import Column, LineGrid
from stockflow.ui.pages.operations import ProductionEntryPage
from stockflow.ui.quality_info import QualityInfo


class ProductionPage(QWidget):
    def __init__(
        self, conn: sqlite3.Connection, session: Session, *, changed: Callable[[], None] | None = None
    ) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = DocumentService(conn, session)
        self.entries = ProductionEntryPage(conn, session, changed=changed)
        self.date = DateField(queries.work_date(conn, datetime.now()))
        self.shift = DropdownField([])
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.grid = LineGrid(self._columns())
        self.help = ScreenHelp(conn, session, "production")
        self.grid.set_help(self.help)
        for button in self.grid.findChildren(QPushButton):
            button.hide()
        self.save_btn = QPushButton("Save shift")
        self.save_btn.setProperty("primary", True)
        self.save_btn.clicked.connect(self.save_all)
        self.levels: dict[str, str] = {}  # field rules of a new production entry
        bar = QHBoxLayout()
        for name, text, widget in (("date", "Date", self.date), ("shift", "Shift", self.shift)):
            bar.addWidget(self.help.labelled(name, text, widget)[0])
            bar.addWidget(widget)
        bar.addStretch(1)
        bar.addWidget(self.save_btn)
        sheet = QWidget()
        inner = QVBoxLayout(sheet)
        inner.addLayout(bar)
        self.quality_info = QualityInfo(conn, session)  # of the loom whose row is selected (BR-83)
        row = QHBoxLayout()
        row.addWidget(self.grid, 1)
        row.addWidget(self.quality_info)
        inner.addLayout(row)
        inner.addWidget(self.message)
        self.grid.view.selectionModel().currentRowChanged.connect(self._row_chosen)
        tabs = QTabWidget()
        tabs.addTab(sheet, "Shift grid")
        tabs.addTab(self.entries, "Entries")
        QVBoxLayout(self).addWidget(tabs)
        if not session.permissions.can("operations.daily_production", "add"):
            tabs.setTabVisible(0, False)
        self.reload()
        self.date.changed.connect(self.load_looms)
        self.shift.changed.connect(self.load_looms)

    def _columns(self) -> list[Column]:
        weavers = queries.choices(self.conn, "weavers")
        return [
            Column("loom_no", "Loom", "linked"),
            Column("beam_no", "Beam", "linked"),
            Column("weaver_id", "Weaver", "dropdown", weavers),
            Column("meters", "Meters", "number", total=True),
            Column(
                "bana_lot_id",
                "Bana Lot",
                "dropdown",
                queries.choices(self.conn, "bana_lots"),
                row_options=lambda row: queries.bana_lots_for(self.conn, row["loom_id"], beam_id=row.get("beam_id")),
            ),  # fmt: skip
            Column("bana_lbs", "Bana Pounds", "number", total=True),
            Column("stop_min", "Stop Min", "number"),
            Column("stop_reason", "Stop Reason", "dropdown", masters.list_options(self.conn, "stop_reason")),
        ]

    def load_looms(self) -> None:
        """One row per loom with a beam that has no entry yet for this date and shift."""
        self._lock()
        self.grid.model.clear()
        sources = {"weaver_id": "weavers", "bana_lot_id": "bana_lots", "stop_reason": "list:stop_reason"}
        for number, column in enumerate(self.grid.model.columns):  # new weavers, lots and reasons appear
            if column.name in sources:
                options = queries.choices(self.conn, sources[column.name])
                column.options[:] = options
                delegate: Any = self.grid.view.itemDelegateForColumn(number)
                delegate.options = column.options
        day, shift = self.date.value(), self.shift.value()
        if not shift:
            return
        done = {
            (r[0], r[1])
            for r in self.conn.execute(
                "SELECT loom_id, beam_id FROM production_row WHERE doc_date=? AND shift=?", (day.isoformat(), shift)
            )
        }
        entered = {loom_id for loom_id, _ in done}
        for tile in queries.loom_board(self.conn, day):
            loom = dict(self.conn.execute("SELECT * FROM loom WHERE id=?", (tile["loom_id"],)).fetchone())
            for beam in tile["beams"]:  # one row per beam: a double-beam loom can have two
                if (tile["loom_id"], beam["beam_id"]) in done if loom["double_beam"] else tile["loom_id"] in entered:
                    continue
                weaver = queries.load_weaver(self.conn, beam["load_id"], loom, shift)
                self.grid.add_line(
                    {"loom_id": tile["loom_id"], "loom_no": tile["loom_no"], "beam_id": beam["beam_id"],
                     "beam_no": beam["beam_no"], "weaver_id": weaver, "post_id": str(uuid.uuid4())}
                )  # fmt: skip

    def _row_chosen(self, current: QModelIndex) -> None:
        line = self.grid.model.rows[current.row()] if current.isValid() else {}
        self.quality_info.show_quality(masters.quality_of(self.conn, line))

    def _lock(self) -> None:
        """The Owner's rules on the shift grid (Part 4 §4.2)."""
        self.levels = Locks(self.conn, self.session, "production", None).levels
        self.grid.lock(self.levels)
        self.date.setEnabled(self.levels.get("date") != "view")

    def confirm(self, warnings: list[str]) -> bool:
        return self.entries.confirm(warnings)

    def save_all(self) -> None:
        """Each loom is its own entry. A row that cannot be saved stays in the grid with the reason."""
        self.save_btn.setEnabled(False)
        saved, problems, kept = 0, [], []
        day, shift = self.date.value(), self.shift.value()
        for row in self.grid.lines():
            if row.get("meters") is None:
                continue
            data = {
                k: row.get(k)
                for k in (
                    "loom_id",
                    "beam_id",
                    "weaver_id",
                    "meters",
                    "bana_lot_id",
                    "bana_lbs",
                    "stop_min",
                    "stop_reason",
                )
            } | {"date": day, "shift": shift}
            data = {k: v for k, v in data.items() if k not in self.levels}  # the service takes the default
            try:
                try:
                    self.service.save("production", data, post_id=row["post_id"])
                except NeedsConfirmation as asked:
                    if not self.confirm([f"{row['loom_no']}: {w}" for w in asked.warnings]):
                        kept.append(row)
                        continue
                    self.service.save("production", data, post_id=row["post_id"], accept_warnings=True)
                saved += 1
            except DomainError as exc:
                problems.append(f"{row['loom_no']}: {exc}")
                kept.append(row)
        self.save_btn.setEnabled(True)
        self.load_looms()
        for row in kept:  # keep what was typed
            for number, line in enumerate(self.grid.model.rows):
                if (line["loom_id"], line["beam_id"]) == (row["loom_id"], row["beam_id"]):
                    for key, value in row.items():
                        if isinstance(value, Decimal | str):
                            self.grid.model.set_linked(number, key, value) if key in self._names() else None
        self.message.setText(f"{saved} saved" + ("; " + "; ".join(problems) if problems else ""))
        self.entries.reload()
        if saved and self.entries.changed:
            self.entries.changed()

    def _names(self) -> set[str]:
        return {c.name for c in self.grid.model.columns}

    def reload(self) -> None:
        chosen = self.shift.value()
        options = masters.list_options(self.conn, "shift")
        names = [code for code, _ in options]
        self.shift.set_options(options)
        self.shift.set_value(chosen if chosen in names else next(iter(names), None))
        self.entries.reload()
        self._lock()
        if not any(line.get("meters") is not None for line in self.grid.model.rows):  # never wipe what is typed
            self.load_looms()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
