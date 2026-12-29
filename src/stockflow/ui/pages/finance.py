"""Finance screens (PRD Part 10). Entry forms are DocumentPages; the books are read-only lists."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable, Sequence
from datetime import date
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtCore import QModelIndex, Signal
from PySide6.QtGui import QShowEvent
from PySide6.QtWidgets import (
    QComboBox,
    QLabel,
    QPushButton,
    QTableView,
    QTabWidget,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import books_warning, hidden
from stockflow.services.ops import DocumentService, finance_queries, queries
from stockflow.services.ops.finance import CHEQUE_STATUSES
from stockflow.services.ops.purchase import MODES
from stockflow.ui.field_help import HelpHeader, ScreenHelp
from stockflow.ui.forms import DropdownField, OptionalDateField
from stockflow.ui.line_grid import Column
from stockflow.ui.list_view import ListView
from stockflow.ui.pages.detail_view import rows_of, show_detail
from stockflow.ui.pages.document_page import DocumentPage, F, Spec
from stockflow.ui.pages.operations import PaymentPage
from stockflow.ui.pages.payables import PayablesPage
from stockflow.ui.responsive import FlowLayout
from stockflow.ui.rows_model import RowsModel

_MODES = tuple((m, m) for m in MODES)


def _day(value: str | None) -> str:
    return f"{date.fromisoformat(value):%d-%m-%Y}" if value else ""


SPECS = {
    "purchase_bill": Spec(
        "purchase_bill",
        (
            F("date", "Date", "date"),
            F("for_month", "For Month (YYYY-MM)"),
            F("party_id", "Supplier", "ref", "suppliers"),
            F("supplier_invoice_no", "Supplier Invoice No"),
            F("head_id", "Expense Head", "ref", "expense_heads"),
            F("description", "Description"),
            F("amount", "Amount", "number"),
            F("credit_days", "Credit Days", "number"),
        ),
        summary=(("due_date", "Due Date"),),
        photo=True,
    ),
    "receipt": Spec(
        "receipt",
        (
            F("date", "Date", "date"),
            F("party_id", "Party", "ref", "parties"),
            F("amount", "Amount Received", "number"),
            F("account_id", "Into Account", "ref", "accounts"),
            F("mode", "Mode", "choice", options=(("", "From account"), *_MODES), default=""),
            F("cheque_no", "Cheque No"),
            F("cheque_date", "Cheque Date", "optional_date"),
            F("cheque_bank", "Cheque Bank"),
            F("reference", "Reference"),
            F("notes", "Notes"),
        ),
        summary=(("allocated", "Allocated"), ("advance", "Advance from Party")),
        lines_key="allocations",
        columns=(
            Column("bill_no", "Invoice No", "linked_text"),
            Column("bill_date", "Invoice Date", "linked_text"),
            Column("balance", "Balance", "linked"),
            Column("amount", "Receive", "number", total=True),
        ),
        fixed_lines=True,
        photo=True,
    ),
    "cheque_status": Spec(
        "cheque_status",
        (
            F("date", "Status Date", "date"),
            F("cheque_id", "Cheque", "ref", "cheques"),
            F("status", "New Status", "choice", options=tuple((s, s) for s in CHEQUE_STATUSES), default="Cleared"),
            F("account_id", "Deposited To", "ref", "accounts"),
            F("bounce_charge", "Bounce Charge", "number"),
            F("notes", "Notes"),
        ),
        summary=(("cheque_no", "Cheque No"), ("amount", "Amount")),
    ),
    "ledger_entry": Spec(
        "ledger_entry",
        (
            F("date", "Date", "date"),
            F("party_id", "Party", "ref", "parties"),
            F("side", "Debit or Credit", "choice", options=(("debit", "Debit"), ("credit", "Credit")), default="debit"),
            F("amount", "Amount", "number"),
            F("entry_reason", "Reason"),
        ),
    ),
    "account_transfer": Spec(
        "account_transfer",
        (
            F("date", "Date", "date"),
            F("account_id", "From Account", "ref", "accounts"),
            F("to_account_id", "To Account", "ref", "accounts"),
            F("amount", "Amount", "number"),
            F("notes", "Notes"),
        ),
    ),
    "cash_closing": Spec(
        "cash_closing",
        (
            F("date", "Date", "date"),
            F("account_id", "Account", "ref", "accounts"),
            F("counted", "Counted Cash", "number"),
            F("notes", "Notes"),
        ),
        summary=(("expected", "Expected Closing"), ("difference", "Difference")),
    ),
    "expense": Spec(
        "expense",
        (
            F("date", "Date", "date"),
            F("for_month", "For Month (YYYY-MM)"),
            F("head_id", "Head", "ref", "expense_heads"),
            F("description", "Description"),
            F("paid_to", "Paid To"),
            F("amount", "Amount", "number"),
            F("paid_from", "Paid From (blank = on credit)", "ref", "accounts"),
            F("party_id", "Party (on credit)", "ref", "parties"),
            F("credit_days", "Credit Days", "number"),
            F("loom_id", "Loom", "ref", "looms"),
        ),
        photo=True,
    ),
}


def entry_page(doc_type: str, conn: sqlite3.Connection, session: Session, store: Path | None) -> DocumentPage:
    return DocumentPage(conn, session, SPECS[doc_type], store=store)


class ExpensePage(DocumentPage):
    """The day grid: the list beside the form, with the chosen day's total."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["expense"], **kw)

    def _preview(self) -> None:
        super()._preview()
        if self._busy:
            return
        day = self.form.field("date").value()
        rows = self.conn.execute(
            "SELECT dsum(data ->> 'amount') FROM document_live WHERE doc_type='expense' AND doc_date=?",
            (day.isoformat(),),
        ).fetchone()[0]
        secret = "amount" in hidden(self.conn, self.session, "expense")
        self.extra_info.setText("" if secret else f"Total for {day:%d-%m-%Y}: {display(Decimal(rows or 0))}")


