"""Finance entries (PRD Part 10): Purchase Bill, Receive Payment, cheque status, manual ledger entry, Account
Transfer, Daily Cash Closing, Daily Expenses and Lock Month. The server repeats each one (20270172000000_finance.sql).
"""

from __future__ import annotations

import sqlite3
from datetime import date, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display
from stockflow.services import approvals, books, duplicates
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.ops import advances
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    choice,
    document_data,
    need,
    need_party,
    number,
    q6,
    s,
    text,
)
from stockflow.services.ops.purchase import MODES, open_bills
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

CHEQUE_STATUSES = ("Deposited", "Cleared", "Bounced", "Cancelled")
# what a cheque may become from what it is now (FIN-12)
_NEXT = {
    "Pending": CHEQUE_STATUSES,
    "Deposited": ("Cleared", "Bounced", "Cancelled"),
    "Cleared": ("Bounced",),
}


def month_of(value: Any, fallback: date, name: str = "for_month") -> str:
    """For Month as YYYY-MM; empty = the month of the entry's date (PD-09)."""
    if not value:
        return f"{fallback:%Y-%m}"
    return f"{as_date(f'{str(value)[:7]}-01', name):%Y-%m}"


def _due(ctx: Context, data: dict[str, Any], party: dict[str, Any]) -> tuple[Decimal, date]:
    days = number(data, "credit_days", default=party.get("credit_days") or 0)
    return days, ctx.on + timedelta(days=int(days))


class PurchaseBill(DocType):
    name, title, menu, series = "purchase_bill", "Purchase Bill", "finance.payables", "purchase_bill"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"), "Supplier")
        head = need(conn, "expense_head", data.get("head_id"), "head_id")
        amount = number(data, "amount", positive=True)
        days, due = _due(ctx, data, party)
        ctx.warnings += [
            f"looks like a repeat: {line}"
            for line in duplicates.find(conn, "purchase_bill", {"party_id": party["id"], "date": ctx.on,
                                                                "total": amount})
        ]  # fmt: skip
        out = {
            "date": ctx.on.isoformat(),
            "for_month": month_of(data.get("for_month"), ctx.on),
            "party_id": party["id"],
            "supplier_invoice_no": text(data, "supplier_invoice_no"),
            "head_id": head["id"],
            "description": text(data, "description"),
            "amount": s(amount),
            "credit_days": s(days),
            "due_date": due.isoformat(),
        }

        def post(p: Posting) -> None:
            bill_id = p.bill("purchase", "payable", party["id"], bill_no=ctx.doc_no, due_date=due, total=amount)
            p.ledger("purchase_bill", party["id"], credit=s(amount) or "0")
            advances.apply(p, party["id"], bill_id)

        return Built(out, post, party_id=party["id"])


class Receipt(DocType):
    name, title, menu, series = "receipt", "Receive Payment", "finance.receive_payment", "receipt"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"))
        amount = number(data, "amount", positive=True)
        account = need(conn, "account", data.get("account_id"), "account_id")
        mode = choice(data, "mode", MODES, "Cash" if account["type"] == "Cash" else "Bank transfer")
        cheque = mode == "Cheque"
        if cheque and not is_on(conn, "cheques"):
            raise ValidationError("mode", "Cheques are switched off in Feature Control")
        cheque_no = text(data, "cheque_no", required=cheque)
        cheque_date = as_date(data.get("cheque_date") or ctx.on, "cheque_date") if cheque else None
        allocations = self._allocations(ctx, party["id"], amount, data.get("allocations"))
        owed = books.party_balance(conn, party["id"])
        if amount > owed:
            figure = "" if "balance" in hidden(conn, ctx.session, "receivables") else f" ({display(max(owed, ZERO))})"
            ctx.warnings.append(f"this is more than the receivable{figure}; the rest is an advance")
        allocated = sum((a for _, a in allocations), ZERO)
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "amount": s(amount),
            "account_id": account["id"],
            "mode": mode,
            "cheque_no": cheque_no,
            "cheque_date": cheque_date.isoformat() if cheque_date else None,
            "cheque_bank": text(data, "cheque_bank") if cheque else "",
            "reference": text(data, "reference"),
            "notes": text(data, "notes"),
            "allocations": [{"bill_id": b, "amount": s(a)} for b, a in allocations],
            "allocated": s(allocated),
            "advance": s(amount - allocated),
        }

        def post(p: Posting) -> None:
            p.ledger("receipt", party["id"], credit=s(amount) or "0")
            if not cheque:  # a cheque goes in when it is Cleared (FIN-10, PD-18)
                p.cash("receipt", account["id"], money_in=s(amount) or "0", party_id=party["id"])
            for bill_id, value in allocations:
                p.allocate("receipt", bill_id, value)

        return Built(out, post, party_id=party["id"], creates=[f"cheque:{ctx.doc_id}"] if cheque else [])

    def _allocations(
        self, ctx: Context, party_id: str, amount: Decimal, given: list[dict[str, Any]] | None
    ) -> list[tuple[str, Decimal]]:
        bills = open_bills(ctx.conn, party_id, ctx.on, direction="receivable")
        if given is None:  # oldest first (FIN-06)
            left, out = amount, []
            for bill in bills:
                take = min(left, bill["balance"])
                if take > 0:
                    out.append((bill["id"], take))
                    left -= take
            return out
        balances = {b["id"]: b["balance"] for b in bills}
        out = []
        for row in given:
            value = number(row, "amount", default="0")
            if value == 0:
                continue
            bill_id = str(row.get("bill_id"))
            if value > balances.pop(bill_id, ZERO):
                raise ValidationError("allocations", "more than the invoice still has to be paid")
            out.append((bill_id, value))
        if sum((a for _, a in out), ZERO) > amount:
            raise ValidationError("allocations", "allocated is more than the amount")
        return out


