"""The one Detail View window every list opens (PRD Part 4 §4.1). Read only; buttons hand the work back."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import replace
from html import escape
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt, QUrl, Signal
from PySide6.QtGui import QDesktopServices, QPdfWriter, QPixmap, QTextDocument
from PySide6.QtWidgets import (
    QAbstractItemView,
    QDialog,
    QFileDialog,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QPushButton,
    QScrollArea,
    QTableWidget,
    QTableWidgetItem,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.domain.units import WEIGHT_UNITS
from stockflow.services import detail_service, receipts, share_service, view_log
from stockflow.services.detail_service import DOCUMENT, Detail, Layout, Link, Ref, Table
from stockflow.services.ops import TYPES, DocumentService
from stockflow.sync.engine import AuthRequired, OtherUser, TransientError
from stockflow.ui.field_help import HelpHeader, ScreenHelp, row_help
from stockflow.ui.share_dialog import ShareDialog
from stockflow.ui.workers import run_in_background

_BAND = "background: #b71c1c; color: white; font-weight: bold; padding: 6px; border: 2px solid red;"


def layout_of(doc_type: str) -> Layout:
    """The entry form's order and labels."""
    from stockflow.ui.pages.operations import SPECS  # here: the pages import this module

    spec = SPECS.get(doc_type)
    if spec is None:
        return Layout()
    fields = {f.name: f.label for f in spec.fields} | dict(spec.summary)
    numbers = {f.name for f in spec.fields if f.kind == "number"} | {k for k, _ in spec.summary}
    numbers |= {c.name for c in spec.columns if c.kind in ("number", "linked")}
    choices = {f.name: dict(f.options) for f in spec.fields if f.options}
    columns = tuple((c.name, c.label) for c in spec.columns)
    if doc_type == "bora_entry":  # here the two weight cells hold Pounds, and the typed figures are beside them
        choices["weight_unit"] = dict(WEIGHT_UNITS)
        pounds = {"lbs_per_bag": "Pounds/Bag", "weighed_lbs": "Weighed Pounds"}
        columns = tuple((n, pounds.get(n, label)) for n, label in columns)
        columns += (("unit_per_bag", "Typed Weight/Bag"), ("unit_weighed", "Typed Weighed"))
    return Layout(
        TYPES[doc_type].title,
        tuple(fields.items()),
        columns,
        frozenset(
            numbers
            - {"due_date", "debit_note_no", "gatepass_no", "count", "yarn_type", "owner", "bill_no", "bill_date"}
            - {"split_text"}
        ),  # fmt: skip
        choices,
    )


def item_layout(kind: str) -> Layout:
    """The stock list's columns are the fields of its row's Detail View."""
    from stockflow.ui.pages import stock_page  # here: the pages import this module

    view = next(v for v in (stock_page.YARN, stock_page.BEAMS, stock_page.CLOTH_BY_THAN) if v.opens == kind)
    return Layout(fields=tuple((c[0], c[1]) for c in view.columns))


def rows_of(model: Any, ref: Callable[[Any], Ref | None]) -> Callable[[int], Ref | None]:
    """Prev/Next walk the list the user came from, filters and all."""

    def at(number: int) -> Ref | None:
        while number >= model.rowCount() and model.canFetchMore():
            model.fetchMore()
        return ref(model.row(number)) if 0 <= number < model.rowCount() else None

    return at


def show_detail(
    owner: QWidget,
    conn: sqlite3.Connection,
    session: Session,
    at: Callable[[int], Ref | None],
    number: int,
    **actions: Any,
) -> DetailView | None:
    """Open (or replace) the page's Detail View; None when this row has none."""
    if at(number) is None:
        return None
    previous = getattr(owner, "detail", None)
    if isinstance(previous, DetailView):
        previous.close()
    view = DetailView(conn, session, at, number, parent=owner, **actions)
    owner.detail = view  # type: ignore[attr-defined]
    view.show()
    return view


def _grid(headers: list[str], rows: list[list[str]]) -> QTableWidget:
    grid = QTableWidget(len(rows), len(headers))
    grid.setHorizontalHeaderLabels(headers)
    grid.setEditTriggers(QAbstractItemView.EditTrigger.NoEditTriggers)
    for r, row in enumerate(rows):
        for c, value in enumerate(row):
            grid.setItem(r, c, QTableWidgetItem(value))
    grid.horizontalHeader().setStretchLastSection(True)
    grid.resizeColumnsToContents()
    return grid


def _scroll(*widgets: QWidget) -> QScrollArea:
    box = QWidget()
    layout = QVBoxLayout(box)
    for widget in widgets:
        layout.addWidget(widget)
    layout.addStretch(1)
    area = QScrollArea()
    area.setWidget(box)
    area.setWidgetResizable(True)
    return area