class ReceiptPage(PaymentPage):
    """Invoices are listed with the amount suggested oldest first (FIN-06)."""

    spec_name = "receipt"
    direction = "receivable"
    book = "receivables"
    owed_text = "Receivable"
    sign = 1

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        kw.setdefault("spec", SPECS["receipt"])
        super().__init__(conn, session, **kw)


class ReportList(QWidget):
    """A read-only book: filters on top, a label, the list; double click opens the entry."""

    def __init__(
        self,
        conn: sqlite3.Connection,
        session: Session,
        screen: str,
        title: str,
        columns: Sequence[tuple[str, str]],
        fetch: Callable[[], tuple[list[dict[str, Any]], str]],
        *,
        totals: Sequence[str] = (),
        filters: Sequence[tuple[str, str, QWidget]] = (),
    ) -> None:
        super().__init__()
        self.conn, self.session, self._source = conn, session, fetch
        self._rows: list[dict[str, Any]] = []
        self.label = QLabel()
        self.label.setWordWrap(True)
        self.model = RowsModel(list(columns), self._fetch, page_size=500)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setSelectionBehavior(QTableView.SelectionBehavior.SelectRows)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setStretchLastSection(True)
        help = ScreenHelp(conn, session, screen)
        HelpHeader(self.table, help, [key for key, _ in columns])
        self.list_view = ListView(self.table, title=title, gone=lambda: hidden(conn, session, screen), totals=totals)
        self.table.doubleClicked.connect(self._open)
        self.bar = FlowLayout()
        for name, text, widget in filters:
            self.bar.addLabelled(help.labelled(name, text, widget)[0], widget)
            signal = getattr(widget, "changed", None)
            if signal is None:
                signal = widget.currentTextChanged  # type: ignore[attr-defined]
            signal.connect(lambda *_: self.model.reload())
        layout = QVBoxLayout(self)
        layout.addWidget(self.label)
        layout.addLayout(self.bar)
        layout.addWidget(self.list_view, 1)  # spare height goes to the list, not the filters

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        if not offset:
            try:
                self._rows, said = self._source()
            except DomainError as exc:
                self._rows, said = [], str(exc)
            warning = books_warning(self.conn, self.session)
            self.label.setText(f"{warning}\n{said}".strip())
        return self._rows[offset : offset + limit]

    def _open(self, index: QModelIndex) -> None:
        def ref(row: dict[str, Any]) -> Ref | None:
            found = row.get("source_id") or row.get("id")
            return Ref(DOCUMENT, found) if found else None

        show_detail(self, self.conn, self.session, rows_of(self.model, ref), index.row(), changed=self.model.reload)

    def reload(self) -> None:
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)


def _totals_text(totals: dict[str, Decimal], words: Sequence[tuple[str, str]]) -> str:
    return "    ".join(f"{text}: {display(totals[key])}" for key, text in words if key in totals)


