"""The Dashboard (PRD Part 5): every card is a figure and the list behind it. Read only; nothing is stored.

A card is shown only when the role has its grant (and flag), its feature is on and its field is not hidden.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from dataclasses import dataclass, field
from datetime import date, datetime, timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied
from stockflow.domain.money import display, unit_label
from stockflow.domain.session import Session
from stockflow.services import books, min_stock, reconciliation
from stockflow.services.detail_service import DOCUMENT, Ref
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.ops import DocumentService, processor_stock, queries, sales
from stockflow.services.ops.base import ZERO
from stockflow.services.ops.finance import cheque_state
from stockflow.services.ops.finance_queries import cost_sheet, sales_of_month
from stockflow.services.posting import EARNING_SOURCES
from stockflow.services.settings_service import read

MONEY, COST = "dashboard.money_cards", "dashboard.cost_cards"


@dataclass
class Card:
    key: str  # also the field key `dashboard.<key>`
    title: str
    value: str
    columns: tuple[tuple[str, str], ...] = ()
    rows: list[dict[str, Any]] = field(default_factory=list)  # each may carry "ref": Ref for its Detail View


def _dmy(value: str | None) -> str:
    return f"{date.fromisoformat(value):%d-%m-%Y}" if value else ""


def _total(rows: list[dict[str, Any]], key: str = "amount") -> Decimal:
    return sum((r[key] for r in rows), ZERO)


def _rs(value: Decimal) -> str:
    return f"Rs {display(value)}"


# -- money ----------------------------------------------------------------------------------------------------------
def _balances(conn: sqlite3.Connection) -> list[tuple[str, str, Decimal]]:
    found = conn.execute(
        "SELECT p.id, p.party_name, dsum(l.debit) AS debit, dsum(l.credit) AS credit FROM ledger_line_live AS l "
        "JOIN party AS p ON p.id = l.party_id GROUP BY p.id ORDER BY p.party_name"
    ).fetchall()
    return [(r["id"], r["party_name"], Decimal(r["debit"] or 0) - Decimal(r["credit"] or 0)) for r in found]


def _party_card(conn: sqlite3.Connection, key: str, title: str, sign: int) -> Card:
    rows = [
        {"name": name, "amount": sign * balance, "ref": Ref("party", party)}
        for party, name, balance in _balances(conn)
        if sign * balance > 0
    ]
    return Card(key, title, _rs(_total(rows)), (("name", "Party"), ("amount", "Balance")), rows)


def _bills(conn: sqlite3.Connection, direction: str, today: date, due_to: date) -> list[dict[str, Any]]:
    rows = []
    for bill in conn.execute(
        "SELECT b.id, b.bill_no, b.source_id, b.due_date, p.party_name FROM bill_live AS b "
        "LEFT JOIN party AS p ON p.id = b.party_id WHERE b.direction=? AND b.due_date<=? "
        "AND b.id NOT IN (SELECT bill_id FROM bill_void_live) ORDER BY b.due_date, b.bill_no",
        (direction, due_to.isoformat()),
    ).fetchall():
        state = books.bill_state(conn, bill["id"], today)
        if state.balance > 0:
            rows.append(
                {"bill_no": bill["bill_no"], "name": bill["party_name"], "due": _dmy(bill["due_date"]),
                 "amount": state.balance, "ref": Ref(DOCUMENT, bill["source_id"])}
            )  # fmt: skip
    return rows


_BILL_COLUMNS = (("bill_no", "Bill No"), ("name", "Party"), ("due", "Due Date"), ("amount", "Balance"))


def _due_week(conn: sqlite3.Connection, today: date) -> Card:
    rows = _bills(conn, "payable", today, today + timedelta(days=7))
    return Card("due_this_week", "Due This Week", _rs(_total(rows)), _BILL_COLUMNS, rows)


def _overdue(conn: sqlite3.Connection, today: date) -> Card:
    rows = _bills(conn, "receivable", today, today - timedelta(days=1))
    return Card("overdue_buyers", "Overdue From Buyers", _rs(_total(rows)), _BILL_COLUMNS, rows)


def _accounts(conn: sqlite3.Connection, key: str, title: str, cash: bool) -> Card:
    rows = [
        {"name": r["name"], "amount": books.account_balance(conn, r["id"]), "ref": Ref("account", r["id"])}
        for r in conn.execute(
            "SELECT id, name FROM account WHERE (type='Cash')=? AND active=1 ORDER BY name", (int(cash),)
        ).fetchall()
    ]
    return Card(key, title, _rs(_total(rows)), (("name", "Account"), ("amount", "Balance")), rows)


def _pending_cheques(conn: sqlite3.Connection) -> Card:
    rows = []
    for r in conn.execute(
        "SELECT d.id, d.doc_no, d.data ->> 'cheque_no' AS cheque_no, d.data ->> 'cheque_date' AS on_date, "
        "d.data ->> 'amount' AS amount, p.party_name FROM document_live AS d LEFT JOIN party AS p ON p.id=d.party_id "
        "WHERE d.doc_type='receipt' AND d.data ->> 'mode'='Cheque' ORDER BY on_date, d.doc_no"
    ).fetchall():
        if cheque_state(conn, r["id"])[0] in ("Pending", "Deposited"):
            rows.append(
                {"doc_no": r["doc_no"], "cheque_no": r["cheque_no"], "name": r["party_name"],
                 "due": _dmy(r["on_date"]), "amount": Decimal(r["amount"] or 0), "ref": Ref(DOCUMENT, r["id"])}
            )  # fmt: skip
    columns = (("doc_no", "Receipt"), ("cheque_no", "Cheque No"), ("name", "Party"), ("due", "Cheque Date"),
               ("amount", "Amount"))  # fmt: skip
    return Card("pending_cheques", "Pending Cheques", _rs(_total(rows)), columns, rows)


def _over_limit(conn: sqlite3.Connection) -> Card:
    limits = {r["id"]: Decimal(r["credit_limit"] or 0) for r in conn.execute("SELECT id, credit_limit FROM party")}
    rows = [
        {"name": name, "amount": balance, "limit": limits[party], "ref": Ref("party", party)}
        for party, name, balance in _balances(conn)
        if limits.get(party) and balance > limits[party]
    ]
    columns = (("name", "Party"), ("amount", "Balance"), ("limit", "Credit Limit"))
    return Card("over_limit", "Buyers Over Credit Limit", str(len(rows)), columns, rows)


# -- this month -----------------------------------------------------------------------------------------------------
def _sales(conn: sqlite3.Connection, today: date) -> Card:
    by_type = sales_of_month(conn, f"{today:%Y-%m}")[2]
    rows: list[dict[str, Any]] = [
        {"type": kind.title(), "amount": by_type.get(kind, ZERO)} for kind in ("grey", "printed", "packed")
    ]
    rows += [{"type": k.title(), "amount": v} for k, v in by_type.items() if k not in ("grey", "printed", "packed")]
    value = "\n".join(f"{r['type']}: {_rs(r['amount'])}" for r in rows[:3])
    return Card("sales_month", "Sales This Month", value, (("type", "Type"), ("amount", "Sales less returns")), rows)


def _meters(conn: sqlite3.Connection, today: date) -> Card:
    rows = [
        {"doc_no": r["doc_no"], "date": _dmy(r["doc_date"]), "amount": Decimal(r["meters"] or 0),
         "ref": Ref(DOCUMENT, r["id"])}
        for r in conn.execute(
            "SELECT id, doc_no, doc_date, data ->> 'meters' AS meters FROM document_live "
            "WHERE doc_type='doffing' AND substr(doc_date, 1, 7)=? ORDER BY doc_date, doc_no",
            (f"{today:%Y-%m}",),
        ).fetchall()
    ]  # fmt: skip
    columns = (("doc_no", "Than"), ("date", "Doffed"), ("amount", "Meters"))
    return Card("meters_month", "Meters This Month", f"{display(_total(rows))} m", columns, rows)


def _cost_per_meter(conn: sqlite3.Connection, session: Session, today: date) -> Card:
    data = cost_sheet(conn, session, f"{today:%Y-%m}")
    value = "-" if data["per_meter"] is None else _rs(data["per_meter"])
    columns = (("line", "Cost line"), ("amount", "Rs"), ("per_meter", "Per meter"))
    return Card("cost_per_meter", "Cost per Meter (month to date)", value, columns, data["lines"])


def _expenses(conn: sqlite3.Connection, today: date) -> Card:
    month = f"{today:%Y-%m}"
    rows: list[dict[str, Any]] = [
        {"doc_no": r["doc_no"], "name": r["name"], "amount": Decimal(r["amount"] or 0), "ref": Ref(DOCUMENT, r["id"])}
        for r in conn.execute(
            "SELECT d.id, d.doc_no, h.name, d.data ->> 'amount' AS amount FROM document_live AS d "
            "LEFT JOIN expense_head AS h ON h.id = d.data ->> 'head_id' "
            "WHERE d.doc_type IN ('expense', 'purchase_bill') AND d.data ->> 'for_month'=? ORDER BY d.doc_date",
            (month,),
        ).fetchall()
    ]
    sources = ("salary_sheet", "final_settlement", "earning_adjustment", *EARNING_SOURCES)
    marks = ",".join("?" * len(sources))
    for r in conn.execute(
        "SELECT source_id, source_no, dsum(amount) AS amount FROM worker_line_live WHERE substr(entry_date, 1, 7)=? "  # noqa: S608
        f"AND kind IN ('earned', 'adjustment') AND source_type IN ({marks}) GROUP BY source_id, source_no",
        (month, *sources),
    ).fetchall():
        rows.append(
            {"doc_no": r["source_no"], "name": "Salaries and earnings", "amount": Decimal(r["amount"] or 0),
             "ref": Ref(DOCUMENT, r["source_id"])}
        )  # fmt: skip
    columns = (("doc_no", "Entry"), ("name", "Head"), ("amount", "Amount"))
    return Card("expenses_month", "Expenses This Month", _rs(_total(rows)), columns, rows)


def _workers(conn: sqlite3.Connection, key: str, title: str, sign: int) -> Card:
    rows = []
    for r in conn.execute(
        "SELECT e.id, e.name, dsum(w.amount) AS balance FROM employee AS e "
        "JOIN worker_line_live AS w ON w.employee_id = e.id GROUP BY e.id ORDER BY e.name"
    ).fetchall():
        balance = sign * Decimal(r["balance"] or 0)
        if balance > 0:
            rows.append({"name": r["name"], "amount": balance, "ref": Ref("employee", r["id"])})
    return Card(key, title, _rs(_total(rows)), (("name", "Worker"), ("amount", "Balance")), rows)


# -- the floor ------------------------------------------------------------------------------------------------------
def _where_is(conn: sqlite3.Connection) -> Card:
    """Meters and pieces at each stage (INV-R8); printers and packers are told apart by the party's role."""
    found: dict[tuple[str, str], Decimal] = {}
    for r in conn.execute(
        "SELECT m.place, m.unit, p.roles, dsum(m.quantity) AS total FROM stock_movement_live AS m "
        "LEFT JOIN party AS p ON p.id = m.processor_party_id WHERE m.place IN "
        "('grey_cloth', 'at_processor', 'printed', 'packed', 'sold_awaiting_dispatch') "
        "GROUP BY m.place, m.unit, p.roles"
    ).fetchall():
        stage = {
            "grey_cloth": "Grey in factory",
            "printed": "Printed in factory",
            "packed": "Packed",
            "sold_awaiting_dispatch": "Sold awaiting dispatch",
        }.get(r["place"])
        if stage is None:
            stage = "Printed at packers" if "Packer" in (r["roles"] or "") else "Grey at printers"
        unit = r["unit"] or "m"
        found[stage, unit] = found.get((stage, unit), ZERO) + Decimal(r["total"] or 0)
    order = ("Grey in factory", "Grey at printers", "Printed in factory", "Printed at packers", "Packed",
             "Sold awaiting dispatch")  # fmt: skip
    rows: list[dict[str, Any]] = [
        {"stage": stage, "unit": unit, "amount": total}
        for (stage, unit), total in sorted(found.items(), key=lambda x: order.index(x[0][0]))
        if total
    ]
    value = "\n".join(f"{r['stage']}: {display(r['amount'])} {unit_label(r['unit'])}" for r in rows) or "-"
    columns = (("stage", "Stage"), ("amount", "Quantity"), ("unit", "Unit"))
    return Card("where_is", "Cloth Where-Is", value, columns, rows)