def cheque_state(conn: sqlite3.Connection, cheque_id: str, skip: str = "") -> tuple[str, str, str]:
    """(status, date of the status, id of the entry that set it); ("Pending", "", "") when none."""
    row = conn.execute(
        "SELECT id, doc_date, data ->> 'status' AS status FROM document_live "
        "WHERE doc_type='cheque_status' AND data ->> 'cheque_id'=? AND id<>? "
        "ORDER BY doc_date DESC, created_at DESC, doc_no DESC LIMIT 1",
        (cheque_id, skip),
    ).fetchone()
    return (row["status"], row["doc_date"], row["id"]) if row else ("Pending", "", "")


def cheque(conn: sqlite3.Connection, cheque_id: Any) -> dict[str, Any]:
    """The payment or receipt made by cheque."""
    row = conn.execute(
        "SELECT id, doc_type, doc_no, doc_date, party_id FROM document_live "
        "WHERE id=? AND doc_type IN ('payment', 'receipt') AND data ->> 'mode'='Cheque'",
        (cheque_id,),
    ).fetchone()
    if row is None:
        raise ValidationError("cheque_id", "choose a cheque")
    return dict(row) | {"data": document_data(conn, row["id"])}


class ChequeStatus(DocType):
    name, title, menu, series = "cheque_status", "Cheque Status", "finance.cheque_register", "cheque_status"
    editable = False  # cancel it and record the status again

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        entry = cheque(conn, data.get("cheque_id"))
        status = choice(data, "status", CHEQUE_STATUSES)
        now, since, previous = cheque_state(conn, entry["id"], ctx.doc_id)
        if status not in _NEXT.get(now, ()):
            raise ValidationError("status", f"a {now} cheque cannot become {status}")
        if ctx.on.isoformat() < (since or entry["doc_date"]):
            raise ValidationError("date", "cannot be before the cheque's last status")
        received = entry["doc_type"] == "receipt"
        amount = Decimal(entry["data"]["amount"])
        account_id = entry["data"]["account_id"]
        if received and status == "Cleared":
            account_id = need(conn, "account", data.get("account_id") or account_id, "account_id")["id"]
        charge = number(data, "bounce_charge", default="0")
        if charge and (status != "Bounced" or not received):
            raise ValidationError("bounce_charge", "is only for a received cheque that bounced")
        cleared_into = None
        if now == "Cleared":
            cleared_into = document_data(conn, previous).get("account_id")
        out = {
            "date": ctx.on.isoformat(),
            "cheque_id": entry["id"],
            "cheque_no": entry["data"]["cheque_no"],
            "status": status,
            "account_id": account_id,
            "bounce_charge": s(charge),
            "amount": s(amount),
            "party_id": entry["party_id"],
            "notes": text(data, "notes"),
        }
        party = entry["party_id"]
        source = entry["doc_type"]

        def post(p: Posting) -> None:
            if status == "Cleared":
                money = {"money_in" if received else "money_out": s(amount) or "0"}
                p.cash("cheque_cleared", account_id, party_id=party, **money)
            elif status in ("Bounced", "Cancelled"):
                if received:
                    p.ledger("cheque_bounce", party, debit=s(amount) or "0")
                else:
                    p.ledger("cheque_bounce", party, credit=s(amount) or "0")
                if cleared_into:  # it had been counted as money: take it back
                    money = {"money_out" if received else "money_in": s(amount) or "0"}
                    p.cash("cheque_cleared", cleared_into, party_id=party, **money)
                p.release(source, entry["id"])
                if charge:
                    p.ledger("cheque_bounce", party, debit=s(charge) or "0")

        uses = [f"cheque:{entry['id']}"] + ([f"cheque_status:{previous}"] if previous else [])
        return Built(out, post, party_id=party, uses=uses, creates=[f"cheque_status:{ctx.doc_id}"])


