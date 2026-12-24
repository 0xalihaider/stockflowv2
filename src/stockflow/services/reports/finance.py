"""Finance reports (PRD Part 13 §9.5). Balances, cheques and cash come from the Finance queries, so they cannot
disagree with those screens."""

from __future__ import annotations

import json
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.services import books
from stockflow.services.detail_service import Ref
from stockflow.services.ops.base import ZERO
from stockflow.services.ops.finance_queries import cash_book, cheques
from stockflow.services.reports.base import (
    AS_OF,
    Column,
    Report,
    Request,
    dec,
    dmy,
    doc_ref,
    documents,
    names,
    pct,
)

_BUCKETS = ("0-30", "31-60", "61-90", "90+")


def _balances(r: Request) -> list[dict[str, Any]]:
    """Σ debit − Σ credit up to the date; positive = they owe us (BR-03)."""
    found = r.conn.execute(
        "SELECT p.id, p.party_name, p.credit_limit, dsum(l.debit) AS debit, dsum(l.credit) AS credit "
        "FROM ledger_line_live AS l JOIN party AS p ON p.id = l.party_id WHERE l.entry_date <= ? "
        "GROUP BY p.id ORDER BY p.party_name",
        (r.end.isoformat(),),
    )
    rows = []
    for p in found:
        balance = dec(p["debit"]) - dec(p["credit"])
        limit = dec(p["credit_limit"])
        if not balance:
            continue
        rows.append(
            {
                "party": p["party_name"],
                "they_owe": balance if balance > 0 else None,
                "we_owe": -balance if balance < 0 else None,
                "balance": balance,
                "limit": limit or None,
                "limit_used": pct(balance, limit) if limit and balance > 0 else "",
                "ref": Ref("party", p["id"]),
            }
        )
    return rows


def _aging(r: Request, direction: str) -> list[dict[str, Any]]:
    """Open bills by party in age buckets, from the invoice date or the due date (F-34, EQ-04)."""
    by_due = r.option == "due"
    parties = names(r.conn, "party", "party_name")
    groups: dict[str, dict[str, Any]] = {}
    for bill in r.conn.execute(
        "SELECT id, party_id, bill_date, due_date FROM bill_live WHERE direction=? AND bill_date <= ? "
        "AND id NOT IN (SELECT bill_id FROM bill_void_live)",
        (direction, r.end.isoformat()),
    ).fetchall():
        state = books.bill_state(r.conn, bill["id"], r.end)
        if state.balance <= 0 or state.status == "Refused":
            continue
        start = date.fromisoformat(bill["due_date" if by_due else "bill_date"])
        row = groups.setdefault(
            bill["party_id"],
            {"party": parties.get(bill["party_id"], ""), "not_due": ZERO, **dict.fromkeys(_BUCKETS, ZERO),
             "total": ZERO, "ref": Ref("party", bill["party_id"])},
        )  # fmt: skip
        key = "not_due" if by_due and start > r.end else formulas.aging_bucket(r.end, start)
        row[key] += state.balance
        row["total"] += state.balance
    return sorted(groups.values(), key=lambda x: x["party"])


def _receivable_aging(r: Request) -> list[dict[str, Any]]:
    return _aging(r, "receivable")


def _payable_aging(r: Request) -> list[dict[str, Any]]:
    return _aging(r, "payable")


def _cheques(r: Request) -> list[dict[str, Any]]:
    rows = []
    for x in cheques(r.conn, r.session, today=r.today):
        on = x.get("cheque_date")
        if on and not r.start.isoformat() <= on <= r.end.isoformat():
            continue
        rows.append(x | {"cheque_date": dmy(on), "ref": doc_ref(x["id"])})
    return rows


def _cash_and_bank(r: Request) -> list[dict[str, Any]]:
    """Opening, in, out and closing of every account (F-29)."""
    rows = []
    for account in r.conn.execute("SELECT id, name, type FROM account ORDER BY type, name").fetchall():
        _, totals = cash_book(r.conn, r.session, account["id"], r.start, r.end)
        if not totals:  # the balance is hidden from this role
            _, totals = [], {}
        rows.append(
            {
                "account": account["name"],
                "type": account["type"],
                "opening": totals.get("opening"),
                "money_in": totals.get("in"),
                "money_out": totals.get("out"),
                "closing": totals.get("closing"),
                "ref": Ref("account", account["id"]),
            }
        )
    return rows


