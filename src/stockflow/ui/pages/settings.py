"""Admin > Settings (PRD Part 14 §10.8, BR-14). Owner only; SettingsService and the server check every value.

Each tab is a list of (setting, label, kind). Save sends only what was changed. Shifts are kept in Masters > Lists.
"""

from __future__ import annotations

import sqlite3
import threading
from collections.abc import Callable
from dataclasses import replace
from pathlib import Path
from typing import Any

from PySide6.QtCore import QBuffer, QByteArray, QIODevice, Qt, Signal
from PySide6.QtGui import QImage, QPixmap, QShowEvent
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QLabel,
    QLineEdit,
    QPlainTextEdit,
    QPushButton,
    QScrollArea,
    QSpinBox,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from stockflow.config import AppPaths
from stockflow.domain import money
from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.session import Session
from stockflow.domain.settings import DEFAULTS, PREFIXES, RETIRED
from stockflow.infrastructure.db.connection import connect
from stockflow.services import backup
from stockflow.services.number_series import device_code, set_device_code
from stockflow.services.settings_service import SettingsService, read

_LOGO_SIZE = (320, 160)  # pixels; the image travels inside the setting, so it is kept small

TEXT, LINES, NUMBER, WHOLE, YES_NO, PAIRS, LIST, LOGO = [
    "text",
    "lines",
    "number",
    "whole",
    "yes_no",
    "pairs",
    "list",
    "logo",
]

Spec = tuple[str, str, Any]  # (setting key, label, kind or the choices)

_TABS: tuple[tuple[str, tuple[Spec, ...]], ...] = (
    ("Factory", (
        ("factory_name", "Factory name", TEXT), ("factory_address", "Address", LINES), ("factory_ntn", "NTN", TEXT),
        ("factory_logo", "Logo", LOGO),
    )),
    ("Yarn and weaving", (
        ("weight_per_bag_lbs", "Weight per bag, if hidden from the user (Pounds)", NUMBER),
        ("weight_tolerance_pct", "Weighed vs bill weight tolerance %", NUMBER),
        ("tana_crimp_pct", "Tana crimp %", NUMBER), ("bana_crimp_pct", "Bana crimp %", NUMBER),
        ("wastage_pct", "Wastage %", NUMBER), ("sizing_wastage_alert_pct", "Sizing wastage alert %", NUMBER),
        ("sizing_open_alert_days", "Sizing open order alert (days)", WHOLE),
        ("bana_wastage_alert_pct", "Bana wastage alert % (per beam)", NUMBER),
        ("bana_wastage_posting", "Bana wastage posted at",
         (("beam_finished", "Beam Finished"), ("doffing", "Doffing"), ("entry", "Daily Production entry"))),
        ("reused_yarn_cost", "Cost of reused yarn", (("source_lot", "Source lot cost"), ("zero", "Zero"))),
        ("efficiency_targets", "Efficiency target % by loom type (type = %)", PAIRS),
        ("loom_rpm_defaults", "Default RPM by loom type (type = rpm)", PAIRS),
        ("pick_rate_unit", "Pick rate unit", (("meter", "Per pick per meter"), ("yard", "Per pick per yard"))),
        ("gsm_alert_pct", "Than weight / GSM alert %", NUMBER),
        ("beam_pickup_alert_pct", "Sized beam weight over yarn alert %", NUMBER),
        ("beam_unwoven_alert_pct", "Beam Finished unwoven alert %", NUMBER),
        ("pick_counter_tolerance_pct", "Pick counter vs meters tolerance %", NUMBER),
        ("doffing_over_length_pct", "Doffing over beam length allowed %", NUMBER),
        ("day_start_hour", "A new entry before this hour is dated yesterday", WHOLE),
    )),
    ("Workers", (
        ("earning_split_method", "Contract earning split",
         (("shift_meters", "By shift meters"), ("equal", "Equal"), ("manual", "Typed by hand"))),
        ("earning_event", "Contract earning event", (("doffing", "At Doffing"), ("production", "At Daily Production"))),
        ("minimum_wage_monthly", "Minimum wage, monthly (Rs)", NUMBER),
        ("advance_approval_above", "Advance needs approval above (Rs)", NUMBER),
        ("advance_limit_per_worker", "Advance limit per worker (Rs)", NUMBER),
        ("working_days_per_month", "Working days per month", WHOLE),
        ("overtime_rate_factor", "Overtime factor", NUMBER),
        ("attendance_day_values", "Days counted per attendance mark (mark = days)", PAIRS),
        ("return_charged_to_weaver", "Charge sales returns to the weaver", YES_NO),
    )),
    ("Sales, processing and money", (
        ("processing_alert_days", "Alert: days at processor", WHOLE),
        ("over_receipt_allowance_pct", "Over-receipt allowance %", NUMBER),
        ("processing_bill_per", "Processing bill per", (("issue", "Issue"), ("receipt", "Receipt"))),
        ("awaiting_dispatch_alert_days", "Awaiting dispatch alert (days)", WHOLE),
        ("overdue_block_days", "Overdue block days (party has none)", WHOLE),
        ("over_limit_action", "New party: over credit limit", (("warn", "Warn"), ("block", "Block"))),
        ("offline_over_limit", "Offline over-limit sale", (("follow_party", "Follow the party"), ("block", "Block"))),
        ("supplier_limit_warn_at_pct", "Warn at this % of a supplier limit (blank: only over)", NUMBER),
        ("sales_tax_pct", "Sales tax % (0: none)", NUMBER),
        ("large_expense_approval_above", "Large expense above (Rs)", NUMBER),
        ("large_expense_action", "Large expense", (("approve", "Needs approval"), ("warn", "Warn only"))),
        ("paid_now_needs_payment_permission", "Paid Now needs the payment right", YES_NO),
        ("overhead_sharing", "Overhead shared for cost by quality", (("meters", "By meters"), ("picks", "By picks"))),
        ("cost_include_beam_day", "Cost Sheet includes per-beam and per-day pay", YES_NO),
        ("opening_stock_closed", "Opening Stock is closed", YES_NO),
        ("unsold_stock_days", "Unsold stock after (days)", WHOLE),
        ("dashboard_pending_exits", "Show the Pending Exits card", YES_NO),
    )),
    ("Display, access and PCs", (
        ("rounding", "Decimal places shown (money, Pounds, meters, pieces)", PAIRS),
        ("label_language", "Labels language", (("en", "English"), ("ur", "Urdu"), ("both", "Both"))),
        ("help_order", "Help order", (("en_first", "English first"), ("ur_first", "Urdu first"))),
        ("manager_edit_own_same_day", "Manager can edit own entries the same day", YES_NO),
        ("log_sensitive_views", "Log who views salary sheets and the Cost Sheet", YES_NO),
        ("cost_fields", "Cost fields hidden without View Costs (one per line)", LIST),
        ("offline_login_days", "Offline sign-in allowed for (days)", WHOLE),
        ("label_width_mm", "Than label width (mm)", NUMBER), ("label_height_mm", "Than label height (mm)", NUMBER),
        ("pc_duties_mode", "PC duties apply", (("off", "Never"), ("offline", "When offline"), ("always", "Always"))),
        ("pc_duties", "PC that enters a document (document = PC code)", PAIRS),
    )),
)  # fmt: skip


