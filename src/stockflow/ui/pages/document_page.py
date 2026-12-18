"""One screen for every document: entries on the left, the form and its lines on the right.

Calculated values come from DocumentService.preview, so the screen shows exactly what Save will write.
"""

from __future__ import annotations

import contextlib
import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QSplitter,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.ops import TYPES, DocumentService, NeedsConfirmation, queries
from stockflow.services.settings_service import read
from stockflow.ui.attach_photo import AttachPhoto
from stockflow.ui.forms import (
    CheckField,
    DateField,
    DropdownField,
    Form,
    NumberField,
    OptionalDateField,
    TextField,
)
from stockflow.ui.forms import Field as Widget
from stockflow.ui.line_grid import Column, LineGrid
from stockflow.ui.rows_model import RowsModel

SYNC_TEXT = {"pending": "Not yet synced", "synced": "Synced", "rejected": "Refused", "conflict": "Conflict"}


@dataclass(frozen=True)
class F:
    name: str
    label: str
    kind: str = "text"  # text, number, date, optional_date, check, ref, choice
    source: str = ""  # queries.choices key, for "ref"
    options: tuple[tuple[str, str], ...] = ()  # for "choice"
    default: Any = None


@dataclass(frozen=True)
class Spec:
    doc_type: str
    fields: tuple[F, ...]
    summary: tuple[tuple[str, str], ...] = ()  # (data key, label)
    lines_key: str = ""
    columns: tuple[Column, ...] = ()
    fixed_lines: bool = False  # the lines come from the books (allocations)
    photo: bool = False
    live_columns: tuple[str, ...] = field(default=())  # line columns the service calculates


def _amount(value: Any) -> str:
    if value in (None, ""):
        return ""
    text = str(value)
    if len(text) == 10 and text[4] == "-":
        return f"{date.fromisoformat(text):%d-%m-%Y}"
    try:
        return display(Decimal(text))
    except InvalidOperation:
        return text


