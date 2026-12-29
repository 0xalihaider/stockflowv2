"""One screen for every document: entries on the left, the form and its lines on the right.

Calculated values come from DocumentService.preview, so the screen shows exactly what Save will write.
"""

from __future__ import annotations

import contextlib
import sqlite3
import uuid
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime
from decimal import Decimal, InvalidOperation
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex, Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QFormLayout,
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableView,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.money import display, places_of
from stockflow.domain.session import Session
from stockflow.services import approvals, masters
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import LINE_KEYS, Locks, hidden
from stockflow.services.ops import TYPES, DocumentService, NeedsConfirmation, queries
from stockflow.services.settings_service import read
from stockflow.ui.attach_photo import AttachPhoto
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.forms import (
    CheckField,
    DateField,
    DropdownField,
    Form,
    NumberField,
    OptionalDateField,
    ShiftWeaversField,
    TextField,
)
from stockflow.ui.forms import Field as Widget
from stockflow.ui.line_grid import Column, LineGrid
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.pages.document_layout import LAYOUTS
from stockflow.ui.quality_info import QualityInfo
from stockflow.ui.responsive import StackingSplitter
from stockflow.ui.rows_model import RowsModel

PAGE_SOURCES = (
    "loom_beams",
    "previous_beams",
    "return_entries",
    "return_lots",
    "client_lots",
    "issue_qualities",
)  # filled from another field
SYNC_TEXT = {"pending": "Not yet synced", "synced": "Synced", "rejected": "Refused", "conflict": "Conflict"}


@dataclass(frozen=True)
class F:
    name: str
    label: str
    kind: str = "text"  # text, number, date, time, optional_date, check, ref, choice, weavers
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


def _amount(value: Any, key: str) -> str:
    if value in (None, ""):
        return ""
    text = str(value)
    if len(text) == 10 and text[4] == "-":
        return f"{date.fromisoformat(text):%d-%m-%Y}"
    try:
        return display(Decimal(text), places_of(key))
    except InvalidOperation:
        return text