def _html_table(headers: list[str], rows: list[list[str]]) -> str:
    head = "".join(f"<th>{escape(h)}</th>" for h in headers)
    body = "".join("<tr>" + "".join(f"<td>{escape(v)}</td>" for v in row) + "</tr>" for row in rows)
    return f"<table border='1' cellpadding='3' cellspacing='0'><tr>{head}</tr>{body}</table>"


class DetailView(QDialog):
    changed = Signal()  # an entry was cancelled here

    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        at: Callable[[int], Ref | None],
        number: int = 0,
        *,
        edit: Callable[[Ref], None] | None = None,
        can_edit: Callable[[Ref], bool] | None = None,
        pay: Callable[[str, str], None] | None = None,
        changed: Callable[[], None] | None = None,
        parent: QWidget | None = None,
    ) -> None:
        super().__init__(parent)
        self.conn, self.session, self.at, self.number = conn, session, at, number
        self._edit, self._can_edit, self._pay = edit, can_edit, pay
        if changed:
            self.changed.connect(changed)
        self.data: Detail
        self._logged: Ref | None = None  # what "viewed by" was last logged for in this window
        self.child: DetailView | None = None
        self.resize(900, 620)

        self.band = QLabel()
        self.band.setStyleSheet(_BAND)
        self.band.setWordWrap(True)
        self.synced = QLabel()
        self.message = QLabel()
        self.message.setWordWrap(True)
        self.prev_btn = self._button("◄ Prev", lambda: self.step(-1))
        self.next_btn = self._button("Next ►", lambda: self.step(1))
        self.print_btn = self._button("Print / PDF", self._ask_pdf)
        self.edit_btn = self._button("Edit", self.edit_entry)
        self.cancel_btn = self._button("Cancel entry", self.cancel_entry)
        self.pay_btn = self._button("Pay", self.pay_bill)
        self.than_btn = self._button("Than Tools", self.than_tools)  # IV-13: regrade, split or fent this than
        self.share_btn = self._button("Send via WhatsApp", self.send_whatsapp)
        bar = QHBoxLayout()
        bar.addWidget(self.prev_btn)
        bar.addWidget(self.next_btn)
        bar.addStretch(1)
        for button in (self.print_btn, self.share_btn, self.than_btn, self.pay_btn, self.edit_btn, self.cancel_btn):
            bar.addWidget(button)
        self.tabs = QTabWidget()
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.band)
        layout.addWidget(self.tabs)
        layout.addWidget(self.message)
        layout.addWidget(self.synced)
        self.show_ref()

    def _button(self, text: str, slot: Callable[[], None]) -> QPushButton:
        button = QPushButton(text)
        button.setAutoDefault(False)  # Enter must never press Cancel
        button.clicked.connect(lambda: slot())
        return button

    def _than_id(self) -> str:
        """The than this view is about, when it is one and the role may use Than Tools."""
        ref = self.data.ref
        found = self.conn.execute("SELECT 1 FROM than WHERE id=?", (ref.id,)).fetchone()
        return ref.id if found and self.session.permissions.can("inventory.than_tools", "add") else ""

    def than_tools(self) -> None:
        opener = getattr((w.window() if (w := self.parentWidget()) else None), "open_than_tool", None)
        if opener:
            than_id = self._than_id()
            self.close()
            opener(than_id)

    # -- moving -----------------------------------------------------------------------------------------------
    def _next(self, way: int) -> tuple[int, Ref] | None:
        """The next row that shows something else (several movements share one entry)."""
        number = self.number + way
        while number >= 0 and (ref := self.at(number)) is not None:
            if ref != self.data.ref:
                return number, ref
            number += way
        return None

    def step(self, way: int) -> None:
        found = self._next(way)
        if found:
            self.number = found[0]
            self.show_ref(found[1])

    def show_ref(self, ref: Ref | None = None) -> None:
        ref = ref or self.at(self.number)
        assert ref is not None
        layout = item_layout(ref.kind) if ref.kind in detail_service.ITEMS else None
        if ref.kind == DOCUMENT:
            row = self.conn.execute("SELECT doc_type FROM document WHERE id=?", (ref.id,)).fetchone()
            layout = layout_of(row["doc_type"]) if row else None
        try:
            self.data = detail_service.detail(self.conn, self.session, ref, layout)
            if ref.kind == DOCUMENT:  # what Cancel is based on (SYNC-26)
                self._based_on = DocumentService(self.conn, self.session).get(ref.id)["revision"]
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        if ref != self._logged:  # one row per viewing: a refresh of the same record is not a new one
            screen = row["doc_type"] if ref.kind == DOCUMENT and row else ref.kind
            view_log.log_view(self.conn, self.session, screen, ref.id)
            self._logged = ref
        self._fill()

    # -- showing ----------------------------------------------------------------------------------------------
    def _fill(self) -> None:
        d, tab = self.data, max(self.tabs.currentIndex(), 0)
        self.setWindowTitle(d.title)
        self.band.setText(d.cancelled)
        self.than_btn.setVisible(bool(self._than_id()))
        self.band.setVisible(bool(d.cancelled))
        self.synced.setText(d.last_synced)
        self.message.setText("")
        self.tabs.clear()

        help = ScreenHelp(self.conn, self.session)
        summary = self.summary_grid = _grid(["Field", "Value"], [[label, value] for label, value in d.summary])
        row_help(summary, help, d.keys)
        summary.resizeColumnsToContents()
        self.tabs.addTab(summary, "Summary")
        lines = [w for table in d.lines for w in (QLabel(table.title), self._table(table))]
        count = sum(len(t.rows) for t in d.lines)
        self.tabs.addTab(_scroll(*(lines or [QLabel("No lines")])), f"Lines ({count})")
        effects = [w for table in d.effects for w in (QLabel(table.title), self._table(table))]
        self.tabs.addTab(_scroll(*effects), "Effects")

        links = _grid(["When", "Entry"], [[x.direction, x.text] for x in d.links])
        links.cellDoubleClicked.connect(lambda row, _column: self.open_link(self.data.links[row]))
        links.activated.connect(lambda index: self.open_link(self.data.links[index.row()]))
        self.tabs.addTab(links, "Linked entries")

        self.files = _grid(["File", "Size (KB)", "Status"], [])
        self.files.cellDoubleClicked.connect(lambda row, _column: self.open_attachment(row))
        self.files_tab = self.tabs.addTab(self.files, "Attachments")
        self._fill_files()
        history = _grid(["When", "Who", "Action", "Field", "Old", "New", "Reason"], [list(h) for h in d.history])
        self.tabs.addTab(history, f"History ({len(d.history)})")
        self.tabs.setCurrentIndex(tab)
        self._set_buttons()
        self._ask_server_for_files()

    def _table(self, table: Table) -> QWidget:
        if not table.rows:
            return QLabel(table.note or "None")
        grid = _grid(table.headers, table.rows)
        if table.keys:
            HelpHeader(grid, ScreenHelp(self.conn, self.session), table.keys)
            grid.resizeColumnsToContents()
        grid.setMinimumHeight(min(60 + 30 * len(table.rows), 320))

        def open_row(row: int, _column: int) -> None:
            ref = table.links[row]
            if ref:
                self.open_ref(ref)

        grid.cellDoubleClicked.connect(open_row)
        return grid

    def _set_buttons(self) -> None:
        d = self.data
        service = DocumentService(self.conn, self.session)
        is_document = d.ref.kind == DOCUMENT
        if (
            self._edit is None
            or d.ref.kind in detail_service.ITEMS
            or (self._can_edit is not None and not self._can_edit(d.ref))
        ):
            editable = False
        elif is_document:
            editable = service.offers(d.ref.id, "edit")
        else:
            editable = self.session.permissions.can(detail_service.MASTERS[d.ref.kind].perm, "edit")
        self.edit_btn.setVisible(editable)
        self.share_btn.setVisible(is_document and share_service.offered(self.conn, self.session, d.ref.id))
        self.cancel_btn.setVisible(is_document and service.offers(d.ref.id, "cancel"))
        self.pay_btn.setVisible(
            self._pay is not None and d.bill is not None and self.session.permissions.can("finance.make_payment", "add")
        )
        self.prev_btn.setEnabled(self._next(-1) is not None)
        self.next_btn.setEnabled(self._next(1) is not None)

    # -- actions ----------------------------------------------------------------------------------------------
    def send_whatsapp(self) -> None:
        ShareDialog(self.conn, self.session, self._held("gateway"), self.data.ref.id, self).exec()

    def open_ref(self, ref: Ref) -> None:
        self.child = DetailView(self.conn, self.session, lambda n: ref if n == 0 else None, parent=self)
        self.child.show()

    def open_link(self, link: Link) -> None:
        self.open_ref(link.ref)

    def _fill_files(self) -> None:
        rows = [[a.name, str(a.size_kb) if a.size_kb else "-", a.status] for a in self.data.attachments]
        self.files.setRowCount(len(rows))
        for r, row in enumerate(rows):
            for c, value in enumerate(row):
                self.files.setItem(r, c, QTableWidgetItem(value))
        self.files.resizeColumnsToContents()
        self.tabs.setTabText(self.files_tab, f"Attachments ({len(rows)})")

    def _held(self, name: str) -> Any:
        """The gateway or the photo folder: the main window has them, this window hangs under one of its pages."""
        widget: QWidget | None = self
        while widget is not None:
            if (found := getattr(widget, name, None)) is not None:
                return found
            widget = widget.parentWidget()
        return None

    def _ask_server_for_files(self) -> None:
        """List the files other PCs attached. Only the list: a file is fetched when it is opened."""
        gateway, record = self._held("gateway"), self.data.ref.id
        user = self.session.user_id
        if gateway is None or user is None or self.data.ref.kind in detail_service.ITEMS:
            return

        def fetch() -> tuple[str, list[str] | None]:
            try:
                return record, receipts.remote_paths(gateway, record, user)
            except TransientError, AuthRequired, OtherUser:  # offline is ordinary, not a fault to log
                return record, None

        self._listing = run_in_background(fetch, on_result=self._add_server_files)

    def _add_server_files(self, found: tuple[str, list[str] | None]) -> None:
        record, paths = found
        if record != self.data.ref.id:  # moved to another record meanwhile
            return
        if paths is None:
            self.message.setText("Server not reachable: only files on this PC are listed.")
            return
        here = {a.name for a in self.data.attachments}
        self.data.attachments += [
            detail_service.Attachment(receipts.name_of(p), "", 0, "On the server", p)
            for p in paths
            if receipts.name_of(p) not in here
        ]
        self._fill_files()

    def open_attachment(self, number: int) -> None:
        found = self.data.attachments[number]
        if found.path and Path(found.path).is_file():
            self._show_file(Path(found.path), found.name)
            return
        gateway, store = self._held("gateway"), self._held("attachments")
        user = self.session.user_id
        if not found.remote or gateway is None or store is None or user is None:
            self.message.setText(f"{found.name} is not on this PC and cannot be fetched now")
            return
        remote = found.remote
        self.message.setText(f"Downloading {found.name}...")
        self._download = run_in_background(
            lambda: receipts.download(gateway, store, remote, user),
            on_result=lambda file: self._downloaded(remote, file),
            on_error=lambda why: self.message.setText(f"{found.name} cannot be shown: {why or 'sign in again'}"),
        )

    def _downloaded(self, remote: str, file: Path) -> None:
        receipts.remember(self.conn, remote, file)
        size = max(file.stat().st_size // 1024, 1)
        self.data.attachments = [
            replace(a, path=str(file), size_kb=size, status="Uploaded") if a.remote == remote else a
            for a in self.data.attachments
        ]
        self._fill_files()
        self.message.clear()
        self._show_file(file, file.name)

    def _show_file(self, file: Path, name: str) -> None:
        if file.suffix == ".pdf":
            if not QDesktopServices.openUrl(QUrl.fromLocalFile(str(file))):
                self.message.setText("No program on this PC opens PDF files")
            return
        picture = QPixmap(str(file))
        if picture.isNull():
            self.message.setText(f"{name} cannot be shown: the file is damaged")
            return
        viewer = QDialog(self)
        viewer.setWindowTitle(name)
        label = QLabel()
        label.setPixmap(picture.scaled(800, 800, Qt.AspectRatioMode.KeepAspectRatio))
        QVBoxLayout(viewer).addWidget(label)
        viewer.show()

    def edit_entry(self) -> None:
        if self._edit:
            ref = self.data.ref
            self.accept()
            self._edit(ref)

    def pay_bill(self) -> None:
        if self._pay and self.data.bill:
            self.accept()
            self._pay(*self.data.bill)

    def ask_reason(self) -> str:
        reason, ok = QInputDialog.getText(self, "Cancel entry", "Reason")
        return reason if ok else ""

    def cancel_entry(self) -> None:
        reason = self.ask_reason()
        if not reason.strip():
            return
        try:
            DocumentService(self.conn, self.session).cancel(self.data.ref.id, reason, based_on=self._based_on)
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        self.show_ref(self.data.ref)
        self.changed.emit()

    # -- print ------------------------------------------------------------------------------------------------
    def html(self) -> str:
        """What is printed: exactly what the tabs show this user."""
        d = self.data
        parts = [f"<h2>{escape(d.title)}</h2>"]
        if d.cancelled:
            parts.append(f"<h3 style='color: red'>{escape(d.cancelled)}</h3>")
        parts.append(_html_table(["Field", "Value"], [[k, v] for k, v in d.summary]))
        for table in [*d.lines, *d.effects]:
            if table.rows:
                parts.append(f"<h3>{escape(table.title)}</h3>{_html_table(table.headers, table.rows)}")
        return "".join(parts) + f"<p>{escape(d.last_synced)}</p>"

    def to_pdf(self, path: Path) -> None:
        document = QTextDocument()
        document.setHtml(self.html())
        document.print_(QPdfWriter(str(path)))

    def _ask_pdf(self) -> None:
        path, _ = QFileDialog.getSaveFileName(self, "Save as PDF", f"{self.windowTitle()}.pdf", "PDF (*.pdf)")
        if path:
            self.to_pdf(Path(path))