def _too_long(conn: sqlite3.Connection, session: Session, today: date) -> Card:
    rows = [
        {"doc_no": x["doc_no"], "name": x["party_name"], "days": x["days_out"], "amount": x["still"],
         "ref": Ref(DOCUMENT, x["id"])}
        for x in processor_stock.rows(conn, session, today=today)
        if x["overdue"]
    ]  # fmt: skip
    columns = (("doc_no", "Issue"), ("name", "Processor"), ("days", "Days out"), ("amount", "Still out (m)"))
    return Card("too_long", "At Processor Too Long", str(len(rows)), columns, rows)


def _boras(conn: sqlite3.Connection) -> Card:
    rows = []
    for r in conn.execute(
        "SELECT l.id, l.lot_no, l.doc_id, t.total FROM yarn_lot AS l JOIN (SELECT lot_id, dsum(quantity) AS total "
        "FROM stock_movement_live WHERE place IN ('tana_store', 'bana_store') GROUP BY lot_id) AS t "
        "ON t.lot_id = l.id ORDER BY l.doc_date, l.lot_no"
    ).fetchall():
        if Decimal(r["total"] or 0) > 0:
            rows.append({"doc_no": r["lot_no"], "amount": Decimal(r["total"]), "ref": Ref(DOCUMENT, r["doc_id"])})
    return Card("pending_boras", "Pending Boras", str(len(rows)), (("doc_no", "Lot"), ("amount", "Pounds")), rows)


