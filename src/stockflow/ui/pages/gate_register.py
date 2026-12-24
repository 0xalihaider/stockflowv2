"""Gatepass Register (Part 9 §5.3; BR-77): dispatch gatepasses, those not yet left, and a daily gate report."""

from __future__ import annotations

import sqlite3
from html import escape
from pathlib import Path
from typing import Any

from PySide6.QtPrintSupport import QPrintDialog
from PySide6.QtWidgets import (
    QCheckBox,
    QHBoxLayout,
    QHeaderView,
    QPushButton,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.session import Session
from stockflow.ui import challan

_HEAD = ("Gatepass", "Date", "Vehicle", "Driver", "Carries", "Left Gate")
_SQL = """
SELECT d.doc_no, d.doc_date, d.data ->> 'vehicle_no', d.data ->> 'driver_name',
       (SELECT group_concat(DISTINCT l.value ->> 'sale_no') FROM json_each(d.data, '$.lines') AS l),
       coalesce((SELECT g.data ->> 'left_time' FROM document_live AS g
                  WHERE g.doc_type = 'gate_left' AND g.data ->> 'gatepass_id' = d.id), '')
FROM document_live AS d WHERE d.doc_type = 'dispatch_gatepass' ORDER BY d.doc_date DESC, d.doc_no DESC
"""
_LEGACY = """
SELECT gatepass_no, pass_date, vehicle_no, driver_name, coalesce(source_no, '') || ' (old ' || direction || ')', ''
FROM gatepass_live ORDER BY pass_date DESC, gatepass_no DESC
"""


def _report(data: dict[str, Any]) -> str:
    rows = [challan._row(list(_HEAD), "th")] + [challan._row(list(r)) for r in data["rows"]]
    return f"<h2>{escape(data['title'])}</h2>" + challan._table(rows)


class GateRegisterPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn = conn
        self.waiting = QCheckBox("Not yet left the gate")
        self.legacy = QCheckBox("Old gatepasses")
        self.print_btn = QPushButton("Print")
        self.table = QTableWidget(0, len(_HEAD))
        self.table.setHorizontalHeaderLabels(list(_HEAD))
        self.table.setEditTriggers(QTableWidget.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setSectionResizeMode(QHeaderView.ResizeMode.Stretch)
        top = QHBoxLayout()
        for widget in (self.waiting, self.legacy, self.print_btn):
            top.addWidget(widget)
        top.addStretch()
        layout = QVBoxLayout(self)
        layout.addLayout(top)
        layout.addWidget(self.table)
        self.waiting.toggled.connect(lambda _: self.reload())
        self.legacy.toggled.connect(lambda _: self.reload())
        self.print_btn.clicked.connect(lambda: self.print_report())
        self.reload()

    def rows(self) -> list[list[str]]:
        found = self.conn.execute(_LEGACY if self.legacy.isChecked() else _SQL).fetchall()
        keep = [r for r in found if not (self.waiting.isChecked() and r[5])]
        return [["" if v is None else str(v) for v in r] for r in keep]

    def reload(self) -> None:
        rows = self.rows()
        self.table.setRowCount(len(rows))
        for i, row in enumerate(rows):
            for j, value in enumerate(row):
                self.table.setItem(i, j, QTableWidgetItem(value))

    def print_report(self, to_pdf: Path | None = None) -> None:
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, {"title": "Gate report", "rows": self.rows()}, _report)
