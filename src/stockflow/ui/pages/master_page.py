"""One screen for every master: grid on the left, form on the right. Click a row to edit it."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QGroupBox,
    QHBoxLayout,
    QLabel,
    QMessageBox,
    QPushButton,
    QScrollArea,
    QTableView,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain import pay
from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.money import display, to_decimal
from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.detail_service import Ref
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import Locks, hidden
from stockflow.services.masters import Field, Master, MasterService
from stockflow.services.party_service import RATES, may_set_rate
from stockflow.services.rates import quality_rates
from stockflow.ui.attach_photo import AttachPhoto
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.forms import (
    CalcField,
    CheckField,
    DateField,
    DropdownField,
    Form,
    LinesField,
    LinesText,
    LinkedField,
    MultiField,
    NumberField,
    OptionalDateField,
    ShiftWeaversField,
    TextField,
)
from stockflow.ui.forms import Field as Widget
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import DetailView, rows_of, show_detail
from stockflow.ui.pages.master_layout import HINTS, LAYOUTS
from stockflow.ui.responsive import StackingSplitter
from stockflow.ui.rows_model import RowsModel

_PLACES = {"total_ends": 0, "picks_per_m": 0, "gsm": 0, "yarn_lbs_m": 4, "rpm": 0}  # other amounts show 2 places
_LEDGER_TAGS = {  # columns worked out from a book, only for a role that may open it
    "ledger": "finance.party_ledger",
    "ledger_book": "finance.cash_bank_book",
    "stock": "inventory.grey_cloth_stock",
}

# read-only calculated fields under a form: (name, label, places)
_CALCS = {
    "quality": (
        ("total_ends", "Total Ends", 0),
        ("reed_width", "Reed Width (in)", 2),
        ("tana_lbs_m", "Tana Pounds per meter", 4),
        ("bana_lbs_m", "Bana Pounds per meter", 4),
        ("yarn_lbs_m", "Yarn per meter incl. wastage", 4),
        ("picks_per_m", "Picks per meter", 0),
        ("gsm", "GSM", 0),
    ),
}


_LIST_EXTRAS = {
    "hours": "shift",
    "sale_rate_pct": "grade",
    "disposal_action": "waste_type",
    "lot_no_required": "yarn_type",
}
# employee fields of one pay type only; a v2 type shows its saved rate
_PAY_EXTRAS = {
    "rate": ("Salary", *pay.OLD_PAY_TYPES),
    "working_days": ("Salary",),
    "ot_factor": ("Salary",),
    "contract_basis": ("Contract",),
    "rate_override": ("Contract",),
}
# what a blank dropdown means; a field not named here has no blank entry unless it is a "ref"
_BLANKS = {"disposal_action": "", "contract_basis": "", "pay_cycle": "", "grade": "All grades", "loom_type": "All"}


def _number(value: Any) -> bool:
    try:
        to_decimal(value, "value")
    except ValidationError:
        return False
    return True


class MasterPage(QWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        master: Master,
        service: MasterService | None = None,
        *,
        store: Path | None = None,
    ) -> None:
        super().__init__()
        self.conn, self.session, self.master = conn, session, master
        self.service = service or MasterService(conn, session, master)
        can = session.permissions.can
        self.can_add, self.can_edit = can(master.perm, "add"), can(master.perm, "edit")
        self.record_id: str | None = None
        self.levels: dict[str, str] = {}  # field rules of the form as it stands: "hidden" or "view"
        self._loading = False

        self.model = RowsModel(self._columns(), self._fetch)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._clicked)
        self.table.activated.connect(self._clicked)  # Enter
        self.detail: DetailView | None = None

        help = ScreenHelp(conn, session, master.entity)
        HelpHeader(self.table, help, ["active" if k == "active_text" else k for k, _ in self._columns()])
        self.list_view = ListView(
            self.table,
            title=master.title,
            gone=lambda: hidden(self.service.conn, session, master.entity),
            names={"active_text": "active"},
            filters=("active_text",),
            totals=[c[0] for c in master.columns if len(c) > 2 and c[2] in _LEDGER_TAGS],
            numbers=(*_PLACES, "rate"),
        )
        self.form = Form(help)
        self.warnings: QLabel | None = None  # normal-range warnings (quality)
        for f in master.fields:
            if f.name != "active" and self.service.visible(f):
                self.form.add(f.name, f.label, self._widget(f))
        self._add_extras()
        self._arrange()
        self.photo = AttachPhoto(store) if master.photo and store else None

        self.save_btn = QPushButton("Save")
        self.save_btn.setProperty("primary", True)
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
        legend = QLabel(
            '<span style="color:#b00020">*</span> Required &nbsp;·&nbsp; Optional: can be left empty'
            " &nbsp;·&nbsp; Auto: calculated by StockFlow"
        )
        legend.setObjectName("legend")
        legend.setWordWrap(True)
        inner.addWidget(legend)
        inner.addWidget(self.form)
        if self.photo:
            inner.addWidget(self.photo)
        if self.warnings:
            inner.addWidget(self.warnings)
        self.missing = QLabel()
        self.missing.setObjectName("missing")
        self.missing.setWordWrap(True)
        self.missing.hide()
        inner.addStretch(1)  # a short form stays at the top instead of spreading out
        self.box = box
        scroll = QScrollArea()
        scroll.setWidget(box)
        scroll.setWidgetResizable(True)
        self.form_box = QWidget()  # the fields scroll; the missing list and Save stay in view on a small screen
        side = QVBoxLayout(self.form_box)
        side.setContentsMargins(0, 0, 0, 0)
        side.addWidget(scroll, 1)
        side.addWidget(self.missing)
        side.addLayout(buttons)
        self.form_box.setMinimumWidth(340)

        split = StackingSplitter()
        split.addWidget(self.list_view)
        split.addWidget(self.form_box)
        split.setStretchFactor(0, 1)
        split.setSizes([640, 420])
        QHBoxLayout(self).addWidget(split)
        if not (self.can_add or self.can_edit):  # buttons a role cannot use are not shown
            self.form_box.hide()
        self.new()
        self.model.reload()

    def _arrange(self) -> None:
        layout = LAYOUTS.get(self.master.entity)
        if layout is None:
            return
        collapsed = []
        required = {f.name for f in self.master.fields if f.required}
        if self.master.entity == "list_item":
            required.add("hours")  # shown only for a shift, which needs them
        if layout.advanced:
            kind = "field" if required & set(layout.advanced) else "optional field"
            collapsed.append((layout.advanced_title, kind, layout.advanced))
        if layout.calculated:
            collapsed.append(("Calculated values", "value", layout.calculated))
        self.form.arrange(layout.sections, collapsed)
        advanced = set(layout.advanced)
        for name, field in [(n, self.form.field(n)) for n in self.form.values()]:
            if name in required:
                self.form.mark(name, "*", "required")
            elif isinstance(field, (CalcField, LinkedField, LinesText)) or name == "quality_name":
                self.form.mark(name, "Auto", "muted")
            elif name not in advanced:
                self.form.mark(name, "Optional", "muted")
            hint = HINTS.get(f"{self.master.entity}.{name}", HINTS.get(name))
            if hint and hasattr(field.editor, "setPlaceholderText"):
                field.editor.setPlaceholderText(hint)
            if isinstance(field, (NumberField, DateField)):
                field.narrow(200)
            elif isinstance(field, (CalcField, LinkedField)) or name == "quality_name":
                field.editor.setMinimumWidth(190)  # wide enough for the name of a recipe and for the hint

    def _missing_required(self, fields: list[Field]) -> list[str]:
        """Mark every empty required field at once, instead of one refusal at a time."""
        labels = []
        for f in fields:
            empty = self.form.field(f.name).value() in (None, "", [])
            if f.required and empty and self.levels.get(f.name) is None:
                self.form.show_error(ValidationError(f.name, "required"))
                labels.append(f.label)
        return labels

    # -- grid -------------------------------------------------------------------------------------------------
    def _columns(self) -> list[tuple[str, str]]:
        permissions = self.session.permissions
        shown = []
        gone = hidden(self.service.conn, self.session, self.master.entity)
        for column in self.master.columns:
            if column[0] in gone:
                continue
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
            for f in self.master.fields:  # the grid shows names and plain text, never ids or lists
                value = row.get(f.name)
                if f.kind == "ref" and value:
                    row[f.name] = self._ref_name(f, value)
                elif f.kind in ("multi", "lines") and isinstance(value, list):
                    row[f.name] = ", ".join(value)
            row["active_text"] = "Yes" if row["active"] else "No"
            if self.master.code == "party_code" and not row.get("party_code"):
                row["party_code"] = "Waiting for sync"  # the server issues it
            for key, places in _PLACES.items():
                if isinstance(row.get(key), Decimal):
                    row[key] = display(row[key], places)
            if isinstance(row.get("rate"), Decimal):
                row["rate"] = f"{row['rate']:,f}"  # a pick rate has more than 2 places
        return rows

    def _ref_name(self, f: Field, record_id: str) -> str:
        column = masters.MASTERS_NAME[f.ref]
        sql = f"SELECT {column} FROM {f.ref} WHERE id=?"  # noqa: S608
        found = self.conn.execute(sql, (record_id,)).fetchone()
        return str(found[0]) if found else ""

    def _clicked(self, index: QModelIndex) -> None:
        """The row's Detail View (Part 4 §4.1); its Edit button fills the form."""
        entity = self.master.entity
        show_detail(
            self,
            self.conn,
            self.session,
            rows_of(self.model, lambda row: Ref(entity, row["id"])),
            index.row(),
            edit=lambda ref: self.load(ref.id),
            can_edit=lambda ref: ref.kind == entity and self.can_edit,
        )

    # -- form -------------------------------------------------------------------------------------------------
    def _options(self, f: Field) -> list[tuple[Any, str]]:
        if f.name == "linked_user_id":
            return [(None, ""), *masters.known_users(self.conn)]
        blank = [("", _BLANKS[f.name])] if f.name in _BLANKS and not f.required else []
        if f.kind == "list":
            return [*blank, *masters.list_options(self.conn, f.ref)]
        if f.ref:
            all_of = "All qualities" if self.master.entity == "rate_card" else ""
            return [(None, all_of), *masters.options(self.conn, f.ref)]
        choices = f.choices
        if f.name == "pay_type":  # v2 types are only shown for who has one; Contract only while switched on
            choices = tuple(t for t in pay.PAY_TYPES if t != "Contract" or is_on(self.conn, "contract_pay"))
        return [*blank, *(c if isinstance(c, tuple) else (c, c) for c in choices)]

    def _widget(self, f: Field) -> Widget:
        if f.kind in ("number", "int", "signed"):
            return NumberField()
        if f.kind == "multi":
            return MultiField(list(f.choices))
        if f.kind == "lines":
            return LinesField()
        if f.kind == "weavers":
            return ShiftWeaversField(lambda keep: masters.weaver_choices(self.conn, keep))
        if f.kind == "date":
            return DateField() if f.name == "opening_date" and self.master.entity == "account" else OptionalDateField()
        if f.kind == "bool":
            return CheckField()
        if f.kind in ("choice", "ref", "list"):
            return DropdownField(self._options(f))
        return TextField()

    def _add_extras(self) -> None:
        entity = self.master.entity
        if entity == "list_item":
            self.form.set_visible("code", False)  # fixed by the service
            self.form.field("kind").changed.connect(self._kind_chosen)
        for name, label, places in _CALCS.get(entity, ()):
            self.form.add(name, label, CalcField(self._derived(name), places))
        if entity == "quality":
            per_day = CalcField(lambda values: masters.expected_per_day(self.conn, values.get("ppi")))
            self.form.add("expected_m_day", "Expected Meters per Day (24h)", per_day)
            self.form.add("contract_rate", "Contract Rates", LinesText())  # read only, from the Rate Card (PY-03)
            if "latest_cost" not in hidden(self.conn, self.session, entity):
                self.form.add("latest_cost", "Latest Cost per Meter", LinkedField())  # from the Cost Sheet (5.12)
            self.warnings = QLabel()
            self.warnings.setWordWrap(True)
            self.form.changed.connect(self._warn)
        if entity == "employee" and "pay_type" in self.form:
            self.form.field("pay_type").changed.connect(self._pay_chosen)
        if entity == "loom":
            preview = DropdownField(masters.options(self.conn, "quality"))
            self.form.add("preview_quality", "Speed for Quality", preview)
            self.form.add("max_m_hour", "Max Meters per Hour", CalcField(self._speed("max_m_hour"), 2))
            self.form.add(
                "expected_m_day", "Expected Meters per Day (shift hours)", CalcField(self._speed("expected_m_day"), 1)
            )
            self.form.field("loom_type").changed.connect(self._type_chosen)

    def _derived(self, name: str) -> Callable[[dict[str, Any]], Any]:
        return lambda values: masters.quality_values(values).get(name)

    def _speed(self, name: str) -> Callable[[dict[str, Any]], Any]:
        return lambda values: masters.loom_speed(self.conn, values, values.get("preview_quality")).get(name)

    def _warn(self) -> None:
        assert self.warnings
        found = masters.quality_warnings({n: v for n, v in self.form.values().items() if _number(v)})
        self.warnings.setText("Check: " + "; ".join(found) if found else "")

    def _type_chosen(self) -> None:
        loom_type = self.form.field("loom_type").value()
        if self._loading or not loom_type:
            return
        for key, value in masters.loom_defaults(self.conn, loom_type).items():
            if key in self.form:
                self.form.field(key).set_value(value)

    def _kind_chosen(self) -> None:
        kind = self.form.field("kind").value()
        for name, owner in _LIST_EXTRAS.items():
            if self.service.visible(next(f for f in self.master.fields if f.name == name)):
                self.form.set_visible(name, kind == owner)
        if kind != "yarn_type" and "lot_no_required" in self.form:
            self.form.field("lot_no_required").set_value(False)

    def _pay_chosen(self) -> None:
        pay_type = self.form.field("pay_type").value()
        for name, types in _PAY_EXTRAS.items():
            if name in self.form:
                self.form.set_visible(name, pay_type in types)

    def _lock_fields(self) -> None:
        for name in masters.RATE_FIELDS.get(self.master.entity, ()):
            if name in self.form:
                allowed = may_set_rate(self.service.conn, self.session, name, self.master.entity)
                self.form.field(name).editor.setReadOnly(not allowed)
        permissions = self.session.permissions
        if self.master.entity == "employee":
            if "rate_override" in self.form:
                self.form.field("rate_override").editor.setReadOnly(self.session.role != "owner")
            if not permissions.can("finance.manual_ledger", "add"):
                for name in ("opening_balance", "opening_date", "opening_reason"):
                    self.form.set_visible(name, False)
        if self.master.entity != "party":
            return
        if "credit_limit" in self.form and not permissions.can("masters.credit_limits", "edit"):
            self.form.field("credit_limit").editor.setReadOnly(True)
        for name, _label in RATES:
            if name in self.form:
                allowed = may_set_rate(self.service.conn, self.session, name)
                self.form.field(name).editor.setReadOnly(not allowed)
        if not permissions.can("finance.manual_ledger", "add"):
            for name in ("opening_balance", "opening_side", "opening_date", "opening_reason"):
                self.form.set_visible(name, False)

    def _typed_fields(self) -> list[Field]:
        """The fields this person can actually set on this screen."""
        out = []
        for f in self.master.fields:
            if f.name == "active" or f.name not in self.form or not self.service.visible(f):
                continue
            if f.name in self.levels:  # hidden or View only: the service keeps the stored value
                continue
            widget = self.form.field(f.name)
            locked = isinstance(widget, TextField) and widget.editor.isReadOnly()
            # not widget.isHidden(): a field in a closed group is still the person's to set
            if self.form.isRowVisible(f.name) and not locked:
                out.append(f)
        return out

    def _set_mode(self) -> None:
        editing = self.record_id is not None
        self.levels = Locks(self.conn, self.session, self.master.entity, {} if editing else None).levels
        self.form.lock(self.levels)
        self._lock_fields()
        if self.master.entity == "list_item":
            self.form.field("kind").editor.setEnabled(not editing)  # an item never changes its list
            self._kind_chosen()
        if self.master.entity == "employee":
            if "pay_type" in self.form:
                self._pay_chosen()
            for name in ("effective_date", "opening_reason"):  # asked only when a saved record changes
                self.form.set_visible(
                    name,
                    editing
                    and (name != "opening_reason" or self.session.permissions.can("finance.manual_ledger", "add")),
                )
        self.box.setTitle("Edit" if editing else "New")
        self.save_btn.setVisible(self.can_edit if editing else self.can_add)
        self.active_btn.setVisible(editing and self.can_edit)
        if self.master.entity == "party" and self.session.permissions.can("finance.manual_ledger", "add"):
            self.form.set_visible("opening_reason", editing)

    def new(self) -> None:
        self.record_id = None
        self.form.expand(False)
        self.missing.hide()
        if self.photo:
            self.photo.clear()
        self._loading = True
        for f in self.master.fields:
            if f.name != "active" and f.name in self.form and self.service.visible(f):
                widget = self.form.field(f.name)
                value = masters.default_of(self.conn, f)
                if isinstance(widget, DateField) and not isinstance(widget, OptionalDateField):
                    value = value or date.today()
                widget.set_value(value)
        if "contract_rate" in self.form:  # a new quality already has the "All qualities" rates
            allowed = masters.may_see_rates(self.conn, self.session)
            self._show_rates(quality_rates(self.conn, None, date.today()) if allowed else None)
        self._loading = False
        self.form.clear_errors()
        self.form.recalculate()
        self._set_mode()

    def _show_rates(self, text: str | None) -> None:
        """None: Contract pay is off or the user may not see rates, so there is no row."""
        self.form.field("contract_rate").set_value(text)
        self.form.set_visible("contract_rate", text is not None)

    def load(self, record_id: str) -> None:
        row = self.service.get(record_id)
        self.record_id = record_id
        self.form.expand(False)
        self.missing.hide()
        if self.photo:
            self.photo.clear()
        self._loading = True
        for f in self.master.fields:
            if f.name == "active" or f.name not in self.form or not self.service.visible(f):
                continue
            widget, value = self.form.field(f.name), row.get(f.name)
            if f.kind == "date" and value:
                value = date.fromisoformat(value)
            if value and isinstance(widget, DropdownField) and widget.editor.findData(value) < 0:
                # deactivated since, or a v2 value: still shown
                text = self._ref_name(f, value) if f.kind == "ref" else str(value)
                widget.editor.addItem(text, value)
            widget.set_value(value)
        if "contract_rate" in self.form:
            self._show_rates(row.get("contract_rate"))
        self._loading = False
        self.form.clear_errors()
        self.form.recalculate()
        self.active_btn.setText("Deactivate" if row["active"] else "Reactivate")
        self._set_mode()

    def save(self) -> None:
        fields = self._typed_fields()
        if any(getattr(self.form.field(f.name), "invalid", False) for f in fields):
            return  # already marked beside the field
        if self.photo and self.photo.busy:
            return
        self.form.clear_errors()
        missing = self._missing_required(fields)
        self.missing.setText(f"Fill in: {', '.join(missing)}" if missing else "")
        self.missing.setVisible(bool(missing))
        if missing:
            return
        data = {f.name: self.form.field(f.name).value() for f in fields}
        record_id = self.record_id
        photo = {"photo": self.photo.file} if self.photo and self.photo.file else {}  # the party service takes none
        self._run(
            lambda: self.service.update(record_id, data, **photo) if record_id else self.service.create(data, **photo)
        )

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
        lists = [
            (f.name, self._options(f))
            for f in self.master.fields
            if (f.ref or f.name in ("linked_user_id", "pay_type")) and f.name in self.form
        ]
        if self.master.entity == "loom":
            lists.append(("preview_quality", masters.options(self.conn, "quality")))
        self._loading = True
        for name, options in lists:
            widget = self.form.field(name)
            assert isinstance(widget, DropdownField)
            chosen = widget.value()
            text = widget.editor.currentText()
            widget.set_options(options)
            if chosen and widget.editor.findData(chosen) < 0:
                widget.editor.addItem(text, chosen)  # deactivated or v2: stays chosen
            widget.set_value(chosen)
        for f in self.master.fields:
            if f.kind == "weavers" and f.name in self.form and self.service.visible(f):  # new weavers and shifts appear
                shifts = self.form.field(f.name)
                shifts.set_value(shifts.value())
        self._loading = False

    def reload(self) -> None:
        self.refresh_options()
        was = self.levels
        self._set_mode()
        if self.record_id and self.levels != was:
            self.load(self.record_id)  # a rule changed: a field shown again must get its stored value back
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.refresh_options()
        self.model.reload()
        super().showEvent(event)