class LedgerEntry(DocType):
    """A correction typed into a party's ledger (FIN-17)."""

    name, title, menu, series = "ledger_entry", "Manual Ledger Entry", "finance.manual_ledger", "ledger_entry"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        party = need_party(ctx.conn, data.get("party_id"))
        side = choice(data, "side", ("debit", "credit"))
        amount = number(data, "amount", positive=True)
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "side": side,
            "amount": s(amount),
            "entry_reason": text(data, "entry_reason", required=True),
        }

        def post(p: Posting) -> None:
            if side == "debit":
                p.ledger("manual", party["id"], debit=s(amount) or "0")
            else:
                p.ledger("manual", party["id"], credit=s(amount) or "0")

        return Built(out, post, party_id=party["id"])


class AccountTransfer(DocType):
    name, title, menu, series = "account_transfer", "Account Transfer", "finance.cash_bank_book", "account_transfer"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        source = need(conn, "account", data.get("account_id"), "account_id")
        target = need(conn, "account", data.get("to_account_id"), "to_account_id")
        if source["id"] == target["id"]:
            raise ValidationError("to_account_id", "choose a different account")
        amount = number(data, "amount", positive=True)
        if books.account_balance(conn, source["id"]) < amount:
            ctx.warnings.append(f"{source['name']} would go below zero")
        out = {
            "date": ctx.on.isoformat(),
            "account_id": source["id"],
            "to_account_id": target["id"],
            "amount": s(amount),
            "notes": text(data, "notes"),
        }

        def post(p: Posting) -> None:
            p.cash("transfer", source["id"], money_out=s(amount) or "0")
            p.cash("transfer", target["id"], money_in=s(amount) or "0")

        return Built(out, post)


def expected_cash(conn: sqlite3.Connection, account_id: str, on: date) -> Decimal:
    """The account's book balance at the end of `on` (F-29)."""
    opening = conn.execute("SELECT opening_balance FROM account WHERE id=?", (account_id,)).fetchone()
    row = conn.execute(
        "SELECT dsum(money_in), dsum(money_out) FROM cash_line_live WHERE account_id=? AND entry_date<=?",
        (account_id, on.isoformat()),
    ).fetchone()
    return Decimal(opening[0] if opening else 0) + Decimal(row[0] or 0) - Decimal(row[1] or 0)


class CashClosing(DocType):
    """Expected against counted cash; the difference is logged, never posted (FIN-15)."""

    name, title, menu, series = "cash_closing", "Daily Cash Closing", "finance.cash_bank_book", "cash_closing"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        account = need(conn, "account", data.get("account_id"), "account_id")
        counted = number(data, "counted")
        expected = q6(expected_cash(conn, account["id"], ctx.on))
        other = conn.execute(
            "SELECT doc_no FROM document_live WHERE doc_type='cash_closing' AND doc_date=? "
            "AND data ->> 'account_id'=? AND id<>?",
            (ctx.on.isoformat(), account["id"], ctx.doc_id),
        ).fetchone()
        if other:
            raise ValidationError("date", f"already closed by {other[0]}")
        out = {
            "date": ctx.on.isoformat(),
            "account_id": account["id"],
            "counted": s(counted),
            "expected": s(expected),
            "difference": s(counted - expected),
            "notes": text(data, "notes"),
        }
        if counted != expected:
            ctx.warnings.append(f"counted cash differs from the book by {display(counted - expected)}")
        return Built(out, lambda p: None)


