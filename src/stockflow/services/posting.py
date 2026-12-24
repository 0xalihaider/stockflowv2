"""Writing a document's effects on the four books (BR-01, INV-E1, FIN-E1), inside its one transaction.

A document service does: `with transaction(conn)`, return if `already_saved`, then a `Posting`, then `enqueue`
with `client_doc_id=post_id` and `post_id` in the payload. The server posts the same lines in the same order
(private.post_* in SQL), so both sides give every line the same id and a download never doubles it.
Keep `post_id` when an entry is sent again. Stock, credit and duplicate checks belong to each document.
"""

from __future__ import annotations

import hashlib
import sqlite3
import uuid
from collections.abc import Mapping
from dataclasses import dataclass, field
from datetime import date
from decimal import Decimal

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
from stockflow.services import books, gatepass
from stockflow.services.month_lock import check_month_open
from stockflow.sync.outbox import utc_now

# Worker Ledger types (PRD Part 11 §7.9) and their effect on what we owe the worker; 0 = the caller signs it (F-41)
WORKER_KINDS = {
    "opening": 0,
    "earned": 1,
    "adjustment": 0,
    "advance": -1,
    "loan": -1,
    "paid": -1,
    "deduction": -1,
    "write_off": 1,  # proposed sign, PD-80
}


# lines a document earns: never reversed, a change is settled by an adjustment (FIN-64, earnings.settle)
EARNING_SOURCES = ("doffing", "beam_loading", "production", "inhouse_packing", "unpack", "than_tool")


def line_id(post_id: str, book: str, number: int | str) -> str:
    """Same rule as private.line_id on the server."""
    return str(uuid.UUID(hashlib.md5(f"{post_id}|{book}|{number}".encode(), usedforsecurity=False).hexdigest()))


def derived_id(original: str, what: str) -> str:
    """The id of the one line that undoes another: the same on every PC and on the server (ADR-0003)."""
    return str(uuid.UUID(hashlib.md5(f"{original}|{what}".encode(), usedforsecurity=False).hexdigest()))


def already_saved(conn: sqlite3.Connection, post_id: str) -> bool:
    """True when this form was saved before (FIN-E6, SYNC-03). Ask inside the transaction."""
    return conn.execute("SELECT 1 FROM outbox WHERE client_doc_id=?", (post_id,)).fetchone() is not None


def _insert(conn: sqlite3.Connection, table: str, row: dict[str, object]) -> None:
    conn.execute(
        f"INSERT INTO {table} ({', '.join(row)}) VALUES ({', '.join('?' * len(row))})",  # noqa: S608
        list(row.values()),
    )