def logo_url(path: str) -> str:
    """An image file as a small WebP data: URL."""
    image = QImage(path)
    if image.isNull():
        raise ValidationError("factory_logo", "that file is not an image")
    if image.width() > _LOGO_SIZE[0] or image.height() > _LOGO_SIZE[1]:
        image = image.scaled(*_LOGO_SIZE, Qt.AspectRatioMode.KeepAspectRatio,
                             Qt.TransformationMode.SmoothTransformation)  # fmt: skip
    data = QByteArray()
    buffer = QBuffer(data)
    buffer.open(QIODevice.OpenModeFlag.WriteOnly)
    image.save(buffer, "WEBP", 90)  # type: ignore[call-overload]  # PySide6 wants str here
    return "data:image/webp;base64," + bytes(data.toBase64().data()).decode("ascii")


class _Logo(QWidget):
    def __init__(self) -> None:
        super().__init__()
        self.url = ""
        self.preview = QLabel()
        choose, remove = QPushButton("Choose image"), QPushButton("Remove")
        choose.clicked.connect(self._choose)
        remove.clicked.connect(lambda: self.set_url(""))
        row = QHBoxLayout(self)
        row.setContentsMargins(0, 0, 0, 0)
        for widget in (self.preview, choose, remove):
            row.addWidget(widget)
        row.addStretch(1)

    def set_url(self, url: str) -> None:
        self.url = url
        pixmap = QPixmap()
        if url.startswith("data:") and "," in url:
            pixmap.loadFromData(QByteArray.fromBase64(url.split(",", 1)[1].encode("ascii")))
        self.preview.setPixmap(pixmap)
        if pixmap.isNull():
            self.preview.setText("No logo")

    def _choose(self) -> None:
        path, _ = QFileDialog.getOpenFileName(self, "Logo", "", "Images (*.png *.jpg *.jpeg *.webp)")
        if path:
            try:
                self.set_url(logo_url(path))
            except DomainError as exc:
                self.preview.setText(str(exc))