class Expense(DocType):
    name, title, menu, series = "expense", "Expense", "finance.daily_expenses", "expense"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        head = need(conn, "expense_head", data.get("head_id"), "head_id")
        amount = number(data, "amount", positive=True)
        paid_from = data.get("paid_from") or None
        party = None
        due = ctx.on
        if paid_from:
            account = need(conn, "account", paid_from, "paid_from")
            if books.account_balance(conn, account["id"]) < amount:
                ctx.warnings.append(f"{account['name']} would go below zero")
        else:  # On credit: a bill to a party (Payables)
            party = need_party(conn, data.get("party_id"))
            _, due = _due(ctx, data, party)
        loom_id = data.get("loom_id") or None
        if loom_id:
            need(conn, "loom", loom_id, "loom_id")
        limit = Decimal(read(conn, "large_expense_approval_above"))
        if amount > limit and read(conn, "large_expense_action") == "warn":
            ctx.warnings.append(f"a large expense, above {display(limit)}")
        out = {
            "date": ctx.on.isoformat(),
            "for_month": month_of(data.get("for_month"), ctx.on),
            "head_id": head["id"],
            "description": text(data, "description"),
            "paid_to": text(data, "paid_to"),
            "amount": s(amount),
            "paid_from": paid_from,
            "party_id": party["id"] if party else None,
            "due_date": due.isoformat() if party else None,
            "loom_id": loom_id,
        }

        def post(p: Posting) -> None:
            if party is None:
                p.cash("expense", str(paid_from), money_out=s(amount) or "0")
                return
            bill_id = p.bill("expense", "payable", party["id"], bill_no=ctx.doc_no, due_date=due, total=amount)
            p.ledger("expense", party["id"], credit=s(amount) or "0")
            advances.apply(p, party["id"], bill_id)

        return Built(out, post, party_id=party["id"] if party else None)

    def approval(self, ctx: Context, data: dict[str, Any]) -> str:
        if read(ctx.conn, "large_expense_action") == "warn":
            return ""
        return approvals.large_expense(ctx.conn, ctx.session, data["amount"])


class MonthLock(DocType):
    """Lock or unlock one past month (FIN-55, BR-11). Its figures are kept as they stood at the lock."""

    name, title, menu, series = "month_lock", "Lock Month", "finance.cost_sheet", "month_lock"
    editable = False

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        if ctx.session.role != "owner":
            raise PermissionDenied("Only the Owner locks and unlocks a month")
        month = month_of(data.get("month") or None, ctx.on, "month")
        if month >= f"{date.today():%Y-%m}":
            raise ValidationError("month", "only a month that has ended can be locked")
        locked = bool(data.get("locked"))
        row = ctx.conn.execute("SELECT locked FROM month_lock WHERE month=?", (month,)).fetchone()
        if locked == bool(row and row[0]):
            raise ValidationError("month", f"{month} is already {'locked' if locked else 'open'}")
        out = {
            "date": ctx.on.isoformat(),
            "month": month,
            "locked": locked,
            "cost_per_meter": s(number(data, "cost_per_meter")) if locked and data.get("cost_per_meter") else None,
            "notes": text(data, "notes"),
        }

        def post(p: Posting) -> None:
            p.conn.execute(
                "INSERT INTO month_lock (month, locked) VALUES (?,?) "
                "ON CONFLICT (month) DO UPDATE SET locked=excluded.locked",
                (month, int(locked)),
            )

        return Built(out, post)


def latest_cost(conn: sqlite3.Connection, day: str) -> Decimal | None:
    """The grey cost per meter of the latest locked month up to this day: the provisional cost (PD-04)."""
    rows = conn.execute(
        "SELECT month FROM month_lock WHERE locked=1 AND month<=? ORDER BY month DESC", (day[:7],)
    ).fetchall()
    return next((cost for r in rows if (cost := locked_cost(conn, r[0])) is not None), None)


def locked_cost(conn: sqlite3.Connection, day: str) -> Decimal | None:
    """The final grey cost per meter of the day's month, once that month is locked (PD-04)."""
    month = day[:7]
    if not conn.execute("SELECT 1 FROM month_lock WHERE month=? AND locked=1", (month,)).fetchone():
        return None
    row = conn.execute(
        "SELECT data ->> 'cost_per_meter' FROM document_live WHERE doc_type='month_lock' AND data ->> 'month'=? "
        "AND data ->> 'locked'=1 ORDER BY created_at DESC LIMIT 1",
        (month,),
    ).fetchone()
    return Decimal(row[0]) if row and row[0] else None