@dataclass
class Posting:
    conn: sqlite3.Connection
    post_id: str
    source_id: str
    source_no: str
    on: date
    user_id: str | None
    version: int = 1
    doc: str = ""  # the save these lines belong to, when a child entry posts them
    _count: dict[str, int] = field(default_factory=dict)

    def __post_init__(self) -> None:
        if not self.conn.in_transaction:
            raise RuntimeError("Posting must be used inside the document's transaction")
        check_month_open(self.conn, self.on)

    # -- one line in one book ------------------------------------------------
    def movement(
        self,
        source_type: str,
        place: str,
        quantity: Decimal | str | int,
        unit: str,
        *,
        owner: str = "own",
        owner_party_id: str | None = None,
        **keys: str,
    ) -> str:
        row = {
            "move_date": self.on.isoformat(),
            "place": place,
            "quantity": to_decimal(quantity, "quantity"),
            "unit": unit,
            "owner": owner,
            "owner_party_id": owner_party_id,
            **keys,
        }
        return self._add("stock_movement", source_type, row)

    def ledger(
        self, source_type: str, party_id: str, *, debit: Decimal | str = "0", credit: Decimal | str = "0"
    ) -> str:
        row = {
            "entry_date": self.on.isoformat(),
            "party_id": party_id,
            "debit": to_decimal(debit, "debit"),
            "credit": to_decimal(credit, "credit"),
        }
        return self._add("ledger_line", source_type, row)

    def write_off(self, number: int, quantity: Decimal, keys: Mapping[str, str]) -> None:
        """An automatic waste write-off line (BR-44). Its id has its own count: the server gives the same."""
        row = {
            "id": line_id(self.post_id, "waste_off", number),
            "move_date": self.on.isoformat(),
            "place": "waste",
            "quantity": quantity,
            "unit": "lbs",
            **keys,
            "source_type": "waste_disposal",
            "source_id": self.source_id,
            "source_no": self.source_no,
            "source_version": self.version,
        }
        _insert(self.conn, "stock_movement", {**row, **self._common()})

    def cash(
        self,
        source_type: str,
        account_id: str,
        *,
        money_in: Decimal | str = "0",
        money_out: Decimal | str = "0",
        party_id: str | None = None,
    ) -> str:
        row = {
            "entry_date": self.on.isoformat(),
            "account_id": account_id,
            "money_in": to_decimal(money_in, "money_in"),
            "money_out": to_decimal(money_out, "money_out"),
            "party_id": party_id,
        }
        return self._add("cash_line", source_type, row)

    def worker(
        self,
        source_type: str,
        employee_id: str,
        kind: str,
        amount: Decimal | str,
        *,
        quantity: Decimal | None = None,
        rate: Decimal | None = None,
        on: str | None = None,
        of: tuple[str, str] | None = None,
    ) -> str:
        """A Worker Ledger line (FIN-60). `amount` is positive; only opening and adjustment take a sign."""
        if kind not in WORKER_KINDS:
            raise ValidationError("kind", f"not a worker ledger type: {kind}")
        sign, value = WORKER_KINDS[kind], to_decimal(amount, "amount")
        if value == 0 or (sign and value < 0):
            raise ValidationError("amount", "more than nothing" if sign else "not nothing")
        if on:
            check_month_open(self.conn, on)
        row = {
            "entry_date": on or self.on.isoformat(),
            "employee_id": employee_id,
            "kind": kind,
            "amount": value * (sign or 1),
            "quantity": quantity,
            "rate": rate,
        }
        return self._add("worker_line", source_type, row, of)

    def bill(
        self,
        source_type: str,
        direction: str,
        party_id: str,
        *,
        bill_no: str,
        due_date: date,
        total: Decimal | str,
    ) -> str:
        row = {
            "direction": direction,
            "party_id": party_id,
            "bill_no": bill_no,
            "bill_date": self.on.isoformat(),
            "due_date": due_date.isoformat(),
            "total": to_decimal(total, "total"),
        }
        return self._add("bill", source_type, row)

    def allocate(
        self, source_type: str, bill_id: str, amount: Decimal | str, *, source: tuple[str, str] | None = None
    ) -> str:
        """`source` = (id, number) of the payment whose money this is, when another entry applies it."""
        value = to_decimal(amount, "amount")
        state = books.bill_state(self.conn, bill_id, self.on)
        if not 0 < value <= state.balance:
            raise ValidationError("amount", f"more than nothing and not above the bill balance {state.balance}")
        row = {"bill_id": bill_id, "amount": value, "entry_date": self.on.isoformat()}
        return self._add("bill_allocation", source_type, row, source)

    def release(self, source_type: str, source_id: str) -> None:
        """Take back what a payment or receipt put on bills: its cheque bounced (FIN-E7).

        The lines belong to this entry, so cancelling it puts the allocations back."""
        rows = self.conn.execute(
            "SELECT bill_id, dsum(amount) AS total FROM bill_allocation_live WHERE source_id=? "
            "GROUP BY bill_id ORDER BY bill_id",
            (source_id,),
        ).fetchall()
        for row in rows:
            value = Decimal(row["total"])
            if value:
                entry = {"bill_id": row["bill_id"], "amount": -value, "entry_date": self.on.isoformat()}
                self._add("bill_allocation", source_type, entry)

    def gatepass(self, data: gatepass.Gatepass, *, number: str | None = None) -> str:
        return gatepass.create(
            self.conn,
            data,
            user_id=self.user_id,
            pass_id=self._next("gatepass"),
            client_doc_id=self.doc or self.post_id,
            number=number,
        )

    def mark_returned(self, pass_id: str) -> None:
        gatepass.mark_returned(
            self.conn,
            pass_id,
            source_id=self.source_id,
            user_id=self.user_id,
            client_doc_id=self.doc or self.post_id,
            event_id=self._next("gatepass_event"),
        )

    # -- undo ------------------------------------------------------------------
    def reverse(self, *, reason: str, required: bool = True) -> None:
        """Undo everything this document still has on the books (BR-06). Cancel, or the first half of an edit."""
        if not reason.strip():
            raise ValidationError("reason", "required")
        undone = self._reverse_lines("stock_movement", lambda r: {"quantity": -r["quantity"]})
        undone += self._reverse_lines("ledger_line", lambda r: {"debit": r["credit"], "credit": r["debit"]})
        undone += self._reverse_lines("cash_line", lambda r: {"money_in": r["money_out"], "money_out": r["money_in"]})
        undone += self._reverse_lines(
            "worker_line",
            lambda r: {"amount": -r["amount"]},
            f"AND t.source_type NOT IN ({', '.join(repr(x) for x in EARNING_SOURCES)})",
        )
        undone += self._reverse_lines("bill_allocation", lambda r: {"amount": -r["amount"]})
        undone += self._void_bills(reason.strip()) + self._void_gatepasses(reason.strip())
        if required and not undone:
            raise ValidationError("entry", "nothing left to cancel")

    # -- internal ------------------------------------------------------------
    def _next(self, book: str) -> str:
        self._count[book] = self._count.get(book, 0) + 1
        return line_id(self.post_id, book, self._count[book])

    def _common(self) -> dict[str, object]:
        return {"created_by": self.user_id, "created_at": utc_now(), "client_doc_id": self.doc or self.post_id}

    def _add(self, table: str, source_type: str, row: Mapping[str, object], of: tuple[str, str] | None = None) -> str:
        new_id = self._next(table)
        source = {
            "source_type": source_type,
            "source_id": of[0] if of else self.source_id,
            "source_no": of[1] if of else self.source_no,
            "source_version": self.version,
        }
        _insert(self.conn, table, {"id": new_id, **row, **source, **self._common()})
        return new_id

    def _reverse_lines(self, table: str, flip, only: str = "") -> int:  # type: ignore[no-untyped-def]
        rows = self.conn.execute(
            f"SELECT * FROM {table}_live AS t WHERE source_id=? AND reverses_id IS NULL AND NOT EXISTS "  # noqa: S608
            f"(SELECT 1 FROM {table}_live AS r WHERE r.reverses_id = t.id) {only} ORDER BY id",
            (self.source_id,),
        ).fetchall()
        for row in rows:
            check_month_open(self.conn, row["move_date" if table == "stock_movement" else "entry_date"])
            new = dict(row) | flip(row) | {"id": derived_id(row["id"], f"rev|{self.post_id}"), "reverses_id": row["id"]}
            _insert(self.conn, table, new | {"source_version": self.version} | self._common())
        return len(rows)

    def _void_bills(self, reason: str) -> int:
        bills = self.conn.execute(
            "SELECT id, bill_date FROM bill_live WHERE source_id=? "
            "AND id NOT IN (SELECT bill_id FROM bill_void_live) ORDER BY id",
            (self.source_id,),
        ).fetchall()
        for bill in bills:
            check_month_open(self.conn, bill["bill_date"])
            self._release_advances(bill["id"])
            if books.bill_state(self.conn, bill["id"], self.on).paid:
                raise ValidationError("entry", "the bill is already paid by another entry; cancel that first")
            void = {"id": derived_id(bill["id"], f"void|{self.post_id}"), "bill_id": bill["id"]}
            _insert(
                self.conn, "bill_void", void | {"void_date": self.on.isoformat(), "reason": reason} | self._common()
            )
        return len(bills)

    def _release_advances(self, bill_id: str) -> None:
        """An advance used on this bill goes back to its payment before the bill is cancelled."""
        rows = self.conn.execute(
            "SELECT * FROM bill_allocation_live AS t WHERE bill_id=? AND source_type='advance' "
            "AND reverses_id IS NULL AND NOT EXISTS "
            "(SELECT 1 FROM bill_allocation_live AS r WHERE r.reverses_id = t.id) ORDER BY id",
            (bill_id,),
        ).fetchall()
        for row in rows:
            check_month_open(self.conn, row["entry_date"])
            new = dict(row) | {"amount": -row["amount"], "reverses_id": row["id"]}
            new["id"] = derived_id(row["id"], f"rev|{self.post_id}")
            _insert(self.conn, "bill_allocation", new | self._common())

    def _void_gatepasses(self, reason: str) -> int:
        passes = self.conn.execute(
            "SELECT id FROM gatepass_live WHERE source_id=? AND id NOT IN "
            "(SELECT gatepass_id FROM gatepass_event_live WHERE kind='voided') ORDER BY id",
            (self.source_id,),
        ).fetchall()
        for row in passes:
            _insert(
                self.conn,
                "gatepass_event",
                {"id": derived_id(row["id"], f"voided|{self.post_id}"), "gatepass_id": row["id"], "kind": "voided",
                 "at": utc_now(), "reason": reason} | self._common(),
            )  # fmt: skip
        return len(passes)
