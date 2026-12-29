"""Admin > Field Help (PRD v3 Part 14 §10.5; Part 4 §4.4; BR-18, PERM-16, CC-73). Owner only.

The common list gives search, filters and the Excel export (the shown rows); "Import" reads that sheet back after a
translator worked on it offline, matching rows by "Field key". "Missing help" shows fields without a text.
"""

from __future__ import annotations

import sqlite3
from typing import Any

from PySide6.QtCore import Qt, Slot
from PySide6.QtWidgets import (
    QAbstractItemView,
    QCheckBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPlainTextEdit,
    QPushButton,
    QTableView,
    QTableWidget,
    QTableWidgetItem,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.fields import FIELDS
from stockflow.domain.session import Session
from stockflow.domain.urdu_labels import URDU_LABELS
from stockflow.services.field_help_service import EDITABLE, FieldHelpService, entries, entry, stamp, status
from stockflow.ui.field_help import urdu_font
from stockflow.ui.list_export import read_excel
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.field_visibility import field_labels, title_of
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background

_COLUMNS = [
    ("module", "Module"), ("screen", "Screen"), ("key", "Field key"), ("label", "Label (English)"),
    ("label_ur", "Label (Urdu)"), ("english", "Help (English)"), ("urdu", "Help (Urdu)"), ("example", "Example"),
    ("used_in", "Used in"), ("status", "Status"), ("stamp", "Text stamp"),
]  # fmt: skip
_TEXTS = {"english": "Help (English)", "urdu": "Help (Urdu)", "example": "Example", "used_in": "Used in"}
_MODULES = {  # screen -> module; a screen not named here is an Operations entry
    "Inventory": ("stock_adjustment", "yarn_stock", "beam_stock", "grey_cloth_stock", "waste_stock",
                  "movement_history"),
    "Sales": ("job_work_delivery", "waste_sale"),
    "Finance": ("payment", "debit_note", "payables"),
    "Workers and Payroll": ("employee", "rate_card"),
    "Masters": (
        "party", "quality", "loom", "process_type", "design", "packing_spec", "expense_head", "account", "list_item",
    ),
}  # fmt: skip
_MODULE_OF = {screen: module for module, screens in _MODULES.items() for screen in screens}


class FieldHelpPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = FieldHelpService(conn, session)
        self.allowed = session.role == "owner" and session.permissions.has_flag("edit_field_help")
        self.labels = field_labels()
        self._rows: list[dict[str, Any]] | None = None
        self._task: Task | None = None

        self.missing_only = QCheckBox("Missing help")
        self.table = QTableView()
        self.model = RowsModel(_COLUMNS, self._fetch)
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QAbstractItemView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QAbstractItemView.SelectionMode.SingleSelection)
        self.table.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        self.table.doubleClicked.connect(lambda _: self._edit())
        self.model.reload()
        self.list = ListView(self.table, title="Field Help", filters=("module", "screen", "status"))

        self.edit_btn, self.history_btn = QPushButton("Edit"), QPushButton("History")
        self.reset_btn, self.import_btn = QPushButton("Reset to default"), QPushButton("Import")
        self.import_btn.setToolTip("Read back a sheet made with the Excel button")
        self.edit_btn.clicked.connect(self._edit)
        self.history_btn.clicked.connect(self._history)
        self.reset_btn.clicked.connect(self._reset)
        self.import_btn.clicked.connect(self._import)
        self.missing_only.toggled.connect(lambda _: self.reload())
        self.message = QLabel()
        self.message.setWordWrap(True)

        bar = QHBoxLayout()
        bar.addWidget(self.missing_only)
        bar.addStretch(1)
        for button in (self.edit_btn, self.history_btn, self.reset_btn, self.import_btn):
            button.setEnabled(self.allowed)
            bar.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.list)
        layout.addWidget(self.message)

    # -- rows ---------------------------------------------------------------------------------------------------------
    def _build(self) -> list[dict[str, Any]]:
        if not self.allowed:
            return []
        rows = []
        for item in entries(self.conn):
            if self.missing_only.isChecked() and item.english and item.urdu:
                continue
            screen, name = item.key.split(".", 1)
            rows.append(
                {
                    "module": _MODULE_OF.get(screen, "Operations"),
                    "screen": title_of(screen),
                    "key": item.key,
                    "label": self.labels.get(item.key) or title_of(name),
                    "label_ur": URDU_LABELS.get(name, ""),
                    "english": item.english,
                    "urdu": item.urdu,
                    "example": item.example,
                    "used_in": item.used_in,
                    "status": status(item),
                    "stamp": stamp(item),
                }
            )
        return rows

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        if offset == 0 or self._rows is None:
            self._rows = self._build()
        return self._rows[offset : offset + limit]

    def reload(self) -> None:
        """Also after a sync."""
        self.model.reload()

    def selected(self) -> str:
        """The field key of the selected row, or ""."""
        index = self.table.currentIndex()
        if not index.isValid():
            self.message.setText("Select a field first.")
            return ""
        key: str = self.model.row(index.row())["key"]
        return key

    # -- actions ------------------------------------------------------------------------------------------------------
    def _refused(self, error: Exception) -> None:
        QMessageBox.warning(self, "Field Help", str(error))

    def editor(self, key: str) -> QDialog:
        """Edit the texts of one field; `boxes` holds them by name. Accepting saves."""
        current = entry(self.conn, key)
        dialog = QDialog(self)
        dialog.setWindowTitle(f"Help: {key}")
        form = QFormLayout(dialog)
        boxes: dict[str, QPlainTextEdit] = {}
        for name, label in _TEXTS.items():
            box = QPlainTextEdit(getattr(current, name))
            box.setTabChangesFocus(True)
            box.setMinimumHeight(60)
            boxes[name] = box
            form.addRow(label, box)
        boxes["urdu"].setFont(urdu_font())
        option = boxes["urdu"].document().defaultTextOption()
        option.setTextDirection(Qt.LayoutDirection.RightToLeft)
        boxes["urdu"].document().setDefaultTextOption(option)
        if current.formula:
            formula = QLabel(current.formula)
            formula.setWordWrap(True)
            form.addRow("Formula", formula)
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        buttons.rejected.connect(dialog.reject)

        def save() -> None:
            try:
                self.service.edit(key, **{n: boxes[n].toPlainText() for n in EDITABLE})  # type: ignore[arg-type]
            except DomainError as error:
                self._refused(error)
                return
            dialog.accept()
            self.reload()

        buttons.accepted.connect(save)
        form.addRow(buttons)
        dialog.boxes = boxes  # type: ignore[attr-defined]
        dialog.resize(560, 480)
        return dialog

    def _edit(self) -> None:
        key = self.selected()
        if key and self.allowed:
            self.editor(key).open()

    def _reset(self) -> None:
        key = self.selected()
        if not key:
            return
        question = f"Restore the shipped text of {key}? Earlier versions stay in the history."
        if QMessageBox.question(self, "Field Help", question) != QMessageBox.StandardButton.Yes:
            return
        try:
            self.service.reset(key)
        except DomainError as error:
            self._refused(error)
        self.reload()

    def history_dialog(self, key: str) -> QDialog:
        """Every version of one field, newest first."""
        versions = self.service.history(key)
        names = {
            r["user_id"]: r["full_name"] for r in self.conn.execute("SELECT user_id, full_name FROM session_profile")
        }
        dialog = QDialog(self)
        dialog.setWindowTitle(f"History: {key}")
        grid = QTableWidget(len(versions), 3 + len(EDITABLE))
        grid.setHorizontalHeaderLabels(["When (UTC)", "By", "Sync", *(_TEXTS[n] for n in EDITABLE)])
        grid.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
        for row, version in enumerate(versions):
            by = names.get(version["updated_by"], version["updated_by"] or "")
            values = [version["updated_at"], by, version["sync_state"]]
            values += ["(shipped text)" if version[n] is None else version[n] for n in EDITABLE]
            for column, value in enumerate(values):
                grid.setItem(row, column, QTableWidgetItem(str(value)))
        grid.resizeColumnsToContents()
        QVBoxLayout(dialog).addWidget(grid)
        dialog.resize(900, 360)
        return dialog

    def _history(self) -> None:
        key = self.selected()
        if key:
            self.history_dialog(key).open()

    # -- import -------------------------------------------------------------------------------------------------------
    def ask_path(self) -> str:
        return QFileDialog.getOpenFileName(self, "Import help texts", "", "Excel (*.xlsx)")[0]

    def _import(self) -> None:
        path = self.ask_path()
        if not path:
            return
        self.import_btn.setEnabled(False)
        self.message.setText("Reading the sheet…")
        self._task = run_in_background(lambda: read_excel(path), on_result=self._imported, on_error=self._unread)

    @Slot(object)
    def _imported(self, sheet: list[dict[str, str]]) -> None:
        self.import_btn.setEnabled(True)
        titles = {"key": "Field key", "stamp": "Text stamp", **_TEXTS}
        needed = ("Field key", "Help (English)", "Help (Urdu)")
        if not sheet or any(title not in sheet[0] for title in needed):
            self.message.setText(f"Not imported: the sheet needs the columns {', '.join(needed)}.")
            return
        rows = [{name: line.get(title, "") for name, title in titles.items()} for line in sheet]
        try:
            changed, unknown, stale = self.service.import_texts(rows)
        except DomainError as error:
            self.message.setText("")
            self._refused(error)
        else:
            left = f" Unknown field keys left out: {', '.join(unknown[:10])}." if unknown else ""
            known = sum(1 for row in rows if row["key"].strip() in FIELDS)
            if stale:
                left += f" Edited since this sheet was made, so kept: {', '.join(stale[:10])}."
            self.message.setText(f"Imported: {changed} of {known} fields changed.{left}")
        self.reload()

    @Slot(str)
    def _unread(self, error: str) -> None:
        self.import_btn.setEnabled(True)
        self.message.setText(f"Cannot read the sheet: {error}")