class ReceivablesList(ReportList):
    receive_requested = Signal(str, str)  # party id, bill id

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        self.party = DropdownField([("", "All parties"), *queries.choices(conn, "parties")])
        self.status = DropdownField(
            [("", "Any status"), *((s, s) for s in ("Unpaid", "Partly Paid", "Paid", "Overdue"))], ""
        )
        columns = [
            ("bill_no", "Invoice No"), ("party_name", "Party"), ("bill_date", "Date"), ("due_date", "Due Date"),
            ("total", "Total"), ("received", "Received"), ("balance", "Balance"), ("days_overdue", "Days Overdue"),
            ("status", "Status"), ("credit_limit", "Credit Limit"), ("limit_used", "% of Limit"),
        ]  # fmt: skip

        def fetch() -> tuple[list[dict[str, Any]], str]:
            rows, totals = finance_queries.receivables(
                conn, session, party_id=self.party.value() or None, status=self.status.value() or None
            )
            for row in rows:
                for key in ("bill_date", "due_date"):
                    if key in row:
                        row[key] = _day(row[key])
                if row.get("over_limit"):
                    row["limit_used"] = f"{row['limit_used']} OVER LIMIT"
            words = [("owed", "Total Receivable"), ("due_7_days", "Due in 7 days"), ("overdue", "Overdue")]
            return rows, _totals_text(totals, words)

        super().__init__(
            conn, session, "receivables", "Receivables", columns, fetch,
            totals=("total", "received", "balance"),
            filters=(("party_name", "Party", self.party), ("status", "Status", self.status)),
        )  # fmt: skip
        button = QPushButton("Receive")
        button.clicked.connect(self.receive)
        button.setVisible(session.permissions.can("finance.receive_payment", "add"))
        self.bar.addWidget(button)

    def _open(self, index: QModelIndex) -> None:
        row = self.model.row(index.row())
        bill = self.conn.execute("SELECT source_id FROM bill WHERE id=?", (row["id"],)).fetchone()
        if bill:
            ref = Ref(DOCUMENT, bill["source_id"])
            # None past the one entry, or Previous/Next searches for another one for ever
            show_detail(self, self.conn, self.session, lambda n: ref if n == 0 else None, 0, changed=self.reload)

    def receive(self) -> None:
        index = self.table.currentIndex()
        if index.isValid():
            row = self.model.row(index.row())
            self.receive_requested.emit(row["party_id"], row["id"])


def party_ledger_list(conn: sqlite3.Connection, session: Session) -> ReportList:
    """The statement; print, PDF and spreadsheet come with the list view (P8-24)."""
    party = DropdownField(queries.choices(conn, "parties"))
    start, end = OptionalDateField(), OptionalDateField()
    columns = [
        ("date", "Date"), ("type", "Type"), ("reference", "Reference"), ("description", "Description"),
        ("debit", "Debit"), ("credit", "Credit"), ("balance", "Balance"), ("dr_cr", "Dr/Cr"),
    ]  # fmt: skip

    def fetch() -> tuple[list[dict[str, Any]], str]:
        chosen = party.value()
        if not chosen:
            return [], "Choose a party"
        rows, head = finance_queries.party_ledger(conn, session, chosen, start.value(), end.value())
        for row in rows:
            if "date" in row:
                row["date"] = _day(row["date"])
        said = ""
        if head:
            said = (
                f"Opening: {display(head['opening'])}    Closing: {display(head['closing'])}    "
                f"Credit limit: {display(head['credit_limit'])}    Credit days: {head['credit_days'] or 0}    "
                f"Advance held: {display(head['advance_held'])}"
            )
            if head["available"] is not None:
                said += f"    Available credit: {display(head['available'])}"
        return rows, said

    return ReportList(
        conn, session, "party_ledger", "Party Ledger", columns, fetch, totals=("debit", "credit"),
        filters=(("reference", "Party", party), ("date", "From", start), ("date", "To", end)),
    )  # fmt: skip


def cheque_list(conn: sqlite3.Connection, session: Session) -> ReportList:
    status = DropdownField([("", "Any status"), *((s, s) for s in ("Pending", *CHEQUE_STATUSES))], "")
    columns = [
        ("cheque_no", "Cheque No"), ("direction", "Direction"), ("party_name", "Party"), ("bank", "Bank"),
        ("amount", "Amount"), ("cheque_date", "Cheque Date"), ("status", "Status"), ("status_date", "Status Date"),
        ("deposited_to", "Deposited To"), ("days_left", "Days to Cheque Date"),
    ]  # fmt: skip

    def fetch() -> tuple[list[dict[str, Any]], str]:
        rows = finance_queries.cheques(conn, session, status=status.value() or "")
        for row in rows:
            for key in ("cheque_date", "status_date"):
                if key in row:
                    row[key] = _day(row[key])
        return rows, ""

    return ReportList(
        conn, session, "cheque_register", "Cheque Register", columns, fetch, totals=("amount",),
        filters=(("status", "Status", status),),
    )  # fmt: skip