def _pairs(text: str, key: str) -> dict[str, str]:
    out = {}
    for line in text.splitlines():
        if not line.strip():
            continue
        name, separator, value = line.partition("=")
        if not separator or not name.strip():
            raise ValidationError(key, "write one 'name = value' on each line")
        out[name.strip()] = value.strip()
    return out


def _whole_number(text: str, key: str) -> int:
    if not text.isdigit():
        raise ValidationError(key, "enter whole numbers")
    return int(text)


def _editor(key: str, kind: Any) -> tuple[QWidget, Callable[[Any], None], Callable[[], Any]]:
    """(widget, show a stored value, read the typed value)."""
    if isinstance(kind, tuple):
        box = QComboBox()
        for value, label in kind:
            box.addItem(label, value)
        return box, lambda v: box.setCurrentIndex(max(box.findData(v), 0)), box.currentData
    if kind == YES_NO:
        check = QCheckBox()
        return check, lambda v: check.setChecked(bool(v)), check.isChecked
    if kind == WHOLE:
        spin = QSpinBox()
        spin.setRange(0, 3650)
        return spin, lambda v: spin.setValue(int(v)), spin.value
    if kind == LOGO:
        logo = _Logo()
        return logo, logo.set_url, lambda: logo.url
    if kind in (LINES, PAIRS, LIST):
        area = QPlainTextEdit()
        area.setMaximumHeight(90)
        if kind == LINES:
            return area, lambda v: area.setPlainText(v), lambda: area.toPlainText().strip()
        if kind == LIST:
            return (
                area,
                lambda v: area.setPlainText("\n".join(v)),
                lambda: [x.strip() for x in area.toPlainText().splitlines() if x.strip()],
            )

        def show(value: dict[str, Any]) -> None:
            area.setPlainText("\n".join(f"{k} = {v}" for k, v in value.items()))

        if key == "rounding":
            return area, show, lambda: {
                k: _whole_number(v, key) for k, v in _pairs(area.toPlainText(), key).items()
            }  # fmt: skip
        return area, show, lambda: _pairs(area.toPlainText(), key)
    line = QLineEdit()
    return line, lambda v: line.setText(str(v)), lambda: line.text().strip()


def _paths_of(conn: sqlite3.Connection) -> AppPaths:
    """The folders of the open database: each server has its own (services/server_scope.py)."""
    database = Path(conn.execute("PRAGMA database_list").fetchone()[2])
    return replace(AppPaths.default(), data_dir=database.parent)


class BackupTab(QWidget):
    """This PC's backups (P14-07, P14-11). Restore is done with the app closed: `StockFlow --restore FILE`."""

    finished = Signal(str)

    def __init__(self, conn: sqlite3.Connection) -> None:
        super().__init__()
        self.conn = conn
        paths = _paths_of(conn)
        folder, days = backup.settings(conn, paths.backup_dir)
        self.folder = QLineEdit(str(folder))
        self.days = QSpinBox()
        self.days.setRange(1, 3650)
        self.days.setValue(days)
        keep = QPushButton("Save backup settings")
        keep.clicked.connect(self.keep)
        now = QPushButton("Back up now")
        now.clicked.connect(self.back_up)
        self.message = QLabel("A backup is made every day while the app is open. To restore: StockFlow --restore FILE")
        self.message.setWordWrap(True)
        form = QFormLayout(self)
        form.addRow("Backup folder", self.folder)
        form.addRow("Keep for days", self.days)
        form.addRow(keep, now)
        form.addRow(self.message)
        self.finished.connect(self.message.setText)  # queued from the backup thread

    def keep(self) -> None:
        backup.save_settings(self.conn, self.folder.text(), self.days.value())
        self.message.setText("Saved")

    def back_up(self) -> None:
        self.keep()
        paths = _paths_of(self.conn)
        source = paths.db_path
        folder, days = backup.settings(self.conn, paths.backup_dir)
        self.message.setText("Backing up...")

        def work() -> None:
            conn = connect(source)
            try:
                text = f"Saved {backup.make(conn, folder, paths.attachments_dir)}"
                backup.prune(folder, days)
            except (OSError, sqlite3.Error, RuntimeError) as exc:
                text = f"Backup failed: {exc}"
            finally:
                conn.close()
            self.finished.emit(text)

        threading.Thread(target=work, daemon=True).start()