class DocumentPage(QWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        spec: Spec,
        *,
        store: Path | None = None,
        changed: Callable[[], None] | None = None,
    ) -> None:
        super().__init__()
        self.conn, self.session, self.spec = conn, session, spec
        self.kind = TYPES[spec.doc_type]
        self.service = DocumentService(conn, session)
        self.changed = changed
        can = session.permissions.can
        self.can_add, self.can_cancel = can(self.kind.menu, "add"), can(self.kind.menu, "cancel")
        self.can_edit = can(self.kind.menu, "edit") or bool(
            session.role == "manager" and read(conn, "manager_edit_own_same_day")
        )
        self.doc_id: str | None = None
        self.post_id = str(uuid.uuid4())
        self._busy = True

        self.model = RowsModel(
            [("doc_no", "No"), ("date_text", "Date"), ("party_name", "Party"), ("status_text", "Status"),
             ("sync_text", "Sync")],
            self._fetch,
        )  # fmt: skip
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.horizontalHeader().setDefaultSectionSize(92)
        self.table.clicked.connect(self._clicked)

        self.form = Form()
        for f in spec.fields:
            self.form.add(f.name, f.label, self._widget(f))
        self.form.add("reason", "Reason for change", TextField())
        self.grid: LineGrid | None = None
        if spec.lines_key:
            self.grid = LineGrid(list(spec.columns))
            if spec.fixed_lines:
                for button in self.grid.findChildren(QPushButton):
                    button.hide()
            self.grid.setMinimumHeight(180)
        self._summary: dict[str, QLabel] = {}
        summary = QFormLayout()
        for key, label in spec.summary:
            self._summary[key] = QLabel()
            summary.addRow(label, self._summary[key])
        self.photo = AttachPhoto(store) if spec.photo and store else None
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.extra_info = QLabel()
        self.extra_info.setWordWrap(True)

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.save)
        self.new_btn = QPushButton("New")
        self.new_btn.clicked.connect(self.new)
        self.cancel_btn = QPushButton("Cancel entry")
        self.cancel_btn.clicked.connect(self.cancel_entry)
        self.buttons = QHBoxLayout()
        for button in (self.save_btn, self.new_btn, self.cancel_btn):
            self.buttons.addWidget(button)

        box = QGroupBox()
        inner = QVBoxLayout(box)
        inner.addWidget(self.form)
        if self.grid:
            inner.addWidget(self.grid)
        inner.addLayout(summary)
        if self.photo:
            inner.addWidget(self.photo)
        inner.addWidget(self.extra_info)
        inner.addWidget(self.message)
        inner.addLayout(self.buttons)
        inner.addStretch(1)
        self.box = box
        self.form_box = QScrollArea()
        self.form_box.setWidget(box)
        self.form_box.setWidgetResizable(True)
        self.form_box.setMinimumWidth(520)
        split = QSplitter()
        split.addWidget(self.table)
        split.addWidget(self.form_box)
        split.setStretchFactor(1, 1)
        split.setSizes([480, 620])  # the list shows its five columns; the form keeps the rest
        QHBoxLayout(self).addWidget(split)
        if not (self.can_add or self.can_edit or self.can_cancel):  # nothing this role can do here
            self.form_box.hide()

        self.form.changed.connect(self._preview)
        if self.grid:
            self.grid.model.totals_changed.connect(self._preview)
        self.new()
        self.model.reload()

    # -- building -------------------------------------------------------------------------------------------------
    def _widget(self, f: F) -> Widget:
        if f.kind == "number":
            return NumberField()
        if f.kind == "date":
            return DateField()
        if f.kind == "optional_date":
            return OptionalDateField()
        if f.kind == "check":
            return CheckField(bool(f.default))
        if f.kind == "ref":
            return DropdownField(queries.choices(self.conn, f.source))
        if f.kind == "choice":
            return DropdownField(list(f.options), f.default)
        return TextField()

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        rows = self.service.entries(self.spec.doc_type, offset=offset, limit=limit)
        for row in rows:
            row["date_text"] = f"{date.fromisoformat(row['doc_date']):%d-%m-%Y}"
            row["sync_text"] = SYNC_TEXT[row["sync_state"]]
        return rows

    # -- the form -------------------------------------------------------------------------------------------------
    def new(self) -> None:
        self._busy = True
        self.doc_id, self.post_id = None, str(uuid.uuid4())
        for f in self.spec.fields:
            self.form.field(f.name).set_value(self.default_of(f))
        self.form.field("reason").set_value("")
        if self.grid:
            self.grid.model.clear()
        if self.photo:
            self.photo.clear()
        self.form.clear_errors()
        self.refresh_options()
        self._busy = False
        self._set_mode()
        self._preview()

    def default_of(self, f: F) -> Any:
        if f.kind == "date":
            return date.today()
        if f.kind == "check":
            return bool(f.default)
        if f.kind in ("ref", "choice", "optional_date"):
            return f.default
        return ""

    def _set_mode(self) -> None:
        editing = self.doc_id is not None
        self.box.setTitle(f"Edit {self.kind.title}" if editing else f"New {self.kind.title}")
        self.save_btn.setVisible(self.can_edit if editing else self.can_add)
        self.cancel_btn.setVisible(editing and self.can_cancel)
        self.form.set_visible("reason", editing and (self.can_edit or self.can_cancel))

    def _clicked(self, index: QModelIndex) -> None:
        if self.can_edit or self.can_cancel:
            self.load(self.model.row(index.row())["id"])

    def load(self, doc_id: str) -> None:
        row = self.service.get(doc_id)
        data = row["data"]
        self._busy = True
        self.doc_id, self.post_id = doc_id, str(uuid.uuid4())
        self.refresh_options(data)
        for f in self.spec.fields:
            value = data.get(f.name)
            if f.kind in ("date", "optional_date"):
                value = date.fromisoformat(value) if value else None
            if f.kind == "date" and value is None:
                value = date.today()
            self.form.field(f.name).set_value(value)
        self.form.field("reason").set_value("")
        if self.grid:
            self.grid.model.clear()
            for line in self.lines_of(data):
                self.grid.add_line(line)
        self.form.clear_errors()
        self._busy = False
        self._set_mode()
        self.message.setText("Cancelled" if row["status"] == "cancelled" else "")
        self._preview()

    def lines_of(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        """Saved lines, with numbers as Decimal again."""
        numbers = {c.name for c in self.spec.columns if c.kind in ("number", "linked")}
        out = []
        for line in data.get(self.spec.lines_key) or []:
            row = dict(line)
            for key, value in row.items():
                if key in numbers and isinstance(value, str):
                    with contextlib.suppress(InvalidOperation):
                        row[key] = Decimal(value)
            out.append(row)
        return out

    def data(self) -> dict[str, Any]:
        """What the person typed, as the service takes it."""
        values = {f.name: self.form.field(f.name).value() for f in self.spec.fields}
        if self.grid:
            values[self.spec.lines_key] = self.grid.lines()
        return values

    def _invalid(self) -> bool:
        return any(getattr(self.form.field(f.name), "invalid", False) for f in self.spec.fields)

    def _preview(self) -> None:
        """Show what Save would calculate. Incomplete entries just say what is missing."""
        if self._busy:
            return
        self._busy = True
        try:
            if self._invalid():
                return
            result, warnings = self.service.preview(self.spec.doc_type, self.data(), doc_id=self.doc_id)
            self.show_values(result)
            self.message.setText("Check: " + "; ".join(warnings) if warnings else "")
        except (DomainError, KeyError, ValueError) as exc:
            for label in self._summary.values():
                label.setText("")
            self.message.setText(self.explain(exc))
        finally:
            self._busy = False

    def explain(self, exc: Exception) -> str:
        """An error in the screen's words: "Supplier: required", not "party_id: required"."""
        if not isinstance(exc, ValidationError):
            return str(exc)
        labels = {c.name: c.label for c in self.spec.columns} | {f.name: f.label for f in self.spec.fields}
        labels |= {self.spec.lines_key: "Lines", "reason": "Reason for change"}
        return f"{labels.get(exc.field, exc.field.replace('_', ' ').capitalize())}: {exc.message}"

    def show_values(self, data: dict[str, Any]) -> None:
        for key, label in self._summary.items():
            label.setText(_amount(data.get(key)))
        if self.grid and self.spec.live_columns:
            for number, line in enumerate((data.get(self.spec.lines_key) or [])[: self.grid.model.rowCount()]):
                for name in self.spec.live_columns:
                    value = line.get(name)
                    self.grid.model.set_linked(number, name, None if value is None else Decimal(value))

    def summary_text(self, key: str) -> str:
        return self._summary[key].text()

    # -- actions --------------------------------------------------------------------------------------------------
    def confirm(self, warnings: list[str]) -> bool:
        answer = QMessageBox.question(self, "Save anyway?", "\n".join(warnings))
        return answer == QMessageBox.StandardButton.Yes

    def save(self) -> None:
        if self._invalid() or (self.photo and self.photo.busy):
            return
        self.form.clear_errors()
        data, reason = self.data(), self.form.field("reason").value()
        photo = self.photo.file if self.photo else None

        def write(accept: bool) -> str:
            return self.service.save(
                self.spec.doc_type,
                data,
                doc_id=self.doc_id,
                post_id=self.post_id,
                reason=reason,
                accept_warnings=accept,
                photo=photo,
            )

        def action() -> str:
            try:
                saved = write(False)
            except NeedsConfirmation as asked:
                if not self.confirm(asked.warnings):
                    return ""
                saved = write(True)
            return f"Saved {self.service.get(saved)['doc_no']}"

        self.run(action)

    def cancel_entry(self) -> None:
        doc_id, reason = self.doc_id, self.form.field("reason").value()
        if doc_id:

            def action() -> str:
                self.service.cancel(doc_id, reason)
                return "Entry cancelled"

            self.run(action)

    def run(self, action: Callable[[], str]) -> None:
        """One write: no double submit; errors stay on screen with what was typed."""
        for button in (self.save_btn, self.cancel_btn):
            button.setEnabled(False)
        try:
            said = action()
        except ValidationError as exc:
            self.form.show_error(exc)
            self.message.setText(self.explain(exc))
            return
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        finally:
            for button in (self.save_btn, self.cancel_btn):
                button.setEnabled(True)
        if not said:
            return
        self.new()
        self.message.setText(said)
        self.model.reload()
        if self.changed:
            self.changed()

    # -- refresh --------------------------------------------------------------------------------------------------
    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        was, self._busy = self._busy, True
        for f in self.spec.fields:
            if f.kind == "ref":
                widget = self.form.field(f.name)
                assert isinstance(widget, DropdownField)
                chosen = data.get(f.name) if data else widget.value()
                widget.set_options(queries.choices(self.conn, f.source, keep=data.get(f.name) if data else None))
                widget.set_value(chosen)
        self._busy = was

    def reload(self) -> None:
        self.refresh_options()
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