def cash_book_list(conn: sqlite3.Connection, session: Session) -> ReportList:
    account = DropdownField(queries.choices(conn, "accounts"))
    start, end = OptionalDateField(), OptionalDateField()
    columns = [
        ("date", "Date"), ("source", "Source"), ("reference", "Reference"), ("party_head", "Party / Head / Worker"),
        ("money_in", "Money In"), ("money_out", "Money Out"), ("balance", "Balance"),
    ]  # fmt: skip

    def fetch() -> tuple[list[dict[str, Any]], str]:
        chosen = account.value()
        if not chosen:
            return [], "Choose an account"
        rows, totals = finance_queries.cash_book(conn, session, chosen, start.value(), end.value())
        for row in rows:
            if "date" in row:
                row["date"] = _day(row["date"])
        words = [("opening", "Opening"), ("in", "In"), ("out", "Out"), ("closing", "Closing")]
        return rows, _totals_text(totals, words)

    return ReportList(
        conn, session, "cash_book", "Cash and Bank Book", columns, fetch, totals=("money_in", "money_out"),
        filters=(("reference", "Account", account), ("date", "From", start), ("date", "To", end)),
    )  # fmt: skip


class CostSheetPage(QWidget):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        self.conn, self.session = conn, session
        self.month = QComboBox()
        today = date.today()
        for back in range(24):
            year, month = divmod(today.year * 12 + today.month - 1 - back, 12)
            self.month.addItem(f"{date(year, month + 1, 1):%B %Y}", f"{year}-{month + 1:02}")
        self.month.setCurrentIndex(1)  # the month just ended
        self.head, self.foot = QLabel(), QLabel()
        for label in (self.head, self.foot):
            label.setWordWrap(True)
        self._data: dict[str, Any] = {}
        self.lock_btn = QPushButton()
        self.lock_btn.clicked.connect(self.toggle_lock)
        columns = [("line", "Where the money went"), ("amount", "Rs"), ("per_meter", "Per meter"), ("share", "Share")]
        self.model = RowsModel(columns, self._fetch, page_size=200)
        self.table = QTableView()
        self.table.setModel(self.model)
        self.table.setEditTriggers(QTableView.EditTrigger.NoEditTriggers)
        self.table.horizontalHeader().setMinimumSectionSize(120)
        self.table.horizontalHeader().setStretchLastSection(True)
        help = ScreenHelp(conn, session, "cost_sheet")
        HelpHeader(self.table, help, [key for key, _ in columns])
        self.list_view = ListView(self.table, title="Monthly Cost Sheet")
        bar = FlowLayout()
        bar.addLabelled(QLabel("Month"), self.month)
        bar.addWidget(self.lock_btn)
        layout = QVBoxLayout(self)
        layout.addLayout(bar)
        layout.addWidget(self.head)
        layout.addWidget(self.list_view, 1)  # spare height goes to the list, not the filters
        layout.addWidget(self.foot)
        self.month.currentIndexChanged.connect(lambda _: self.model.reload())
        self.reload()

    def _fetch(self, offset: int, limit: int) -> list[dict[str, Any]]:
        if not offset:
            self._show()
        return list(self._data.get("lines", []))[offset : offset + limit]

    def _show(self) -> None:
        try:
            data = finance_queries.cost_sheet(self.conn, self.session, self.month.currentData())
        except DomainError as exc:
            self._data = {}
            self.head.setText(str(exc))
            self.foot.setText("")
            self.lock_btn.hide()
            return
        self._data = data
        year, number = map(int, data["month"].split("-"))
        before = f"{year - (number == 1)}-{(number - 2) % 12 + 1:02}"
        last = finance_queries.cost_sheet(self.conn, self.session, before)

        def rs(value: Decimal | None) -> str:
            return "-" if value is None else display(value)

        self.head.setText(
            f"This month you made {rs(data['meters'])} meters of cloth (job work apart: {rs(data['job_meters'])} m).\n"
            f"Total cost: Rs {rs(data['total'])}    Grey cost per meter: Rs {rs(data['per_meter'])}    "
            f"Printed: Rs {rs(data['printed'])} per m    Packed: Rs {rs(data['packed'])} per unit"
            + ("    LOCKED" if data["locked"] else "")
            + f"\nLast month: {rs(last['meters'])} m, total Rs {rs(last['total'])}, "
            f"grey Rs {rs(last['per_meter'])} per m, profit Rs {rs(last['profit'])}"
        )
        qualities = "\n".join(f"{name}: {rs(m)} m at Rs {rs(cost)}" for name, m, cost in data["qualities"])
        by_type = ", ".join(f"{kind} {rs(value)}" for kind, value in data["sales_by_type"].items())
        note = " (selling below cost)" if data["profit"] < 0 else ""
        self.foot.setText(
            f"Cost per meter by quality:\n{qualities}\n"
            f"Sales: {rs(data['sales'])} ({by_type})    Cost of goods sold: {rs(data['cost_of_goods'])}    "
            f"Other income: {rs(data['other_income'])}    Profit estimate: {rs(data['profit'])}{note}"
        )
        self.lock_btn.setText("Unlock month" if data["locked"] else "Lock month")
        ended = data["month"] < f"{date.today():%Y-%m}"
        self.lock_btn.setVisible(self.session.role == "owner" and ended and is_on(self.conn, "month_lock"))

    def toggle_lock(self) -> None:
        locked = not self._data.get("locked")
        values = {
            "date": date.today(),
            "month": self._data["month"],
            "locked": locked,
            "cost_per_meter": self._data.get("per_meter") if locked else None,
        }
        try:
            DocumentService(self.conn, self.session).save("month_lock", values, accept_warnings=True)
        except DomainError as exc:
            self.foot.setText(str(exc))
            return
        self.model.reload()

    def reload(self) -> None:
        self.model.reload()

    def showEvent(self, event: QShowEvent) -> None:  # noqa: N802
        self.reload()
        super().showEvent(event)