class ThisPcTab(QWidget):
    """The code in this PC's entry numbers (BE-A-0045), so two PCs that are offline never take the same one."""

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.code = QLineEdit(device_code(conn))
        self.code.setMaxLength(4)
        self.keep_btn = QPushButton("Save PC code")
        self.keep_btn.clicked.connect(self.keep)
        self.keep_btn.setEnabled(session.role == "owner")
        self.message = QLabel(
            "Give every PC its own code, for example A and B. Without one, two PCs working without internet "
            "can use the same number, and the server refuses the second entry."
        )
        self.message.setWordWrap(True)
        form = QFormLayout(self)
        form.addRow("PC code", self.code)
        form.addRow(self.keep_btn)
        form.addRow(self.message)

    def keep(self) -> None:
        try:
            set_device_code(self.conn, self.session, self.code.text())
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        self.code.setText(device_code(self.conn))
        self.message.setText("Saved. New entries on this PC use this code.")


class SettingsPage(QWidget):
    saved = Signal()

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.service = SettingsService(conn, session)
        self.editors: dict[str, tuple[Callable[[Any], None], Callable[[], Any]]] = {}
        self.shown: dict[str, Any] = {}

        self.tabs = QTabWidget()
        for title, specs in _TABS:
            page = QWidget()
            form = QFormLayout(page)
            for key, label, kind in specs:
                widget, show, value = _editor(key, kind)
                self.editors[key] = (show, value)
                form.addRow(label, widget)
            if title == "Yarn and weaving":
                form.addRow(QLabel("Shifts and their hours are in Masters > Lists."))
            area = QScrollArea()
            area.setWidget(page)
            area.setWidgetResizable(True)
            self.tabs.addTab(area, title)

        # Number series (P12-03): a new prefix applies to documents numbered after it; saved numbers never change.
        self.prefixes = QTableWidget(len(PREFIXES), 2)
        self.prefixes.setHorizontalHeaderLabels(["Document", "Prefix"])
        self.prefixes.horizontalHeader().setStretchLastSection(True)
        self.prefixes.verticalHeader().hide()
        self.tabs.addTab(self.prefixes, "Number series")
        self.tabs.addTab(BackupTab(conn), "Backup")
        self.this_pc = ThisPcTab(conn, session)
        self.tabs.addTab(self.this_pc, "This PC")

        self.save_btn = QPushButton("Save changes")
        self.save_btn.setProperty("primary", True)
        self.save_btn.clicked.connect(self.save)
        self.save_btn.setEnabled(session.role == "owner" and session.permissions.can("admin.settings", "edit"))
        self.message = QLabel()
        self.message.setWordWrap(True)
        layout = QVBoxLayout(self)
        layout.addWidget(self.tabs, 1)
        layout.addWidget(self.message)
        layout.addWidget(self.save_btn)

    def reload(self) -> None:
        for key, (show, value) in self.editors.items():
            stored = self.service.stored(key)
            show(stored)
            try:
                self.shown[key] = value()  # compared on Save, so an untouched field is never sent
            except DomainError:
                self.shown[key] = stored
        current = self.service.stored("number_prefixes")
        for row, key in enumerate(DEFAULTS["number_prefixes"]):
            name = QTableWidgetItem(key.replace("_", " ").title() + (" (retired)" if key in RETIRED else ""))
            name.setData(Qt.ItemDataRole.UserRole, key)
            name.setFlags(Qt.ItemFlag.ItemIsEnabled)
            prefix = QTableWidgetItem(current[key])
            if key in RETIRED:
                prefix.setFlags(Qt.ItemFlag.ItemIsEnabled)
            self.prefixes.setItem(row, 0, name)
            self.prefixes.setItem(row, 1, prefix)
        self.shown["number_prefixes"] = current

    def typed_prefixes(self) -> dict[str, str]:
        out = {}
        for row in range(self.prefixes.rowCount()):
            name, prefix = self.prefixes.item(row, 0), self.prefixes.item(row, 1)
            assert name is not None and prefix is not None  # reload fills every row
            out[name.data(Qt.ItemDataRole.UserRole)] = prefix.text().strip()
        return out

    def save(self) -> None:
        done, problems = 0, []
        readers = {key: value for key, (_, value) in self.editors.items()}
        readers["number_prefixes"] = self.typed_prefixes
        for key, value in readers.items():
            try:
                new = value()
                if new == self.shown.get(key):
                    continue
                self.service.set(key, new)
                self.shown[key] = new
                done += 1
            except DomainError as exc:
                problems.append(str(exc))
        money.set_places(read(self.conn, "rounding"))
        note = f"{done} setting{'' if done == 1 else 's'} saved."
        self.message.setText("\n".join([note, *problems]))
        if done:
            self.saved.emit()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)
