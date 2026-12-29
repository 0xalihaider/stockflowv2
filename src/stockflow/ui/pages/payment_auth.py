"""Payment Invoices and Payment Approval: the same list, the second limited to what waits for a decision.

Network calls (view the signed copy, decide) run off the UI thread with their own database connection.
"""

from __future__ import annotations

import shutil
import sqlite3
import tempfile
from collections.abc import Callable
from datetime import date
from pathlib import Path
from typing import Any

from PySide6.QtCore import QUrl, Slot
from PySide6.QtGui import QDesktopServices
from PySide6.QtPrintSupport import QPrintPreviewDialog
from PySide6.QtWidgets import (
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QFileDialog,
    QFormLayout,
    QHBoxLayout,
    QInputDialog,
    QLabel,
    QLineEdit,
    QMessageBox,
    QPushButton,
    QTableView,
    QTextBrowser,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.images import prepare
from stockflow.services import payment_auth as auth
from stockflow.services.settings_service import read
from stockflow.ui import challan, freshness
from stockflow.ui.rows_model import RowsModel
from stockflow.ui.workers import Task, run_in_background

_COLUMNS = [
    ("invoice_no", "Invoice No"),
    ("invoice_date", "Date"),
    ("recipient_name", "Recipient"),
    ("recipient_type", "Type"),
    ("category", "Category"),
    ("amount", "Amount"),
    ("purpose", "Purpose"),
    ("prepared_by_name", "Created by"),
    ("approval_method", "Verification"),
    ("status_title", "Status"),
]


class InvoiceForm(QDialog):
    def __init__(self, conn: sqlite3.Connection, row: dict[str, Any] | None, parent: QWidget | None = None) -> None:
        super().__init__(parent)
        self.conn = conn
        self.setWindowTitle("Payment invoice")
        self.setMinimumWidth(420)
        self.invoice_date = QLineEdit(date.today().isoformat())
        self.recipient_type, self.category, self.method = QComboBox(), QComboBox(), QComboBox()
        self.recipient_type.addItems(auth.RECIPIENT_TYPES)
        self.category.addItems(auth.CATEGORIES)
        self.method.addItems(auth.METHODS)
        self.recipient = QComboBox()
        self.recipient.setEditable(True)  # a name that is not in a master: Expense and Reimbursement only
        self.amount, self.purpose, self.reference = QLineEdit(), QLineEdit(), QLineEdit()
        self.remarks, self.authorizer_name = QLineEdit(), QLineEdit()
        form = QFormLayout(self)
        for label, widget in (
            ("Invoice date", self.invoice_date),
            ("Recipient type", self.recipient_type),
            ("Recipient *", self.recipient),
            ("Category", self.category),
            ("Amount *", self.amount),
            ("Purpose *", self.purpose),
            ("Payment method", self.method),
            ("Reference", self.reference),
            ("Remarks", self.remarks),
            ("Authorized by (owner)", self.authorizer_name),
        ):
            form.addRow(label, widget)
        self.message = QLabel()
        self.message.setWordWrap(True)
        form.addRow(self.message)
        self.buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Save | QDialogButtonBox.StandardButton.Cancel)
        self.buttons.rejected.connect(self.reject)
        self.draft_btn = self.buttons.addButton("Save as draft", QDialogButtonBox.ButtonRole.ActionRole)
        form.addRow(self.buttons)
        self.recipient_type.currentTextChanged.connect(self._load_recipients)
        self._load_recipients()
        if row:
            self.invoice_date.setText(row["invoice_date"])
            for combo, key in ((self.recipient_type, "recipient_type"), (self.category, "category"),
                               (self.method, "method")):  # fmt: skip
                combo.setCurrentText(row[key])
            index = self.recipient.findData(row["recipient_id"])
            if index >= 0:
                self.recipient.setCurrentIndex(index)
            else:
                self.recipient.setEditText(row["recipient_name"])
            for name in ("amount", "purpose", "reference", "remarks", "authorizer_name"):
                getattr(self, name).setText(row[name])

    @Slot()
    def _load_recipients(self) -> None:
        table = "employee" if self.recipient_type.currentText() == "Employee" else "party"
        self.recipient.clear()
        found = self.conn.execute(f"SELECT id, name FROM {table} WHERE active=1 ORDER BY lower(name)")  # noqa: S608
        for row in found.fetchall():
            self.recipient.addItem(row[1], row[0])
        self.recipient.setCurrentIndex(-1)
        freshness.mark(self.recipient)

    def data(self) -> dict[str, Any]:
        name = self.recipient.currentText().strip()
        index = self.recipient.findText(name)
        return {
            "invoice_date": self.invoice_date.text(),
            "recipient_type": self.recipient_type.currentText(),
            "recipient_id": self.recipient.itemData(index) if index >= 0 else None,
            "recipient_name": name,
            "category": self.category.currentText(),
            "method": self.method.currentText(),
            **{n: getattr(self, n).text() for n in ("amount", "purpose", "reference", "remarks", "authorizer_name")},
        }


