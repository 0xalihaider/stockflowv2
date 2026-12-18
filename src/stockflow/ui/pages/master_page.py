"""One screen for every master: grid on the left, form on the right. Click a row to edit it."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.masters import Field, Master, MasterService
from stockflow.ui.forms import (
    CalcField,
    CheckField,
    DateField,
    DropdownField,
    Form,
    LinkedField,
    MultiField,
    NumberField,
    OptionalDateField,
    TextField,
)
from stockflow.ui.forms import Field as Widget
from stockflow.ui.rows_model import RowsModel

_PLACES = {"total_ends": 0, "gsm": 0, "yarn_lbs_m": 4, "rpm": 0}  # other amounts show 2 places
_LEDGER_TAGS = {"ledger": "finance.party_ledger", "ledger_book": "finance.cash_bank_book"}

# read-only calculated fields under a form: (name, label, places)
_CALCS = {
    "quality": (
        ("total_ends", "Total Ends", 0),
        ("reed_width", "Reed Width (in)", 2),
        ("tana_lbs_m", "Tana lbs per meter", 4),
        ("bana_lbs_m", "Bana lbs per meter", 4),
        ("yarn_lbs_m", "Yarn per meter incl. wastage", 4),
        ("gsm", "GSM", 0),
    ),
}


class MasterPage(QWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        master: Master,
        service: MasterService | None = None,
    ) -> None:
        super().__init__()
        self.conn, self.session, self.master = conn, session, master
        self.service = service or MasterService(conn, session, master)
        can = session.permissions.can
        self.can_add, self.can_edit = can(master.perm, "add"), can(master.perm, "edit")
        self.record_id: str | None = None
        self._loading = False

        self.model = RowsModel(self._columns(), self._fetch)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._clicked)

        self.form = Form()
        for f in master.fields:
            if f.name != "active" and self.service.visible(f):
                self.form.add(f.name, f.label, self._widget(f))
        self._add_extras()
        self._lock_fields()

        self.save_btn = QPushButton("Save")
        self.save_btn.clicked.connect(self.save)
        self.new_btn = QPushButton("New")
        self.new_btn.clicked.connect(self.new)
        self.active_btn = QPushButton("Deactivate")
        self.active_btn.clicked.connect(self.toggle_active)
        buttons = QHBoxLayout()
        for button in (self.save_btn, self.new_btn, self.active_btn):
            buttons.addWidget(button)
        box = QGroupBox()
        inner = QVBoxLayout(box)
        inner.addWidget(self.form)
        inner.addLayout(buttons)
        self.box = box
        self.form_box = QScrollArea()
        self.form_box.setWidget(box)
        self.form_box.setWidgetResizable(True)
        self.form_box.setMinimumWidth(420)

        layout = QHBoxLayout(self)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.form_box)
        if not (self.can_add or self.can_edit):  # buttons a role cannot use are not shown
            self.form_box.hide()
        self.new()
        self.model.reload()

    # -- grid -------------------------------------------------------------------------------------------------
    def _columns(self) -> list[tuple[str, str]]:
        permissions = self.session.permissions
        shown = []
        for column in self.master.columns:
            tag = column[2] if len(column) > 2 else ""
            if tag in _LEDGER_TAGS:
                if not permissions.can(_LEDGER_TAGS[tag]):
                    continue
            elif tag and not permissions.has_flag(tag):
                continue
            shown.append((column[0], column[1]))
        return [*shown, ("active_text", "Active"), ("sync_state", "Sync")]

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        rows = self.service.list_page(offset, limit, active_only=False)
        for row in rows:
            row["active_text"] = "Yes" if row["active"] else "No"
            for key, places in _PLACES.items():
                if isinstance(row.get(key), Decimal):
                    row[key] = display(row[key], places)
            if isinstance(row.get("rate"), Decimal):
                row["rate"] = f"{row['rate']:,f}"  # a pick rate has more than 2 places
        return rows

    def _clicked(self, index: QModelIndex) -> None:
        if self.can_edit:
            self.load(self.model.row(index.row())["id"])

    # -- form -------------------------------------------------------------------------------------------------
    def _options(self, f: Field) -> list[tuple[Any, str]]:
        if f.name == "linked_user_id":
            return [(None, ""), *masters.known_users(self.conn)]
        if f.ref:
            where = "AND job='Weaver'" if f.name == "default_weaver_id" else ""
            return [(None, ""), *masters.options(self.conn, f.ref, where=where)]
        return [c if isinstance(c, tuple) else (c, c) for c in f.choices]

    def _widget(self, f: Field) -> Widget:
        if f.kind in ("number", "int"):
            return NumberField()
        if f.kind == "multi":
            return MultiField(list(f.choices))
        if f.kind == "date":
            return DateField() if f.name == "opening_date" and self.master.entity == "account" else OptionalDateField()
        if f.kind == "bool":
            return CheckField()
        if f.kind in ("choice", "ref"):
            return DropdownField(self._options(f))
        return TextField()

    def _add_extras(self) -> None:
        entity = self.master.entity
        for name, label, places in _CALCS.get(entity, ()):
            self.form.add(name, label, CalcField(self._derived(name), places))
        if entity == "quality":
            self.form.add("latest_cost", "Latest Cost per Meter", LinkedField())  # from the Cost Sheet (5.12)
        if entity == "loom":
            preview = DropdownField(masters.options(self.conn, "quality"))
            self.form.add("preview_quality", "Speed for Quality", preview)
            self.form.add("max_m_hour", "Max Meters per Hour", CalcField(self._speed("max_m_hour"), 2))
            self.form.add("expected_m_day", "Expected Meters per Day", CalcField(self._speed("expected_m_day"), 1))
            self.form.field("loom_type").changed.connect(self._type_chosen)

    def _derived(self, name: str) -> Callable[[dict[str, Any]], Any]:
        return lambda values: masters.quality_values(values).get(name)

    def _speed(self, name: str) -> Callable[[dict[str, Any]], Any]:
        return lambda values: masters.loom_speed(self.conn, values, values.get("preview_quality")).get(name)

    def _type_chosen(self) -> None:
        loom_type = self.form.field("loom_type").value()
        if self._loading or not loom_type:
            return
        for key, value in masters.loom_defaults(self.conn, loom_type).items():
            self.form.field(key).set_value(value)

    def _lock_fields(self) -> None:
        if self.master.entity != "party":
            return
        permissions = self.session.permissions
        if not permissions.can("masters.credit_limits", "edit"):
            self.form.field("credit_limit").editor.setReadOnly(True)
        if not permissions.can("finance.manual_ledger", "add"):
            for name in ("opening_balance", "opening_side", "opening_date", "opening_reason"):
                self.form.set_visible(name, False)

    def _typed_fields(self) -> list[Field]:
        """The fields this person can actually set on this screen."""
        out = []
        for f in self.master.fields:
            if f.name == "active" or not self.service.visible(f):
                continue
            widget = self.form.field(f.name)
            locked = isinstance(widget, TextField) and widget.editor.isReadOnly()
            if not (widget.isHidden() or locked):
                out.append(f)
        return out

    def _set_mode(self) -> None:
        editing = self.record_id is not None
        self.box.setTitle("Edit" if editing else "New")
        self.save_btn.setVisible(self.can_edit if editing else self.can_add)
        self.active_btn.setVisible(editing and self.can_edit)
        if self.master.entity == "party" and self.session.permissions.can("finance.manual_ledger", "add"):
            self.form.set_visible("opening_reason", editing)

    def new(self) -> None:
        self.record_id = None
        self._loading = True
        for f in self.master.fields:
            if f.name != "active" and self.service.visible(f):
                widget = self.form.field(f.name)
                value = masters.default_of(self.conn, f)
                if isinstance(widget, DateField) and not isinstance(widget, OptionalDateField):
                    value = value or date.today()
                widget.set_value(value)
        self._loading = False
        self.form.clear_errors()
        self.form.recalculate()
        self._set_mode()

    def load(self, record_id: str) -> None:
        row = self.service.get(record_id)
        self.record_id = record_id
        self._loading = True
        for f in self.master.fields:
            if f.name == "active" or not self.service.visible(f):
                continue
            widget, value = self.form.field(f.name), row.get(f.name)
            if f.kind == "date" and value:
                value = date.fromisoformat(value)
            widget.set_value(value)
        self._loading = False
        self.form.clear_errors()
        self.form.recalculate()
        self.active_btn.setText("Deactivate" if row["active"] else "Reactivate")
        self._set_mode()

    def save(self) -> None:
        fields = self._typed_fields()
        if any(getattr(self.form.field(f.name), "invalid", False) for f in fields):
            return  # already marked beside the field
        self.form.clear_errors()
        data = {f.name: self.form.field(f.name).value() for f in fields}
        record_id = self.record_id
        self._run(lambda: self.service.update(record_id, data) if record_id else self.service.create(data))

    def toggle_active(self) -> None:
        record_id = self.record_id
        if record_id:
            self._run(lambda: self.service.set_active(record_id, not self.service.get(record_id)["active"]))

    def _run(self, action: Callable[[], object]) -> None:
        self.save_btn.setEnabled(False)  # no double submit
        self.active_btn.setEnabled(False)
        try:
            action()
        except ValidationError as exc:
            if not self.form.show_error(exc):
                QMessageBox.warning(self, "Cannot save", str(exc))
            return
        except DomainError as exc:
            QMessageBox.warning(self, "Cannot save", str(exc))
            return
        finally:
            self.save_btn.setEnabled(True)
            self.active_btn.setEnabled(True)
        self.new()
        self.model.reload()

    # -- refresh ----------------------------------------------------------------------------------------------
    def refresh_options(self) -> None:
        """New records elsewhere appear in the dropdowns; what is chosen stays chosen."""
        lists = [(f.name, self._options(f)) for f in self.master.fields if f.ref or f.name == "linked_user_id"]
        if self.master.entity == "loom":
            lists.append(("preview_quality", masters.options(self.conn, "quality")))
        self._loading = True
        for name, options in lists:
            widget = self.form.field(name)
            assert isinstance(widget, DropdownField)
            chosen = widget.value()
            widget.set_options(options)
            widget.set_value(chosen)
        self._loading = False

    def reload(self) -> None:
        self.refresh_options()
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.refresh_options()
        self.model.reload()
        super().showEvent(event)