class FinanceTabs(QTabWidget):
    def add(self, title: str, page: QWidget) -> None:
        self.addTab(page, title)

    def load(self, doc_id: str) -> None:
        """From a Detail View's Edit button: the tab that enters this kind of entry."""
        for number in range(self.count()):
            page = self.widget(number)
            if isinstance(page, DocumentPage):
                row = page.conn.execute("SELECT doc_type FROM document WHERE id=?", (doc_id,)).fetchone()
                if row and row[0] == page.spec.doc_type:
                    self.setCurrentIndex(number)
                    page.load(doc_id)
                    return

    def reload(self) -> None:
        for number in range(self.count()):
            reload = getattr(self.widget(number), "reload", None)
            if reload:
                reload()


class PayablesTabs(FinanceTabs):
    pay_requested = Signal(str, str)

    def __init__(self, conn: sqlite3.Connection, session: Session, store: Path | None) -> None:
        super().__init__()
        book = PayablesPage(conn, session)
        book.pay_requested.connect(self.pay_requested.emit)
        self.add("Payables", book)
        self.add("Purchase Bills", entry_page("purchase_bill", conn, session, store))


class ReceivablesTabs(FinanceTabs):
    receive_requested = Signal(str, str)

    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__()
        book = ReceivablesList(conn, session)
        book.receive_requested.connect(self.receive_requested.emit)
        self.add("Receivables", book)


def finance_page(key: str, conn: sqlite3.Connection, session: Session, store: Path | None) -> QWidget | None:
    """The page of a Finance menu key, or None for a key that is not here."""
    if key == "finance.payables":
        return PayablesTabs(conn, session, store)
    if key == "finance.receivables":
        return ReceivablesTabs(conn, session)
    if key == "finance.receive_payment":
        return ReceiptPage(conn, session, store=store)
    if key == "finance.daily_expenses":
        return ExpensePage(conn, session, store=store)
    if key == "finance.cost_sheet":
        return CostSheetPage(conn, session)
    tabs = FinanceTabs()
    if key == "finance.party_ledger":
        tabs.add("Statement", party_ledger_list(conn, session))
        if session.permissions.can("finance.manual_ledger", "view"):
            tabs.add("Manual Entry", entry_page("ledger_entry", conn, session, store))
    elif key == "finance.cheque_register":
        tabs.add("Cheques", cheque_list(conn, session))
        tabs.add("Change Status", entry_page("cheque_status", conn, session, store))
    elif key == "finance.cash_bank_book":
        tabs.add("Book", cash_book_list(conn, session))
        tabs.add("Account Transfer", entry_page("account_transfer", conn, session, store))
        tabs.add("Daily Cash Closing", entry_page("cash_closing", conn, session, store))
    else:
        return None
    return tabs
