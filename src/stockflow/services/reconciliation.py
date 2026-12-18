"""Do the books agree (FIN-E4, INV-R)? Read only. Refused entries are left out, as in every total.

INV-R1 to R6 are checked as far as movements alone allow: stock never negative, and each place is only changed
by the documents that may change it. INV-R4 (beams against their length) and INV-R5 (cloth in stock against the
doffed thans) compare movements with the documents; INV-R2 and INV-R7 come with job work delivery.
"""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from dataclasses import dataclass
from decimal import Decimal

from stockflow.services import books
from stockflow.services.inventory.stock import than_status

_YARN = {"bora", "sizing_in", "sizing_out", "production", "adjustment"}
_SOURCES = {  # rule -> (place, documents allowed to change it)
    "INV-R1": (("tana_store", "bana_store"), _YARN),
    "INV-R2": (("at_sizing",), {"sizing_in", "sizing_out", "adjustment"}),
    "INV-R4": (("beams_ready", "on_loom"), {"sizing_out", "beam_load", "beam_finished", "production", "adjustment"}),
    "INV-R5": (("grey_cloth",), {"doffing", "sale", "return", "delivery", "adjustment"}),
    "INV-R6": (("waste",), {"sizing_out", "beam_finished", "production", "waste_sale", "adjustment"}),
}
_BILL_LEDGER = ("bora", "sizing_bill", "purchase_bill", "expense", "sales_invoice", "conversion_bill", "waste_sale")
_MIRRORED = {  # table -> the columns a reversal must undo
    "stock_movement": (("quantity", "quantity"),),
    "ledger_line": (("debit", "credit"), ("credit", "debit")),
    "cash_line": (("money_in", "money_out"), ("money_out", "money_in")),
    "bill_allocation": (("amount", "amount"),),
}


@dataclass(frozen=True)
class Finding:
    rule: str
    detail: str


def _stock(conn: sqlite3.Connection) -> Iterator[Finding]:
    group = "place, lot_id, beam_id, than_id, waste_source, sizing_input_id, owner, owner_party_id, unit"
    sql = f"SELECT {group}, dsum(quantity) AS total FROM stock_movement_live GROUP BY {group}"  # noqa: S608
    for row in conn.execute(sql):
        if Decimal(row["total"]) < 0:
            key = row["lot_id"] or row["beam_id"] or row["than_id"] or row["waste_source"]
            yield Finding("INV-05", f"{row['place']} {key} is {row['total']} {row['unit']}")
    for rule, (places, allowed) in _SOURCES.items():
        for row in conn.execute("SELECT place, source_type, source_no FROM stock_movement_live"):
            if row["place"] in places and row["source_type"] not in allowed:
                yield Finding(rule, f"{row['source_no']}: {row['source_type']} may not change {row['place']}")
    doffed = conn.execute(
        "SELECT than_id, count(*) AS n FROM stock_movement_live AS m "
        "WHERE source_type='doffing' AND reverses_id IS NULL "
        "AND NOT EXISTS (SELECT 1 FROM stock_movement_live WHERE reverses_id=m.id) "
        "GROUP BY than_id HAVING n > 1"
    )
    for row in doffed:
        yield Finding("INV-R8", f"than {row['than_id']} was doffed {row['n']} times")


def _reversals(conn: sqlite3.Connection) -> Iterator[Finding]:
    for table, pairs in _MIRRORED.items():
        sql = (
            f"SELECT r.source_no, o.id AS original, "  # noqa: S608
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
                yield Finding("INV-R9", f"{row['source_no']}: a reversal in {table} does not cancel its original")


def _money(conn: sqlite3.Connection) -> Iterator[Finding]:
    billed: dict[tuple[str, str, str], Decimal] = {}
    voided = {r[0] for r in conn.execute("SELECT bill_id FROM bill_void_live")}
    for bill in conn.execute("SELECT id, direction, party_id, source_id, total, bill_no FROM bill_live"):
        paid = conn.execute("SELECT dsum(amount) FROM bill_allocation_live WHERE bill_id=?", (bill["id"],)).fetchone()
        paid_total = Decimal(paid[0] or 0)
        if not 0 <= paid_total <= (0 if bill["id"] in voided else bill["total"]):
            yield Finding("FIN-E4 bill", f"{bill['bill_no']}: paid {paid_total} of {bill['total']}")
        key = (bill["source_id"], bill["party_id"], bill["direction"])
        billed[key] = billed.get(key, Decimal(0)) + (0 if bill["id"] in voided else bill["total"])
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
            yield Finding("FIN-E4 ledger", f"document {source_id}: bills {total}, ledger {posted}")
    for row in conn.execute(
        "SELECT source_no FROM bill_allocation_live WHERE bill_id NOT IN (SELECT id FROM bill_live)"
    ):
        yield Finding("FIN-E4 bill", f"{row[0]}: paid on a bill that does not count")
    for row in conn.execute("SELECT source_no FROM cash_line_live WHERE account_id NOT IN (SELECT id FROM account)"):
        yield Finding("FIN-E4 account", f"{row[0]}: money on an unknown account")
    for row in conn.execute("SELECT id, name FROM account"):
        if books.account_balance(conn, row["id"]) is None:  # raises on an unreadable amount
            yield Finding("FIN-E4 account", row["name"])


def _beams(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R4: a beam is ready once or on a loom, and never holds more meters than it was made with."""
    for beam in conn.execute("SELECT id, beam_no, length FROM beam"):
        ready = books.stock_balance(conn, "beams_ready", beam_id=beam["id"])
        meters = books.stock_balance(conn, "on_loom", beam_id=beam["id"])
        if ready not in (0, 1):
            yield Finding("INV-R4", f"beam {beam['beam_no']} is ready {ready} times")
        elif ready == 1 and meters != 0:
            yield Finding("INV-R4", f"beam {beam['beam_no']} is ready and on a loom")
        if meters > Decimal(beam["length"]):
            yield Finding("INV-R4", f"beam {beam['beam_no']} has {meters} m, more than its {beam['length']} m")
    known = {r[0] for r in conn.execute("SELECT id FROM beam")}
    for row in conn.execute(
        "SELECT beam_id, dsum(quantity) AS total FROM stock_movement_live "
        "WHERE place IN ('beams_ready','on_loom') GROUP BY beam_id"
    ):
        if row["beam_id"] not in known and Decimal(row["total"]) != 0:
            yield Finding("INV-R4", f"beam {row['beam_id']} has stock but no Sizing Output")


def _cloth(conn: sqlite3.Connection) -> Iterator[Finding]:
    """INV-R5: the cloth in stock by quality and by than is the same meters, and every meter has a doffed than."""
    by_than = Decimal(0)
    for row in conn.execute("SELECT id FROM than"):
        by_than += than_status(conn, row["id"])[1]
    in_stock = books.stock_balance(conn, "grey_cloth")
    if by_than != in_stock:
        yield Finding("INV-R5", f"grey cloth is {in_stock} m by place but {by_than} m by than")


def reconcile(conn: sqlite3.Connection) -> list[Finding]:
    return [*_stock(conn), *_beams(conn), *_cloth(conn), *_reversals(conn), *_money(conn)]