class DocumentPage(QWidget):
    last_saved = ""  # the entry the latest Save made
    pay_requested = Signal(str, str)  # party id, bill id: the window opens Make Payment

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
        self.can_edit = self.kind.editable and (
            can(self.kind.menu, "edit") or bool(session.role == "manager" and read(conn, "manager_edit_own_same_day"))
        )
        self.doc_id: str | None = None
        self.based_on: int | None = None  # revision of the entry in the form (SYNC-26)
        self.levels: dict[str, str] = {}  # field rules of the form as it stands: "hidden" or "view"
        self._wanted: dict[str, bool] = {}  # summary rows the screen asked for
        self._gone: frozenset[str] = frozenset()  # figures this user may not see, by rule or by default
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
        self.detail: DetailView | None = None
        self.table.clicked.connect(self._clicked)
        self.table.activated.connect(self._clicked)  # Enter

        help = ScreenHelp(conn, session, spec.doc_type)
        self.help = help
        HelpHeader(self.table, help, ["doc_no", "date", "party_id", "status", "sync"])
        self.list_view = ListView(
            self.table,
            title=self.kind.title,
            gone=lambda: hidden(conn, session, spec.doc_type, ruled_only=True),
            names={"date_text": "date", "party_name": "party_id", "status_text": "status", "sync_text": "sync"},
            date_key="date_text",
            filters=("party_name", "status_text"),
        )
        self.form = Form(help)
        for f in spec.fields:
            self.form.add(f.name, f.label, self._widget(f))
        self.form.add("reason", "Reason for change", TextField())
        self.layout_of = LAYOUTS.get(spec.doc_type)
        self._arrange()
        self.grid: LineGrid | None = None
        if spec.lines_key:
            self.grid = LineGrid(list(spec.columns))
            self.grid.set_help(help)
            if spec.fixed_lines:
                for button in self.grid.findChildren(QPushButton):
                    button.hide()
            self.grid.setMinimumHeight(180)
        self._summary: dict[str, QLabel] = {}
        self._summary_form = summary = QFormLayout()
        self.summary_help: dict[str, QToolButton] = {}
        for key, label in spec.summary:
            self._summary[key] = QLabel()
            box, icon = help.labelled(key, label, self._summary[key])
            summary.addRow(box, self._summary[key])
            if icon:
                self.summary_help[key] = icon
        if "tax" in self._summary and not Decimal(read(conn, "sales_tax_pct") or 0):  # P7-23
            self._wanted["tax"] = False
            summary.setRowVisible(self._summary["tax"], False)
        self.photo = AttachPhoto(store) if spec.photo and store else None
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.extra_info = QLabel()
        self.extra_info.setWordWrap(True)

        self.save_btn = QPushButton("Save")
        self.save_btn.setProperty("primary", True)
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
        legend = QLabel(
            '<span style="color:#B00020">*</span> required &nbsp; Auto = filled in for you if left blank '
            "&nbsp; A note says when a field is needed; the rest are optional."
        )
        legend.setObjectName("legend")
        legend.setWordWrap(True)
        inner.addWidget(legend)
        inner.addWidget(self.form)
        if self.grid:
            note = self.layout_of.lines_note if self.layout_of else ""
            if note:
                lines = QLabel(note)
                lines.setObjectName("legend")
                lines.setWordWrap(True)
                inner.addWidget(lines)
            inner.addWidget(self.grid)
        self.summary_title = QLabel("Calculated (automatic)")
        self.summary_title.setObjectName("sectionTitle")
        inner.addWidget(self.summary_title)
        inner.addLayout(summary)
        self.summary_title.setVisible(bool(spec.summary))
        if self.photo:
            inner.addWidget(self.photo)
        inner.addWidget(self.extra_info)
        inner.addStretch(1)
        self.box = box
        scroll = QScrollArea()
        scroll.setWidget(box)
        scroll.setWidgetResizable(True)
        self.missing = QLabel()
        self.missing.setObjectName("missing")
        self.missing.setWordWrap(True)
        self.missing.hide()
        self.form_box = QWidget()  # the fields scroll; the messages and Save stay in view on a small screen
        side = QVBoxLayout(self.form_box)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(scroll, 1)
        side.addWidget(self.missing)
        side.addWidget(self.message)
        side.addLayout(self.buttons)
        self.form_box.setMinimumWidth(380)
        split = StackingSplitter()
        split.addWidget(self.list_view)
        split.addWidget(self.form_box)
        self.quality_info = QualityInfo(conn, session)  # beside the form, once a quality is known (BR-83)
        split.addWidget(self.quality_info)
        split.setStretchFactor(1, 1)
        split.setSizes([480, 620, 260])  # the list shows its five columns; the form keeps the rest
        QHBoxLayout(self).addWidget(split)
        if not (self.can_add or self.can_edit or self.can_cancel):  # nothing this role can do here
            self.form_box.hide()

        self.form.changed.connect(self._preview)
        self.form.changed.connect(self._quality_panel)
        if any(f.source == "free_looms" for f in spec.fields):  # Repair is judged on the entry's date (BUG-16)
            self.form.field("date").changed.connect(self._date_changed)
        if self.grid:
            self.grid.model.totals_changed.connect(self._preview)
        self.new()
        self.model.reload()

    def _date_changed(self) -> None:
        if not self._busy:
            self.refresh_options()

    def _quality_panel(self) -> None:
        self.quality_info.show_quality(masters.quality_of(self.conn, self.form.values()))

    # -- building -------------------------------------------------------------------------------------------------
    def _arrange(self) -> None:
        """Headings, the red * and the closed group of `document_layout`. Presentation only."""
        layout = self.layout_of
        if not layout:
            return
        collapsed = [(layout.advanced_title, "field", layout.advanced)] if layout.advanced else []
        sections = [*layout.sections[:-1], (layout.sections[-1][0], (*layout.sections[-1][1], "reason"))]
        self.form.arrange(sections, collapsed)
        for name in (f.name for f in self.spec.fields):
            if name in layout.required:
                self.form.mark(name, "*", "required")
            elif name in layout.auto:
                self.form.mark(name, "Auto", "muted")
            elif name in layout.when:
                self.form.mark(name, layout.when[name], "muted")
        if "reason" in self.form:
            self.form.mark("reason", "*", "required")

    def _mark_missing(self) -> None:
        """After a refused save: every blank required field, not only the first one the service named."""
        names = []
        for f in self.spec.fields:
            if self.layout_of and f.name in self.layout_of.required and f.name not in self.levels:
                field_ = self.form.field(f.name)
                if self.form.isRowVisible(f.name) and field_.value() in (None, "", {}):
                    field_.error.setText("required")
                    names.append(self.help.label(f.name, f.label))
        self.missing.setText(f"Fill in: {', '.join(names)}" if names else "")
        self.missing.setVisible(bool(names))

    def _widget(self, f: F) -> Widget:
        if f.kind == "number":
            return NumberField()
        if f.kind == "date":
            return DateField()
        if f.kind == "optional_date":
            return OptionalDateField()
        if f.kind == "check":
            return CheckField(bool(f.default))
        if f.kind == "weavers":
            return ShiftWeaversField(lambda value: masters.weaver_choices(self.conn, value))
        if f.kind == "ref":
            by_page = f.source in PAGE_SOURCES  # its page fills it
            return DropdownField([] if by_page else queries.choices(self.conn, f.source))
        if f.kind == "choice":
            return DropdownField(list(f.options), f.default)
        return TextField()

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        rows = self.service.entries(self.spec.doc_type, offset=offset, limit=limit)
        names = dict(self.conn.execute("SELECT id, name FROM employee").fetchall())
        for row in rows:
            row["party_name"] = row.get("party_name") or names.get(row["data"].get("employee_id"))
            row["date_text"] = f"{date.fromisoformat(row['doc_date']):%d-%m-%Y}"
            row["sync_text"] = SYNC_TEXT[row["sync_state"]]
        return rows

    # -- the form -------------------------------------------------------------------------------------------------
    def new(self) -> None:
        self._busy = True
        self.doc_id, self.based_on, self.post_id = None, None, str(uuid.uuid4())
        for f in self.spec.fields:
            self.form.field(f.name).set_value(self.default_of(f))
        self.form.field("reason").set_value("")
        if self.grid:
            self.grid.model.clear()
        if self.photo:
            self.photo.clear()
        self.form.clear_errors()
        self.missing.hide()
        self.form.expand(False)
        self.refresh_options()
        self._busy = False
        self._set_mode()
        self._preview()

    def default_of(self, f: F) -> Any:
        if f.kind == "date":
            return date.today()
        if f.kind == "time":
            return f"{datetime.now():%H:%M}"
        if f.kind == "check":
            return bool(f.default)
        if f.kind == "weavers":
            return {}
        if f.kind in ("ref", "choice", "optional_date"):
            return f.default
        return ""

    def _set_mode(self) -> None:
        editing = self.doc_id is not None
        self.box.setTitle(f"Edit {self.kind.title}" if editing else f"New {self.kind.title}")
        self.save_btn.setVisible(self.can_edit if editing else self.can_add)
        self.cancel_btn.setVisible(editing and self.can_cancel)
        self._lock()
        self.form.set_visible("reason", editing and (self.can_edit or self.can_cancel))
        job_work = is_on(self.conn, "job_work")  # off: the Owner is hidden and always Own (BR-05)
        for f in self.spec.fields:
            if f.name in ("owner", "order_id"):
                self.form.set_visible(f.name, job_work)

    def _lock(self) -> None:
        """Put the Owner's rules on the form (Part 4 §4.2). What a save would refuse is what is locked."""
        self.levels = Locks(self.conn, self.session, self.spec.doc_type, None if self.doc_id is None else {}).levels
        self.form.lock(self.levels)
        if self.grid:
            self.grid.lock(self.levels)
        try:
            self._gone = hidden(self.conn, self.session, self.spec.doc_type)
        except ValueError:  # a screen with no field list
            self._gone = frozenset()
        for key in self._summary:
            self.show_summary(key, self._wanted.get(key, True))
        for key, button in self.summary_help.items():
            self.help.refresh(key, button)

    def _clicked(self, index: QModelIndex) -> None:
        """The row's Detail View (Part 4 §4.1); its Edit button fills the form."""
        show_detail(
            self,
            self.conn,
            self.session,
            rows_of(self.model, lambda row: Ref(DOCUMENT, row["id"])),
            index.row(),
            edit=lambda ref: self.load(ref.id),
            can_edit=self._own,
            pay=self.pay_requested.emit,
            changed=self._entry_changed,
        )

    def _own(self, ref: Ref) -> bool:
        row = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (ref.id,)).fetchone()
        return bool(row and row[0] == self.spec.doc_type)

    def _entry_changed(self) -> None:
        self.new()
        self.model.reload()
        if self.changed:
            self.changed()

    def load(self, doc_id: str) -> None:
        row = self.service.get(doc_id)
        data = row["data"]
        self._busy = True
        self.doc_id, self.based_on, self.post_id = doc_id, row["revision"], str(uuid.uuid4())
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
        self.missing.hide()
        self.form.expand(False)
        self._busy = False
        self._set_mode()
        self.form.refresh_headings()
        self.message.setText(approvals.state_text(row))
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
        """What the person typed, as the service takes it. Hidden and View only values are left out: the service
        keeps the stored one, or takes the default on a new entry."""
        values = {f.name: self.form.field(f.name).value() for f in self.spec.fields if f.name not in self.levels}
        if self.grid:
            lines = self.grid.lines()
            if self.spec.lines_key in LINE_KEYS:  # payment allocations are not restored by the service: kept whole
                lines = [{k: v for k, v in line.items() if k not in self.levels} for line in lines]
            values[self.spec.lines_key] = lines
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
            if self.doc_id and not self.kind.editable:  # nothing to work out again: show what was saved
                self.show_values(self.service.get(self.doc_id)["data"])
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
            label.setText(_amount(data.get(key), key))
        if "tax" in self._summary:  # sales tax is shown only when Settings turns it on, or the entry carries it
            self.show_summary("tax", bool(data.get("tax") or Decimal(read(self.conn, "sales_tax_pct") or 0)))
        if self.grid and self.spec.live_columns:
            words = {c.name for c in self.spec.columns if c.kind == "linked_text"}
            for number, line in enumerate((data.get(self.spec.lines_key) or [])[: self.grid.model.rowCount()]):
                for name in self.spec.live_columns:
                    value = line.get(name)
                    if value is not None and name not in words:
                        value = Decimal(value)
                    self.grid.model.set_linked(number, name, value)
            self.grid.refresh_totals()

    def show_summary(self, key: str, shown: bool) -> None:
        self._wanted[key] = shown
        visible = shown and key not in self._gone and self.levels.get(key) != "hidden"
        self._summary_form.setRowVisible(self._summary[key], visible)
        if hasattr(self, "summary_title"):  # no heading over nothing
            rows = self._summary.values()
            self.summary_title.setVisible(any(self._summary_form.isRowVisible(label) for label in rows))

    def summary_shown(self, key: str) -> bool:
        return self._summary_form.isRowVisible(self._summary[key])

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
        self.missing.hide()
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
                based_on=self.based_on,
            )

        def action() -> str:
            try:
                saved = write(False)
            except NeedsConfirmation as asked:
                if not self.confirm(asked.warnings):
                    return ""
                saved = write(True)
            self.last_saved = saved
            return f"Saved {self.service.get(saved)['doc_no']}"

        self.run(action)

    def cancel_entry(self) -> None:
        doc_id, reason = self.doc_id, self.form.field("reason").value()
        if doc_id:

            def action() -> str:
                self.service.cancel(doc_id, reason, based_on=self.based_on)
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
            if exc.message == "required":
                self._mark_missing()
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
        on = None
        if any(f.source == "free_looms" for f in self.spec.fields):
            on = date.fromisoformat(str(data["date"])) if data and data.get("date") else self.form.field("date").value()
        for f in self.spec.fields:
            if f.source in PAGE_SOURCES:
                continue  # its page fills it
            if f.kind == "ref":
                widget = self.form.field(f.name)
                assert isinstance(widget, DropdownField)
                chosen = data.get(f.name) if data else widget.value()
                widget.set_options(queries.choices(self.conn, f.source, keep=data.get(f.name) if data else None, on=on))
                widget.set_value(chosen)
        self._busy = was

    def reload(self) -> None:
        self.refresh_options()
        was = self.levels
        self._set_mode()
        if self.doc_id and self.levels != was:
            self.load(self.doc_id)  # a rule changed: a field shown again must get its stored value back
        self.quality_info.refresh()
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