def _sizings(conn: sqlite3.Connection) -> Card:
    rows = [
        {"doc_no": r["doc_no"], "name": r["party_name"], "status": r["status"], "ref": Ref(DOCUMENT, r["id"])}
        for r in conn.execute(
            "SELECT s.id, s.doc_no, s.status, p.party_name FROM sizing_order AS s "
            "LEFT JOIN party AS p ON p.id = s.party_id WHERE s.status <> 'Closed' ORDER BY s.doc_date, s.doc_no"
        ).fetchall()
    ]
    columns = (("doc_no", "Sizing Input"), ("name", "Sizing Unit"), ("status", "Status"))
    return Card("pending_sizings", "Pending Sizings", str(len(rows)), columns, rows)


def _looms(conn: sqlite3.Connection, today: date) -> Card:
    tiles = queries.loom_board(conn, queries.work_date(conn, _noon(today)))
    rows = [{"loom": t["loom_no"], "status": t["status"], "ref": Ref("loom", t["loom_id"])} for t in tiles]
    count: dict[str, int] = {"Running": 0, "Stopped": 0, "Idle": 0}
    for row in rows:
        count[row["status"]] = count.get(row["status"], 0) + 1
    value = "\n".join(f"{status}: {n}" for status, n in count.items())
    return Card("looms", "Looms", value, (("loom", "Loom"), ("status", "Status")), rows)


