"""The Integrity Check (PRD Part 14 §10.7, Part 18; BR-93, FIN-E4, INV-R). Read only: nothing is ever fixed; a
correction is a normal entry. Refused entries are left out, as in every total.

Each check is one function registered with `@check`; a later step adds its own the same way. `run_checks` is what a
screen shows: figures are withheld from a user who cannot see the fields they come from. The run is on this PC's
copy, which may hold entries not yet uploaded (SYNC-32).

INV-R1 to R6 are checked as far as movements alone allow: stock never negative, and each place is only changed
by the documents that may change it. INV-R4 (beams against their length) and INV-R5 (cloth in stock against the
doffed thans) compare movements with the documents. Closed sizing orders (INV-R2), finished beams (INV-R3, INV-R4)
and Daily Production against Doffing (INV-R14) have their own checks. INV-R7 holds by construction: wastage is what
is left of the yarn received (queries.job_reconciliation).
"""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Iterable, Iterator
from dataclasses import dataclass, replace
from datetime import datetime
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import DomainError
from stockflow.domain.fields import FIELDS
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.services import books
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import effective
from stockflow.services.inventory.stock import than_status
from stockflow.services.ops.worker_advances import outstanding
from stockflow.services.user_admin_service import AdminGateway
from stockflow.sync.pull import Stream

LOCAL_COPY = "local copy"
SERVER = "server"
RUN_RPC = "sf_run_integrity_check"


@dataclass(frozen=True)
class Record:
    kind: str  # as detail_service.Ref: "document" or a stock item, so a screen can open it
    id: str
    label: str


@dataclass(frozen=True)
class Finding:
    rule: str
    subject: str  # what is wrong, with no quantity or amount in it
    records: tuple[Record, ...] = ()
    figures: str = ""  # the quantities or amounts: only for a user who may see the check's fields
    difference: Decimal | None = None

    @property
    def detail(self) -> str:
        return f"{self.subject} ({self.figures})" if self.figures else self.subject


@dataclass(frozen=True)
class Check:
    key: str
    title: str
    run: Callable[[sqlite3.Connection], Iterable[Finding]]
    fields: tuple[str, ...] = ()  # Field Visibility keys the figures come from; hiding any one withholds them


@dataclass(frozen=True)
class CheckResult:
    key: str
    title: str
    findings: tuple[Finding, ...]

    @property
    def passed(self) -> bool:
        return not self.findings


@dataclass(frozen=True)
class Report:
    results: tuple[CheckResult, ...]
    source: str = LOCAL_COPY

    @property
    def passed(self) -> bool:
        return all(r.passed for r in self.results)


CHECKS: dict[str, Check] = {}
_Run = Callable[[sqlite3.Connection], Iterable[Finding]]


def check(key: str, title: str, *, fields: tuple[str, ...] = ()) -> Callable[[_Run], _Run]:
    """Register a check. Put quantities and amounts in `figures` and `difference`, and name their fields."""

    def add(run: _Run) -> _Run:
        CHECKS[key] = Check(key, title, run, fields)
        return run

    return add


def _document(source_id: str, label: str) -> tuple[Record, ...]:
    return (Record("document", source_id, label),)


def _item(conn: sqlite3.Connection, kind: str, table: str, column: str, item_id: str) -> Record:
    row = conn.execute(f"SELECT {column} FROM {table} WHERE id=?", (item_id,)).fetchone()  # noqa: S608
    return Record(kind, item_id, row[0] if row else item_id)


_QUANTITIES = (
    "movement_history.quantity",
    "yarn_stock.balance",
    "beam_stock.meters_left",
    "grey_cloth_stock.meters",
    "waste_stock.balance",
)
_AMOUNTS = (
    "payables.total",
    "payables.paid",
    "payment.amount",
    "bora_entry.bill_total",
    "sizing_output.bill",
    "job_work_delivery.amount",
    "waste_sale.amount",
    "debit_note.amount",
    "direct_beam.amount",
    "process_receipt.bill",
)


@check("stock_never_negative", "Stock never negative", fields=_QUANTITIES)
def _negative(conn: sqlite3.Connection) -> Iterator[Finding]:
    group = "place, lot_id, beam_id, than_id, waste_source, sizing_input_id, owner, owner_party_id, unit"
    group += ", printed_lot_id, packed_lot_id, fent_lot_id, issue_id, sale_id"
    sql = f"SELECT {group}, dsum(quantity) AS total FROM stock_movement_live GROUP BY {group}"  # noqa: S608
    for row in conn.execute(sql):
        total = Decimal(row["total"])
        if total >= 0:
            continue
        if row["beam_id"]:
            record = _item(conn, "beam", "beam", "beam_no", row["beam_id"])
        elif row["than_id"]:
            record = _item(conn, "than", "than", "than_no", row["than_id"])
        elif row["lot_id"]:
            record = _item(conn, "yarn_lot", "yarn_lot", "lot_no", row["lot_id"])
        else:  # no screen of its own yet: waste and processed lots
            key = row["printed_lot_id"] or row["packed_lot_id"] or row["fent_lot_id"] or row["waste_source"]
            record = Record(row["place"], key, key)
        yield Finding(
            "INV-05", f"{row['place']} {record.label} is below zero", (record,), f"{total} {row['unit']}", total
        )