def _expenses(r: Request) -> list[dict[str, Any]]:
    """By head and For Month: every month that overlaps the date range (FIN-16)."""
    heads = names(r.conn, "expense_head", "name")
    first, last = f"{r.start:%Y-%m}", f"{r.end:%Y-%m}"
    groups: dict[tuple[str, str], list[Decimal]] = {}
    for d in documents(r, ("expense", "purchase_bill"), dated=False):
        data = json.loads(d["data"])
        month = data.get("for_month") or d["doc_date"][:7]
        if not first <= month <= last:
            continue
        sums = groups.setdefault((month, heads.get(data.get("head_id"), "")), [ZERO, ZERO])
        sums[0] += dec(data.get("amount"))
        sums[1] += 1
    return [
        {"month": f"{month[5:]}-{month[:4]}", "head": head, "entries": count, "amount": amount}
        for (month, head), (amount, count) in sorted(groups.items())
    ]


def _debit_notes(r: Request) -> list[dict[str, Any]]:
    parties = names(r.conn, "party", "party_name")
    return [
        {
            "date": dmy(d["doc_date"]),
            "doc_no": d["doc_no"],
            "party": parties.get(d["party_id"], ""),
            "amount": dec((data := json.loads(d["data"])).get("amount")),
            "notes": data.get("notes", ""),
            "ref": doc_ref(d["id"]),
        }
        for d in documents(r, ("debit_note",))
    ]


_AGING_COLUMNS = (
    Column("party", "Party"), Column("not_due", "Not yet due", total=True),
    *(Column(k, f"{k} days", total=True) for k in _BUCKETS), Column("total", "Total", total=True),
)  # fmt: skip
_BASIS = (("invoice", "Age from invoice date"), ("due", "Age from due date"))

REPORTS = (
    Report(
        "party_balances", "finance", "Party Balances",
        (
            Column("party", "Party"), Column("they_owe", "They owe us", total=True, field="party_ledger.balance"),
            Column("we_owe", "We owe", total=True, field="party_ledger.balance"),
            Column("balance", "Balance", total=True, field="party_ledger.balance"),
            Column("limit", "Credit limit", number=True, field="receivables.credit_limit"),
            Column("limit_used", "% of limit", field="receivables.limit_used"),
        ),
        _balances, dated=AS_OF,
    ),
    Report(
        "receivable_aging", "finance", "Receivable Aging", _AGING_COLUMNS, _receivable_aging, dated=AS_OF,
        options=_BASIS,
    ),
    Report(
        "payable_aging", "finance", "Payable Aging", _AGING_COLUMNS, _payable_aging, dated=AS_OF, options=_BASIS,
    ),
    Report(
        "cheques", "finance", "Cheques",
        (
            Column("cheque_date", "Cheque date"), Column("doc_no", "Entry"), Column("cheque_no", "Cheque No"),
            Column("direction", "Direction"), Column("party_name", "Party"), Column("bank", "Bank"),
            Column("amount", "Amount", total=True, field="cheque_register.amount"), Column("status", "Status"),
            Column("deposited_to", "Deposited to"),
        ),
        _cheques, features=("cheques",), filters=("direction", "status", "party_name"),
    ),
    Report(
        "cash_and_bank", "finance", "Cash and Bank",
        (
            Column("account", "Account"), Column("type", "Type"),
            Column("opening", "Opening", total=True, field="cash_book.balance"),
            Column("money_in", "In", total=True, field="cash_book.money_in"),
            Column("money_out", "Out", total=True, field="cash_book.money_out"),
            Column("closing", "Closing", total=True, field="cash_book.balance"),
        ),
        _cash_and_bank, filters=("type",),
    ),
    Report(
        "expenses_by_head", "finance", "Expenses by Head",
        (
            Column("month", "For Month"), Column("head", "Head"), Column("entries", "Entries", total=True),
            Column("amount", "Amount", total=True, field="expense.amount"),
        ),
        _expenses, filters=("month", "head"),
    ),
    Report(
        "debit_notes", "finance", "Debit Notes",
        (
            Column("date", "Date"), Column("doc_no", "Note"), Column("party", "Party"),
            Column("amount", "Amount", total=True, field="debit_note.amount"), Column("notes", "Notes"),
        ),
        _debit_notes, filters=("party",),
    ),
)  # fmt: skip