def _noon(today: date) -> Any:
    from datetime import time

    return datetime.combine(today, time(12)).astimezone()


def _unsold(conn: sqlite3.Connection, today: date) -> Card:
    before = (today - timedelta(days=int(read(conn, "unsold_stock_days")))).isoformat()
    rows = [
        {"stage": "Grey", "doc_no": r["than_no"], "date": _dmy(r["doc_date"]), "ref": Ref(DOCUMENT, r["id"])}
        for r in conn.execute(
            "SELECT t.id, t.than_no, t.doc_date FROM than AS t WHERE t.doc_date<? AND EXISTS (SELECT 1 FROM "
            "stock_movement_live AS m WHERE m.than_id=t.id AND m.place='grey_cloth' GROUP BY m.than_id "
            "HAVING CAST(dsum(m.quantity) AS REAL) > 0) ORDER BY t.doc_date, t.than_no",
            (before,),
        ).fetchall()
    ]
    for r in conn.execute(
        "SELECT l.kind, l.lot_no, l.doc_date, l.doc_id FROM processed_lot AS l WHERE l.doc_date<? AND EXISTS "
        "(SELECT 1 FROM stock_movement_live AS m WHERE m.place IN ('printed', 'packed', 'fents') AND l.id IN "
        "(m.printed_lot_id, m.packed_lot_id, m.fent_lot_id) GROUP BY m.place "
        "HAVING CAST(dsum(m.quantity) AS REAL) > 0) ORDER BY l.doc_date, l.lot_no",
        (before,),
    ).fetchall():
        rows.append(
            {"stage": r["kind"].title(), "doc_no": r["lot_no"], "date": _dmy(r["doc_date"]),
             "ref": Ref(DOCUMENT, r["doc_id"])}
        )  # fmt: skip
    count: dict[str, int] = {}
    for row in rows:
        count[row["stage"]] = count.get(row["stage"], 0) + 1
    value = "\n".join(f"{stage}: {n}" for stage, n in count.items()) or "0"
    columns = (("stage", "Stage"), ("doc_no", "Than / Lot"), ("date", "Made"))
    return Card("unsold", f"Unsold Stock > {read(conn, 'unsold_stock_days')} days", value, columns, rows)