_YARN = {
    "bora",
    "purchase_return",
    "client_return",
    "sizing_in",
    "sizing_out",
    "production",
    "bana_issue",
    "beam_finished",
    "doffing",
    "adjustment",
    "use_change",
    "waste_disposal",
}
_SOURCES = {  # rule -> (place, documents allowed to change it)
    "INV-R1": (("tana_store", "bana_store"), _YARN | {"opening", "sale", "return"}),
    "INV-R2": (("at_sizing",), {"sale", "return", "opening", "sizing_in", "sizing_out", "adjustment"}),
    "INV-R3": (("on_loom_bana",), {"opening", "production", "doffing", "beam_finished", "bana_issue", "beam_transfer"}),
    "INV-R4": (
        ("beams_ready", "on_loom"),
        {
            "opening",
            "sizing_out",
            "beam_receipt",
            "beam_load",
            "beam_transfer",
            "beam_finished",
            "production",
            "doffing",
            "adjustment",
        },
    ),
    "INV-R5": (
        ("grey_cloth",),
        {
            "dispatch",
            "opening",
            "doffing",
            "sale",
            "return",
            "delivery",
            "adjustment",
            "process_issue",
            "process_receipt",
            "inhouse_packing",
            "unpack",
            "regrade",
            "split",
        },
    ),
    "INV-R6": (
        ("waste",),
        {
            "sale",
            "opening",
            "sizing_out",
            "beam_finished",
            "production",
            "doffing",
            "waste_sale",
            "adjustment",
            "waste_disposal",
        },
    ),
}


@check("stock_sources", "Stock changed only by its own entries")
def _sources(conn: sqlite3.Connection) -> Iterator[Finding]:
    for rule, (places, allowed) in _SOURCES.items():
        for row in conn.execute("SELECT place, source_type, source_id, source_no FROM stock_movement_live"):
            if row["place"] in places and row["source_type"] not in allowed:
                subject = f"{row['source_no']}: {row['source_type']} may not change {row['place']}"
                yield Finding(rule, subject, _document(row["source_id"], row["source_no"]))


@check("one_doffing_per_than", "Every than is doffed once")
def _doffed_once(conn: sqlite3.Connection) -> Iterator[Finding]:
    doffed = conn.execute(
        "SELECT than_id, count(*) AS n FROM stock_movement_live AS m "
        "WHERE source_type='doffing' AND place='grey_cloth' AND reverses_id IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM stock_movement_live WHERE reverses_id=m.id) "
        "GROUP BY than_id HAVING n > 1"
    )
    for row in doffed:
        record = _item(conn, "than", "than", "than_no", row["than_id"])
        yield Finding("INV-R8", f"than {record.label} was doffed {row['n']} times", (record,))