def details_text(row: dict[str, Any]) -> str:
    pairs = [
        ("Invoice", row["invoice_no"]), ("Status", row["status_title"]), ("Recipient", row["recipient_name"]),
        ("Amount", row["amount"]), ("Purpose", row["purpose"]), ("Method", row["method"]),
        ("Reference", row["reference"]), ("Remarks", row["remarks"]), ("Prepared by", row["prepared_by_name"]),
        ("Signed copy uploaded by", row["uploaded_by_name"]), ("Decided by", row["decided_by_name"]),
        ("Verification method", row["approval_method"]),
        ("Decided at", row["decided_at"]), ("Reason", row["reason"]), ("Paid with", row["paid_doc_no"]),
        ("Paid at", row["paid_at"]),
    ]  # fmt: skip
    lines = [f"{k}: {v}" for k, v in pairs if v]
    if row["history"]:
        lines.append("\nHistory")
        lines += [
            " · ".join(str(x) for x in (e.get("at"), e.get("action"), e.get("by"), e.get("reason")) if x)
            for e in row["history"]
        ]
    return "\n".join(lines)


class PaymentInvoicesPage(QWidget):
    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        *,
        store: Path | None,
        gateway: Any = None,
        approval: bool = False,
    ) -> None:
        super().__init__()
        self.conn, self.session, self.store, self.gateway, self.approval = conn, session, store, gateway, approval
        self.service = auth.PaymentAuthService(conn, session, gateway)
        self._rows: list[dict[str, Any]] = []
        self._seen: set[str] = set()  # signed copies opened here: nobody approves what they have not looked at
        self._task: Task | None = None

        self.status = QComboBox()
        self.status.addItem("All", "")
        if approval:
            self.status.addItem("Waiting for a decision", "open")
        for key, title in auth.STATUS_TITLES.items():
            self.status.addItem(title, key)
        if approval:
            self.status.setCurrentIndex(self.status.findData("open"))
        self.status.currentIndexChanged.connect(self.refresh)
        self.model = RowsModel(_COLUMNS, lambda off, lim: self._rows[off : off + lim])
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setSelectionMode(QTableView.SelectionMode.SingleSelection)
        self.table.horizontalHeader().setStretchLastSection(True)
        self.table.clicked.connect(self._show)
        self.details = QTextBrowser()
        self.details.setMaximumHeight(200)
        self.message = QLabel()
        self.message.setWordWrap(True)

        may = session.permissions.can
        actions: list[tuple[str, Callable[[], None], bool]] = [("View signed copy", self.view_signed, True)]
        if approval:
            decides = may(auth.APPROVAL, "edit")
            actions += [
                ("Approve signed invoice", lambda: self.decide("approve"), decides),
                ("Approve Payment", lambda: self.decide("approve_direct"), decides and session.role != "accountant"),
                ("Reject", lambda: self.decide("reject"), decides),
                ("Request new copy", lambda: self.decide("rescan"), decides),
            ]
        else:
            actions += [
                ("New", self.new, may(auth.MENU, "add")),
                ("Edit", self.edit, True),
                ("Print", self.print_invoice, True),
                ("Attach signed copy", self.attach, may(auth.MENU, "add")),
                ("Cancel invoice", self.cancel, True),
            ]
        buttons = QHBoxLayout()
        buttons.addWidget(QLabel("Status"))
        buttons.addWidget(self.status)
        buttons.addStretch(1)
        self.buttons: dict[str, QPushButton] = {}
        for text, slot, shown in actions:
            if shown:
                button = self.buttons[text] = QPushButton(text)
                button.clicked.connect(slot)
                buttons.addWidget(button)
        layout = QVBoxLayout(self)
        layout.addLayout(buttons)
        layout.addWidget(self.table, 1)
        layout.addWidget(self.details)
        layout.addWidget(self.message)
        self.refresh()

    def showEvent(self, event: Any) -> None:  # noqa: N802
        self.refresh()
        super().showEvent(event)

    @Slot()
    def refresh(self) -> None:
        wanted = self.status.currentData()
        if wanted == "open":
            self._rows = [r for r in auth.rows(self.conn, self.session) if r["status"] in auth.DECIDABLE]
        else:
            self._rows = auth.rows(self.conn, self.session, wanted)
        self.model.reload()
        self.details.clear()

    def selected(self) -> dict[str, Any] | None:
        index = self.table.currentIndex()
        if not index.isValid() or index.row() >= len(self._rows):
            self.message.setText("Select an invoice first.")
            return None
        return self._rows[index.row()]

    @Slot()
    def _show(self) -> None:
        if row := self.selected():
            self.message.setText("")
            self.details.setPlainText(details_text(row))

    def _do(self, action: Callable[[], object], done: str) -> None:
        try:
            action()
        except DomainError as exc:
            self.message.setText(str(exc))
            return
        self.refresh()
        self.message.setText(done)

    def new(self) -> None:
        self._form(None)

    def edit(self) -> None:
        if row := self.selected():
            if row["status"] not in auth.EDITABLE:
                self.message.setText("It can be edited only before it is printed.")
                return
            self._form(row)

    def _form(self, row: dict[str, Any] | None) -> None:
        form = InvoiceForm(self.conn, row, self)

        def save(draft: bool = False, again: bool = False) -> None:
            try:
                self.service.save(form.data(), row["id"] if row else None, draft=draft, allow_duplicate=again)
            except auth.Duplicate as exc:
                if self._confirm("Possible duplicate", f"{exc}\n\nSave anyway?"):
                    save(draft, True)
                return
            except DomainError as exc:
                form.message.setText(str(exc))
                return
            form.accept()
            self.refresh()
            self.message.setText("Saved as draft." if draft else "Saved: pending verification.")

        form.buttons.accepted.connect(lambda: save())
        form.draft_btn.clicked.connect(lambda: save(True))
        form.open()

    def _confirm(self, title: str, text: str) -> bool:
        return QMessageBox.question(self, title, text) == QMessageBox.StandardButton.Yes

    def print_invoice(self) -> None:
        if not (row := self.selected()):
            return
        if row["status"] == "cancelled":
            self.message.setText("A cancelled invoice is not printed.")
            return
        keys = {"factory": "factory_name"} | {k: k for k in ("factory_address", "factory_ntn", "factory_logo")}
        data = dict(row) | {name: read(self.conn, key) for name, key in keys.items()}
        printer = challan.printer_for()
        preview = QPrintPreviewDialog(printer, self)
        preview.paintRequested.connect(lambda p: challan.draw(p, data, challan.invoice_html))
        if preview.exec() == QDialog.DialogCode.Accepted:  # a closed preview is not a printed invoice
            self._do(lambda: self.service.printed(row["id"]), "Printed. Get the owner's signature.")

    def attach(self) -> None:
        if not (row := self.selected()):
            return
        name, _ = QFileDialog.getOpenFileName(
            self, "Signed invoice", "", "Pictures and PDF (*.jpg *.jpeg *.png *.webp *.bmp *.pdf)"
        )
        if not name or self.store is None:
            return
        if not self._confirm("Submit for verification", f"Submit this signed copy of {row['invoice_no']}?"):
            return
        store, source = self.store, Path(name)

        def keep_and_prepare() -> Any:
            file = prepare(source, store)
            originals = store / "originals"  # the file as chosen, kept on this PC beside the uploaded WebP
            originals.mkdir(parents=True, exist_ok=True)
            shutil.copy2(source, originals / f"{file.sha256}{source.suffix.lower()}")
            return file

        self.message.setText("Preparing...")
        self._task = run_in_background(
            keep_and_prepare,
            on_result=lambda file: self._do(
                lambda: self.service.attach_signed(row["id"], file), "Submitted; it uploads when online."
            ),
            on_error=self.message.setText,
        )

    def cancel(self) -> None:
        if row := self.selected():
            reason, ok = QInputDialog.getText(self, "Cancel invoice", "Reason")
            if ok:
                self._do(lambda: self.service.cancel(row["id"], reason), "Cancelled.")

    def view_signed(self) -> None:
        if not (row := self.selected()):
            return
        local = self.conn.execute(
            "SELECT local_path FROM attachment WHERE owner_id=? ORDER BY created_at DESC, id LIMIT 1", (row["id"],)
        ).fetchone()
        path = row["signed_path"]
        if local and Path(local[0]).exists() and (not path or Path(local[0]).name == Path(path).name):
            self._open_file(row, Path(local[0]))
            return
        if not path or self.gateway is None:
            self.message.setText("No signed copy to show.")
            return

        def fetch() -> Path:
            target = Path(tempfile.mkdtemp()) / Path(path).name
            target.write_bytes(self.gateway.download(path))
            return target

        self.message.setText("Downloading...")
        self._task = run_in_background(
            fetch, on_result=lambda f: self._open_file(row, f), on_error=self.message.setText
        )

    def _open_file(self, row: dict[str, Any], file: Path) -> None:
        if QDesktopServices.openUrl(QUrl.fromLocalFile(str(file))):
            self._seen.add(f"{row['id']}|{row['signed_path']}")
            self.message.setText("")
        else:
            self.message.setText(f"Could not open {file}")

    def decide(self, action: str) -> None:
        if not (row := self.selected()):
            return
        review = f"{row['recipient_name']}\nRs {row['amount']}\n{row['purpose']}"
        if action == "approve_direct" and not self._confirm(
            "Approve Payment", f"{review}\n\nApprove without a signature?"
        ):
            return
        if action == "approve" and f"{row['id']}|{row['signed_path']}" not in self._seen:
            self.message.setText("Open the signed copy and check the signature first.")
            return
        reason = ""
        if action in ("reject", "rescan"):
            reason, ok = QInputDialog.getText(self, "Reason", "Reason (required)")
            if not ok:
                return
        file = self.conn.execute("PRAGMA database_list").fetchone()[2]

        def send() -> None:
            conn = connect(Path(file))
            try:
                auth.PaymentAuthService(conn, self.session, self.gateway).decide(row["id"], action, reason)
            finally:
                conn.close()

        for button in self.buttons.values():  # no double decision
            button.setEnabled(False)
        self.message.setText("Sending to the server...")
        self._task = run_in_background(send, on_result=lambda _: self._decided(""), on_error=self._decided)

    @Slot(str)
    def _decided(self, error: str) -> None:
        for button in self.buttons.values():
            button.setEnabled(True)
        self.refresh()
        self.message.setText(error or "Done.")