def _documents(conn: sqlite3.Connection, ids: list[str]) -> list[dict[str, Any]]:
    out = []
    for doc_id in ids:
        r = conn.execute(
            "SELECT d.id, d.doc_no, d.doc_date, p.party_name FROM document AS d "
            "LEFT JOIN party AS p ON p.id = d.party_id WHERE d.id=?",
            (doc_id,),
        ).fetchone()
        if r:
            out.append(
                {"doc_no": r["doc_no"], "name": r["party_name"], "date": _dmy(r["doc_date"]),
                 "ref": Ref(DOCUMENT, r["id"])}
            )  # fmt: skip
    return sorted(out, key=lambda x: x["doc_no"])


_DOC_COLUMNS = (("doc_no", "No"), ("name", "Party"), ("date", "Date"))


def _awaiting(conn: sqlite3.Connection) -> Card:
    rows = _documents(conn, list(dict.fromkeys(x["sale_id"] for x in sales.awaiting(conn))))
    days = read(conn, "awaiting_dispatch_alert_days")
    limit = date.today() - timedelta(days=days)
    late = sum(1 for x in rows if x["date"] and datetime.strptime(x["date"], "%d-%m-%Y").date() < limit)
    value = f"{len(rows)} ({late} over {days} days)" if late else str(len(rows))
    return Card("awaiting_dispatch", "Awaiting Dispatch", value, _DOC_COLUMNS, rows)


def _pending_exits(conn: sqlite3.Connection) -> Card:
    """Gatepasses made but not yet ticked Left (BR-73, PD-57)."""
    ids = [
        r[0]
        for r in conn.execute("SELECT id FROM document_live WHERE doc_type='dispatch_gatepass'").fetchall()
        if not sales.left_gate(conn, r[0])
    ]
    rows = _documents(conn, ids)
    return Card("pending_exits", "Pending Exits", str(len(rows)), _DOC_COLUMNS, rows)


def _low_bags(conn: sqlite3.Connection, session: Session) -> Card:
    found = min_stock.report(conn, session)
    rows = [
        {"name": x.name, "bags": x.bags, "minimum": x.minimum, "shortage": x.shortage, "status": x.status}
        for x in found.levels
    ]
    value = "Not synced yet" if found.problem else str(len(found.alerts))
    columns = (
        ("name", "Yarn Type"), ("bags", "Current Bags"), ("minimum", "Minimum"), ("shortage", "Shortage"),
        ("status", "Status"),
    )  # fmt: skip
    return Card("low_bags", "Low Bag Stock", value, columns, rows)