@check("beam_length", "Beams against their length", fields=("beam_stock.length", "beam_stock.meters_left"))
def _beams(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R4: a beam is ready once or on a loom, and never holds more meters than it was made with."""
    for beam in conn.execute("SELECT id, beam_no, length FROM beam"):
        ready = books.stock_balance(conn, "beams_ready", beam_id=beam["id"])
        meters = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        length = Decimal(beam["length"])
        record = (Record("beam", beam["id"], beam["beam_no"]),)
        if ready not in (0, 1):
            yield Finding("INV-R4", f"beam {beam['beam_no']} is ready {ready} times", record)
        elif ready == 1 and meters != 0:
            yield Finding("INV-R4", f"beam {beam['beam_no']} is ready and on a loom", record)
        if meters > length:
            yield Finding(
                "INV-R4",
                f"beam {beam['beam_no']} holds more meters than it was made with",
                record,
                f"{meters} m, length {length} m",
                meters - length,
            )
    known = {r[0] for r in conn.execute("SELECT id FROM beam")}
    for row in conn.execute(
        "SELECT beam_id, dsum(quantity) AS total FROM stock_movement_live "
        "WHERE place IN ('beams_ready','on_loom') GROUP BY beam_id"
    ):
        if row["beam_id"] not in known and Decimal(row["total"]) != 0:
            record = (Record("beam", row["beam_id"], row["beam_id"]),)
            yield Finding("INV-R4", f"beam {row['beam_id']} has stock but no Sizing Output", record)


@check("grey_cloth", "Grey cloth by place and by than", fields=("grey_cloth_stock.meters",))
def _cloth(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R5: the cloth in stock by quality and by than is the same meters, and every meter has a doffed than."""
    by_than = Decimal(0)
    known: set[str] = set()
    for row in conn.execute("SELECT id FROM than"):
        known.add(row["id"])
        by_than += than_status(conn, row["id"])[1]
    in_stock = books.stock_balance(conn, "grey_cloth")
    if by_than == in_stock:
        return
    records = tuple(
        Record("document", row["source_id"], row["source_no"])
        for row in conn.execute(
            "SELECT DISTINCT than_id, source_id, source_no FROM stock_movement_live WHERE place='grey_cloth'"
        )
        if row["than_id"] not in known
    )
    yield Finding(
        "INV-R5",
        "grey cloth by place and by than are not the same",
        records,
        f"{in_stock} m by place, {by_than} m by than",
        in_stock - by_than,
    )


_MIRRORED = {  # table -> the columns a reversal must undo
    "stock_movement": (("quantity", "quantity"),),
    "ledger_line": (("debit", "credit"), ("credit", "debit")),
    "cash_line": (("money_in", "money_out"), ("money_out", "money_in")),
    "worker_line": (("amount", "amount"),),
    "bill_allocation": (("amount", "amount"),),
}


@check("reversals", "Cancelled and edited entries add to zero")
def _reversals(conn: sqlite3.Connection) -> Iterator[Finding]:
    for table, pairs in _MIRRORED.items():
        sql = (
            f"SELECT r.source_id, r.source_no, o.id AS original, "  # noqa: S608
            f"{', '.join(f'r.{a} AS r_{a}, o.{b} AS o_{b}' for a, b in pairs)}, "
            f"(SELECT count(*) FROM {table}_live WHERE reverses_id = r.reverses_id) AS times "
            f"FROM {table}_live AS r LEFT JOIN {table}_live AS o ON o.id = r.reverses_id "
            "WHERE r.reverses_id IS NOT NULL"
        )
        for row in conn.execute(sql):
            sign = -1 if len(pairs) == 1 else 1  # quantities are negated, the two money sides are swapped
            exact = row["original"] is not None and all(
                Decimal(str(row[f"r_{a}"])) == sign * Decimal(str(row[f"o_{b}"])) for a, b in pairs
            )
            if not exact or row["times"] > 1:
                subject = f"{row['source_no']}: a reversal in {table} does not cancel its original"
                yield Finding("INV-R9", subject, _document(row["source_id"], row["source_no"]))


@check("bill_paid", "Bills paid within their total", fields=_AMOUNTS)
def _bills_paid(conn: sqlite3.Connection) -> Iterator[Finding]:
    voided = {r[0] for r in conn.execute("SELECT bill_id FROM bill_void_live")}
    for bill in conn.execute("SELECT id, source_id, total, bill_no FROM bill_live"):
        paid = conn.execute("SELECT dsum(amount) FROM bill_allocation_live WHERE bill_id=?", (bill["id"],)).fetchone()
        paid_total = Decimal(paid[0] or 0)
        limit = Decimal(0) if bill["id"] in voided else bill["total"]
        if not 0 <= paid_total <= limit:
            yield Finding(
                "FIN-E4 bill",
                f"{bill['bill_no']}: paid is outside the bill",
                _document(bill["source_id"], bill["bill_no"]),
                f"paid {paid_total} of {bill['total']}",
                paid_total - limit,
            )
    for row in conn.execute(
        "SELECT source_id, source_no FROM bill_allocation_live WHERE bill_id NOT IN (SELECT id FROM bill_live)"
    ):
        subject = f"{row['source_no']}: paid on a bill that does not count"
        yield Finding("FIN-E4 bill", subject, _document(row["source_id"], row["source_no"]))


@check("money_allocated", "Payments against bills", fields=_AMOUNTS)
def _money_allocated(conn: sqlite3.Connection) -> Iterator[Finding]:
    """What a payment or receipt is set against is never more than its money (FIN-E4)."""
    for row in conn.execute(
        "SELECT id, doc_no, data ->> 'amount' AS amount FROM document_live WHERE doc_type IN ('payment', 'receipt')"
    ).fetchall():
        used = conn.execute("SELECT dsum(amount) FROM bill_allocation_live WHERE source_id=?", (row["id"],)).fetchone()
        gap = Decimal(used[0] or 0) - Decimal(row["amount"] or 0)
        if gap > 0:
            subject = f"{row['doc_no']}: set against bills is more than the money"
            yield Finding("FIN-E4", subject, _document(row["id"], row["doc_no"]), difference=gap)


@check("transfers", "Account transfers", fields=_AMOUNTS)
def _transfers(conn: sqlite3.Connection) -> Iterator[Finding]:
    for row in conn.execute(
        "SELECT source_id, min(source_no) AS no, dsum(money_in) AS money_in, dsum(money_out) AS money_out "
        "FROM cash_line_live WHERE source_type='transfer' GROUP BY source_id"
    ).fetchall():
        gap = Decimal(row["money_in"] or 0) - Decimal(row["money_out"] or 0)
        if gap:
            subject = f"{row['no']}: the transfer does not balance"
            yield Finding("BR-93", subject, _document(row["source_id"], row["no"]), difference=gap)


_BILL_LEDGER = (
    "bora",
    "sizing_bill",
    "purchase_bill",
    "expense",
    "sales_invoice",
    "conversion_bill",
    "waste_sale",
    "process_bill",
)


@check("bill_ledger", "Bills agree with the party ledger", fields=_AMOUNTS)
def _bills_ledger(conn: sqlite3.Connection) -> Iterator[Finding]:
    billed: dict[tuple[str, str, str], Decimal] = {}
    numbers: dict[str, str] = {}
    voided = {r[0] for r in conn.execute("SELECT bill_id FROM bill_void_live")}
    for bill in conn.execute("SELECT id, direction, party_id, source_id, total, bill_no FROM bill_live"):
        key = (bill["source_id"], bill["party_id"], bill["direction"])
        billed[key] = billed.get(key, Decimal(0)) + (0 if bill["id"] in voided else bill["total"])
        numbers[bill["source_id"]] = bill["bill_no"]
    marks = ", ".join("?" * len(_BILL_LEDGER))
    for (source_id, party_id, direction), total in billed.items():
        row = conn.execute(
            f"SELECT dsum(debit), dsum(credit) FROM ledger_line_live "  # noqa: S608
            f"WHERE source_id=? AND party_id=? AND source_type IN ({marks})",
            (source_id, party_id, *_BILL_LEDGER),
        ).fetchone()
        debit, credit = Decimal(row[0] or 0), Decimal(row[1] or 0)
        posted = credit - debit if direction == "payable" else debit - credit
        if posted != total:
            yield Finding(
                "FIN-E4 ledger",
                f"{numbers[source_id]}: the bill and the party ledger differ",
                _document(source_id, numbers[source_id]),
                f"bills {total}, ledger {posted}",
                total - posted,
            )


@check("money_accounts", "Cash and bank accounts")
def _accounts(conn: sqlite3.Connection) -> Iterator[Finding]:
    for row in conn.execute(
        "SELECT source_id, source_no FROM cash_line_live WHERE account_id NOT IN (SELECT id FROM account)"
    ):
        subject = f"{row['source_no']}: money on an unknown account"
        yield Finding("FIN-E4 account", subject, _document(row["source_id"], row["source_no"]))
    for row in conn.execute("SELECT id, name FROM account"):
        if books.account_balance(conn, row["id"]) is None:  # raises on an unreadable amount
            yield Finding("FIN-E4 account", row["name"], (Record("account", row["id"], row["name"]),))


_PAY_FIGURES = ("worker_ledger.paid", "worker_ledger.balance", "worker_earning.amount")
_EARNING = ("doffing", "beam_loading", "production")  # settled by adjustments, never reversed


def _expected(doc_type: str, data: dict[str, Any]) -> dict[str, Decimal] | None:
    """What a posted pay entry puts in each worker's ledger; None for a type that is not checked this way."""

    def d(value: Any) -> Decimal:
        return to_decimal(value or 0, "amount")

    found: dict[str, Decimal] = {}

    def add(worker: str, amount: Decimal) -> None:
        found[worker] = found.get(worker, Decimal(0)) + amount

    if doc_type in ("salary_sheet", "contract_sheet"):  # a contract sheet earns nothing new
        for line in data.get("lines") or []:
            gross = d(line.get("gross")) if doc_type == "salary_sheet" else Decimal(0)
            add(line["employee_id"], gross - d(line.get("other_deduction")))
    elif doc_type == "advance":
        add(data["employee_id"], -d(data.get("amount")))
    elif doc_type in ("advance_write_off", "earning_adjustment"):
        add(data["employee_id"], d(data.get("amount")))
    elif doc_type == "pay_worker":
        paid = d(data.get("amount")) - d(data.get("new_advance"))  # the rest is the Advance made with it
        add(data["employee_id"], -paid - d(data.get("other_deduction")))
    elif doc_type == "final_settlement":
        plus = d(data.get("gross")) + d(data.get("received")) + d(data.get("written_off_amount"))
        add(data["employee_id"], plus - d(data.get("other_deduction")) - d(data.get("amount")))
    else:
        return None
    return found


def _worker_name(conn: sqlite3.Connection, employee_id: str) -> str:
    row = conn.execute("SELECT name FROM employee WHERE id=?", (employee_id,)).fetchone()
    return row[0] if row else employee_id


@check("worker_balance", "Worker balances agree with their entries", fields=_PAY_FIGURES)
def _worker_balance(conn: sqlite3.Connection) -> Iterator[Finding]:
    """FIN-60: each ledger line is one a worker's entry should have made, so the balance (F-41) is right."""
    known = {r[0] for r in conn.execute("SELECT id FROM employee")}
    posted: dict[str, dict[str, Decimal]] = {}
    numbers: dict[str, str] = {}
    for line in conn.execute(
        "SELECT employee_id, kind, amount, source_id, source_no, reverses_id FROM worker_line_live"
    ):
        amount = Decimal(line["amount"])
        record = _document(line["source_id"], line["source_no"])
        if line["employee_id"] not in known:
            yield Finding("FIN-60", f"{line['source_no']}: a line of an unknown worker", record)
        plus = (line["kind"] in ("earned", "write_off")) == (line["reverses_id"] is None)
        if line["kind"] not in ("opening", "adjustment") and (amount > 0) != plus:
            subject = f"{line['source_no']}: a {line['kind']} line has the wrong sign"
            yield Finding("FIN-60", subject, record, f"{amount}", amount)
        workers = posted.setdefault(line["source_id"], {})
        workers[line["employee_id"]] = workers.get(line["employee_id"], Decimal(0)) + amount
        numbers[line["source_id"]] = line["source_no"]
    documents = {
        r["id"]: r
        for r in conn.execute("SELECT id, doc_no, doc_type, data, status FROM document_live UNION ALL "
                              "SELECT id, doc_no, doc_type, data, status FROM document WHERE status='cancelled'")
    }  # fmt: skip
    for source_id in documents.keys() | posted.keys():
        document = documents.get(source_id)
        ledger = posted.get(source_id, {})
        if document is None:
            continue  # an opening balance, or an entry this user's PC does not hold
        if document["status"] == "cancelled":
            wanted: dict[str, Decimal] | None = {}
        elif document["status"] == "active":
            wanted = _expected(document["doc_type"], json.loads(document["data"]))
        else:
            wanted = None
        if wanted is None:
            continue
        for worker in sorted(wanted.keys() | ledger.keys()):
            diff = ledger.get(worker, Decimal(0)) - wanted.get(worker, Decimal(0))
            if abs(diff) > Decimal("0.000001"):
                yield Finding(
                    "FIN-60",
                    f"{document['doc_no']}: the ledger of {_worker_name(conn, worker)} differs from the entry",
                    _document(source_id, document["doc_no"]),
                    f"ledger {ledger.get(worker, 0)}, entry {wanted.get(worker, 0)}",
                    diff,
                )
    for row in conn.execute("SELECT id, name FROM employee WHERE active=0"):
        balance = books.worker_balance(conn, row["id"])
        if balance:
            record = (Record("employee", row["id"], row["name"]),)
            yield Finding("FIN-69", f"{row['name']} is inactive with a balance", record, f"{balance}", balance)
    for row in conn.execute("SELECT id, doc_no, data FROM document_live WHERE doc_type='advance'"):
        left = outstanding(conn, row["id"], json.loads(row["data"])["amount"])
        if left < 0:
            subject = f"{row['doc_no']}: more was recovered than was advanced"
            yield Finding("FIN-60", subject, _document(row["id"], row["doc_no"]), f"{-left}", left)


@check("earnings_doffing", "Earnings agree with doffing", fields=_PAY_FIGURES)
def _earnings(conn: sqlite3.Connection) -> Iterator[Finding]:
    """Part 18: the shares of a than total 100%, and each earning is meters × share × rate."""
    for row in conn.execute("SELECT id, doc_no, data FROM document_live WHERE doc_type='doffing'"):
        data = json.loads(row["data"])
        shares = {x["employee_id"]: Decimal(x["pct"]) for x in data.get("shares") or []}
        record = _document(row["id"], row["doc_no"])
        total = sum(shares.values(), Decimal(0))
        if shares and total != 100:
            yield Finding("Part 18", f"{row['doc_no']}: the shares do not total 100%", record, f"{total}%", total - 100)
        meters = Decimal(str(data.get("pay_meters", data.get("meters")) or 0))
        earned: dict[str, Decimal] = {}
        rates: dict[str, Decimal] = {}
        for line in conn.execute(
            "SELECT employee_id, amount, rate FROM worker_line_live WHERE source_id=? AND source_type IN (?,?,?)",
            (row["id"], *_EARNING),
        ):
            earned[line["employee_id"]] = earned.get(line["employee_id"], Decimal(0)) + Decimal(line["amount"])
            if line["rate"] not in (None, ""):
                rates[line["employee_id"]] = Decimal(str(line["rate"]))
        for worker, amount in sorted(earned.items()):
            # an edit posts the difference without a rate; only a than earned once can be worked out again
            single = conn.execute(
                "SELECT count(*) FROM worker_line_live WHERE source_id=? AND employee_id=?", (row["id"], worker)
            ).fetchone()[0]
            share = meters * shares.get(worker, Decimal(0)) / 100
            if not share:
                wrong, wanted = bool(amount), Decimal(0)
            elif single == 1 and worker in rates:
                wanted = share * rates[worker]
                wrong = abs(amount - wanted) > Decimal("0.01")
            else:
                wrong, wanted = amount < 0, Decimal(0)
            if wrong:
                subject = f"{row['doc_no']}: the earning of {_worker_name(conn, worker)} is not meters × share × rate"
                yield Finding("Part 18", subject, record, f"earned {amount}, expected {wanted}", amount - wanted)


@check("sizing_closed", "Closed sizing orders add up", fields=(*_QUANTITIES, "sizing_output.wastage"))
def _sizing_closed(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R2: yarn sent = yarn in beams + returned + wastage, and nothing is left at the sizing unit."""
    for order in conn.execute("SELECT id, doc_no, weight FROM sizing_order WHERE status='Closed'").fetchall():
        received = Decimal(0)
        for row in conn.execute(
            "SELECT data FROM document_live WHERE doc_type='sizing_output' AND data ->> 'input_id'=?", (order["id"],)
        ):
            data = json.loads(row[0])
            received += sum((Decimal(b["yarn_lbs"]) for b in data["beams_in"]), Decimal(0))
            received += Decimal(data["returned"]) + Decimal(data.get("wastage") or 0)
        left = books.stock_balance(conn, "at_sizing", sizing_input_id=order["id"])
        sent = Decimal(order["weight"])
        if sent != received or left:
            yield Finding(
                "INV-R2",
                f"{order['doc_no']}: yarn sent is not yarn in beams, returned and wastage",
                _document(order["id"], order["doc_no"]),
                f"sent {sent} Pounds, accounted {received} Pounds, {left} Pounds at sizing",
                sent - received,
            )


_FINISHED = "SELECT beam_id FROM beam_load WHERE finished_on IS NOT NULL"


@check("bana_beam", "Bana of finished beams is used up", fields=_QUANTITIES)
def _bana_beam(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R3: bana issued = bana in the doffed cloth + wastage, so none is left on a finished beam."""
    for row in conn.execute(
        "SELECT beam_id, dsum(quantity) AS total FROM stock_movement_live "  # noqa: S608
        f"WHERE place='on_loom_bana' AND beam_id IN ({_FINISHED}) GROUP BY beam_id"
    ):
        total = Decimal(row["total"])
        if total:
            record = _item(conn, "beam", "beam", "beam_no", row["beam_id"])
            subject = f"beam {record.label}: bana issued is not bana in the cloth and wastage"
            yield Finding("INV-R3", subject, (record,), f"{total} Pounds left", total)


@check("finished_beam", "Finished beams add up", fields=("beam_stock.length", "beam_stock.meters_left"))
def _finished_beam(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R4: the whole beam length went onto the loom, and all of it is tana in the cloth or beam end."""
    for beam in conn.execute(f"SELECT id, beam_no, length FROM beam WHERE id IN ({_FINISHED})").fetchall():  # noqa: S608
        loaded = conn.execute(
            "SELECT dsum(quantity) FROM stock_movement_live "
            "WHERE place='on_loom' AND source_type='beam_load' AND beam_id=?",
            (beam["id"],),
        ).fetchone()[0]
        loaded, length = Decimal(loaded or 0), Decimal(beam["length"])
        left = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        if loaded != length or left:
            yield Finding(
                "INV-R4",
                f"beam {beam['beam_no']}: its length is not all tana used and beam end",
                (Record("beam", beam["id"], beam["beam_no"]),),
                f"length {length} m, loaded {loaded} m, {left} m left",
                loaded - length - left,
            )


@check("doffing_production", "Doffing has Daily Production")
def _doffing_production(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R14, CC-15: with Daily Production on, a than's loom has entries since the than before it."""
    if not is_on(conn, "daily_production"):
        return
    missing = conn.execute(
        "SELECT t.id, t.than_no, l.loom_no FROM than AS t LEFT JOIN loom AS l ON l.id = t.loom_id "
        "WHERE t.loom_id IS NOT NULL AND NOT EXISTS (SELECT 1 FROM production_row AS p "
        "  WHERE p.load_id IN (t.load_id, (SELECT data ->> 'prev_load_id' FROM document WHERE id = t.id)) "
        "  AND p.doc_date <= t.doc_date "
        "  AND p.doc_date >= coalesce((SELECT max(b.doc_date) FROM than AS b "
        "    WHERE b.load_id = t.load_id AND b.doc_date < t.doc_date), ''))"
    )
    for row in missing.fetchall():
        subject = f"{row['than_no']}: {row['loom_no']} has a doffing but no production entry"
        yield Finding("INV-R14", subject, _document(row["id"], row["than_no"]))


def _findings(conn: sqlite3.Connection, one: Check) -> tuple[Finding, ...]:
    try:
        return tuple(one.run(conn))
    except Exception as exc:  # unreadable data must show as a failed check, not end the run
        # the type only: the message may quote a value
        return (Finding(one.key, f"this check could not run ({type(exc).__name__})"),)


def _run_all(conn: sqlite3.Connection) -> tuple[CheckResult, ...]:
    was = conn.execute("PRAGMA query_only").fetchone()[0]
    conn.execute("PRAGMA query_only = ON")  # BR-93: a check never changes data
    try:
        return tuple(CheckResult(c.key, c.title, _findings(conn, c)) for c in CHECKS.values())
    finally:
        conn.execute(f"PRAGMA query_only = {int(was)}")


def _withheld(found: CheckResult) -> CheckResult:
    return replace(found, findings=tuple(replace(f, figures="", difference=None) for f in found.findings))


def run_checks(conn: sqlite3.Connection, session: Session | None) -> Report:
    """What a user is shown. With no session (the command line) no figure is given to anyone."""
    if session is not None:
        session.permissions.require("admin.integrity_check", "view")
    results = []
    for found in _run_all(conn):
        fields = CHECKS[found.key].fields
        may_see = session is not None and all(effective(conn, session, f).visible for f in fields)
        results.append(found if may_see else _withheld(found))
    return Report(tuple(results))


# -- the server's runs (nightly and on demand) ---------------------------------------------------------------------
def apply_run(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    conn.execute(
        "INSERT OR REPLACE INTO integrity_run (id, run_at, origin, run_by, passed, results, change_id) "
        "VALUES (?,?,?,?,?,?,?)",
        (row["id"], row["run_at"], row["origin"], row["run_by"], int(row["passed"]), json.dumps(row["results"]),
         row["change_id"]),
    )  # fmt: skip


STREAM = Stream("integrity_runs", "sf_pull_integrity_runs", "integrity_run", apply_run)


def server_report(conn: sqlite3.Connection, session: Session) -> Report | None:
    """The newest server run held on this PC. Figures are withheld again here: the PC may be shared (PERM-13)."""
    session.permissions.require("admin.integrity_check", "view")
    row = conn.execute("SELECT * FROM integrity_run ORDER BY change_id DESC LIMIT 1").fetchone()
    if row is None:
        return None
    results = []
    for check_ in json.loads(row["results"]):
        findings = tuple(
            Finding(
                f["rule"],
                f["subject"],
                tuple(Record(r["kind"], r["id"], r["label"]) for r in f["records"]),
                f["figures"],
                None if f["difference"] is None else Decimal(f["difference"]),
            )
            for f in check_["findings"]
        )
        found = CheckResult(check_["key"], check_["title"], findings)
        may_see = all(effective(conn, session, k).visible for k in check_["fields"] if k in FIELDS)
        results.append(found if may_see else _withheld(found))
    at = datetime.fromisoformat(row["run_at"]).astimezone()
    return Report(tuple(results), f"{SERVER}, {row['origin']} run of {at:%d-%m-%Y %H:%M}")


def run_on_server(gateway: AdminGateway | None) -> dict[str, Any]:
    """Network only, so it can run off the UI thread; store the answer with `apply_run`."""
    if gateway is None:
        raise DomainError("The server check needs internet and a signed-in server session.")
    return gateway.call_rpc(RUN_RPC, {})


def reconcile(conn: sqlite3.Connection) -> list[Finding]:
    """Every finding of every check, figures included. Not for showing to a user: use `run_checks`."""
    return [f for result in _run_all(conn) for f in result.findings]


@check("processing_per_issue", "Cloth sent for processing is all accounted for", fields=_QUANTITIES)
def _processing(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R10: Sent = Good + Rejected + Returned + Fents + Loss + Still at Processor; a closed issue holds none."""
    still = {
        r[0]: Decimal(r[1])
        for r in conn.execute(
            "SELECT issue_id, dsum(quantity) FROM stock_movement_live WHERE place='at_processor' GROUP BY issue_id"
        )
    }
    back = (
        "SELECT data ->> 'good_m', data ->> 'rejected_m', data ->> 'returned', data ->> 'fents', data ->> 'loss', "
        "data ->> 'close' FROM document_live WHERE doc_type='process_receipt' AND data ->> 'issue_id' = ?"
    )
    for issue in conn.execute(
        "SELECT id, doc_no, data ->> 'meters' AS meters FROM document_live WHERE doc_type='process_issue'"
    ).fetchall():
        receipts = conn.execute(back, (issue["id"],)).fetchall()
        out = sum((Decimal(v) for r in receipts for v in tuple(r)[:5]), Decimal(0))
        left = still.get(issue["id"], Decimal(0))
        record = _document(issue["id"], issue["doc_no"])
        # over-receipt is allowed (CC-25): more came back than was sent, and nothing is left there
        gap = Decimal(issue["meters"]) - out - left
        if gap > 0:
            yield Finding("INV-R10", f"{issue['doc_no']} does not add up", record, f"{gap} m", gap)
        if any(r[5] for r in receipts) and left:
            yield Finding("INV-R10", f"{issue['doc_no']} is closed but still holds cloth", record, f"{left} m", left)


@check("packed_lots", "Packed lots against their entries", fields=_QUANTITIES)
def _packed(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R11: cloth taken = pieces x length + fents + loss, and every new lot got what its entry says."""
    for doc in conn.execute(
        "SELECT id, doc_no, doc_type, data FROM document_live "
        "WHERE doc_type IN ('process_receipt', 'inhouse_packing', 'unpack')"
    ).fetchall():
        data = json.loads(doc["data"])
        record = _document(doc["id"], doc["doc_no"])
        if doc["doc_type"] == "inhouse_packing" or (doc["doc_type"] == "unpack" and data["repack"]):
            out = Decimal(data["pieces"]) * Decimal(data["piece_length_m"])
            gap = Decimal(data["meters"]) - out - Decimal(data["fents"]) - Decimal(data["loss"])
            if gap:
                yield Finding("INV-R11", f"{doc['doc_no']} does not add up", record, f"{gap} m", gap)
        for lot in data.get("lots") or []:
            key = f"{'fent' if lot['kind'] == 'fent' else lot['kind']}_lot_id"
            made = conn.execute(
                f"SELECT dsum(quantity) FROM stock_movement_live WHERE source_id=? AND {key}=?",  # noqa: S608
                (doc["id"], lot["id"]),
            ).fetchone()[0]
            gap = Decimal(lot["quantity"]) - Decimal(made or 0)
            if gap:
                yield Finding(
                    "INV-R11", f"lot {lot['lot_no']} differs from {doc['doc_no']}", record,
                    f"{gap} {lot['unit']}", gap,
                )  # fmt: skip


@check("moves_net", "Moves between places lose nothing", fields=_QUANTITIES)
def _moves_net(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R1, INV-R13: a use change nets to zero; a split or fent nets to its cut loss; a disposal takes its lbs."""
    wanted = {"use_change": lambda d: Decimal(0), "than_tool": lambda d: -Decimal(d["cut_loss"]),
              "waste_disposal": lambda d: Decimal(0) if d["action"] == "reuse" else -Decimal(d["lbs"])}  # fmt: skip
    for doc in conn.execute(
        "SELECT id, doc_no, doc_type, data FROM document_live "
        "WHERE doc_type IN ('use_change', 'than_tool', 'waste_disposal')"
    ).fetchall():
        total = conn.execute(
            "SELECT dsum(quantity) FROM stock_movement_live WHERE source_id=?", (doc["id"],)
        ).fetchone()[0]
        gap = Decimal(total or 0) - wanted[doc["doc_type"]](json.loads(doc["data"]))
        if gap:
            rule = "INV-R6" if doc["doc_type"] == "waste_disposal" else "INV-R1"
            yield Finding(rule, f"{doc['doc_no']} does not add up", _document(doc["id"], doc["doc_no"]), f"{gap}", gap)


@check("sold_dispatch", "Sold against dispatched", fields=_QUANTITIES)
def _sold_dispatch(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R12: every meter or piece sold is still waiting or on exactly one gatepass."""
    for row in conn.execute(
        "SELECT sale_id, source_no, dsum(quantity) AS total FROM stock_movement_live "
        "WHERE place='sold_awaiting_dispatch' GROUP BY sale_id"
    ).fetchall():
        left = Decimal(row["total"])
        sold = conn.execute(
            "SELECT dsum(quantity) FROM stock_movement_live WHERE place='sold_awaiting_dispatch' AND sale_id=? "
            "AND source_type<>'dispatch'",
            (row["sale_id"],),
        ).fetchone()[0]
        carried = conn.execute(
            "SELECT dsum(l.value ->> 'quantity') FROM document_live AS d, json_each(d.data, '$.lines') AS l "
            "WHERE d.doc_type='dispatch_gatepass' AND l.value ->> 'sale_id'=?",
            (row["sale_id"],),
        ).fetchone()[0]
        gap = Decimal(sold or 0) - Decimal(carried or 0) - left
        if gap or left < 0:
            doc = conn.execute("SELECT doc_no FROM document WHERE id=?", (row["sale_id"],)).fetchone()
            number = doc[0] if doc else row["source_no"]
            yield Finding("INV-R12", f"{number}: sold and dispatched do not agree", _document(row["sale_id"], number),
                          f"{gap}", gap)  # fmt: skip