# -- the Owner ------------------------------------------------------------------------------------------------------
def _integrity(conn: sqlite3.Connection, session: Session) -> Card:
    """Failed checks of the newest server run; running them here on every visit would be too slow."""
    report = reconciliation.server_report(conn, session)
    rows = [
        {"check": result.title, "count": len(result.findings)}
        for result in (report.results if report else ())
        if result.findings
    ]
    value = str(len(rows)) if report else "Not run yet"
    return Card("integrity_alerts", "Integrity Alerts", value, (("check", "Check"), ("count", "Findings")), rows)


def _approvals(conn: sqlite3.Connection, session: Session) -> Card:
    rows = [
        {"doc_no": x["doc_no"], "kind": x["approval_kind"].replace("_", " "), "ref": Ref(DOCUMENT, x["id"])}
        for x in DocumentService(conn, session).requests()
    ]
    return Card("approvals", "Approvals", str(len(rows)), (("doc_no", "No"), ("kind", "Request")), rows)


def cards(conn: sqlite3.Connection, session: Session, today: date | None = None) -> list[Card]:
    session.permissions.require("dashboard", "view")
    today = today or date.today()
    can, flag = session.permissions.can, session.permissions.has_flag
    money, costs, owner = can(MONEY), can(COST), session.role == "owner"
    gone = hidden(conn, session, "dashboard")
    # a balance hidden on the finance screens stays hidden here (PERM-13)
    owed_to_us = money and "balance" not in hidden(conn, session, "receivables")
    we_owe = money and "balance" not in hidden(conn, session, "payables")
    pay = costs and flag("view_salaries")
    wanted: list[tuple[str, bool, Callable[[], Card]]] = [
        ("they_owe", owed_to_us, lambda: _party_card(conn, "they_owe", "Receivables", 1)),
        ("we_owe", we_owe, lambda: _party_card(conn, "we_owe", "Payables", -1)),
        ("due_this_week", we_owe, lambda: _due_week(conn, today)),
        ("overdue_buyers", owed_to_us, lambda: _overdue(conn, today)),
        ("cash_in_hand", money, lambda: _accounts(conn, "cash_in_hand", "Cash in Hand", True)),
        ("bank_balance", money, lambda: _accounts(conn, "bank_balance", "Bank Balance", False)),
        ("pending_cheques", money and is_on(conn, "cheques"), lambda: _pending_cheques(conn)),
        ("over_limit", owed_to_us and is_on(conn, "credit_limits"), lambda: _over_limit(conn)),
        ("sales_month", money, lambda: _sales(conn, today)),
        ("expenses_month", pay, lambda: _expenses(conn, today)),
        ("meters_month", True, lambda: _meters(conn, today)),
        ("cost_per_meter", costs and flag("view_costs_profit"), lambda: _cost_per_meter(conn, session, today)),
        ("where_is", is_on(conn, "processing"), lambda: _where_is(conn)),
        ("too_long", is_on(conn, "processing"), lambda: _too_long(conn, session, today)),
        ("owed_workers", pay, lambda: _workers(conn, "owed_workers", "Payable to Workers", 1)),
        ("advances_out", pay, lambda: _workers(conn, "advances_out", "Advances Outstanding", -1)),
        ("pending_boras", True, lambda: _boras(conn)),
        ("pending_sizings", True, lambda: _sizings(conn)),
        ("looms", True, lambda: _looms(conn, today)),
        (
            "low_bags",
            min_stock.offered(conn, session) and bool(min_stock.minimums(conn)),
            lambda: _low_bags(conn, session),
        ),
        ("unsold", True, lambda: _unsold(conn, today)),
        ("awaiting_dispatch", is_on(conn, "dispatch_gatepass"), lambda: _awaiting(conn)),
        (
            "pending_exits",
            is_on(conn, "dispatch_gatepass") and bool(read(conn, "dashboard_pending_exits")),
            lambda: _pending_exits(conn),
        ),
        ("integrity_alerts", owner, lambda: _integrity(conn, session)),
        ("approvals", owner and session.user_id is not None, lambda: _approvals(conn, session)),
    ]
    out = []
    for key, shown, build in wanted:
        if not shown or key in gone:
            continue
        try:
            out.append(build())
        except PermissionDenied:  # the card's screen is closed to this role
            continue
    return out
