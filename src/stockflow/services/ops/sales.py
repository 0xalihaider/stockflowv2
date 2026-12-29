"""Sales, Dispatch Gatepass and returns (PRD Part 9; BR-50 to BR-57, BR-73 to BR-76, INV-10, FIN-23, FIN-30 to
FIN-35, FIN-73).

An item is chosen as "kind|id" (grey, printed, packed, fent, tana, bana, waste). A sale holds it in Sold,
awaiting dispatch until a gatepass takes it out; with the Dispatch Gatepass switch off it leaves at once. A
gatepass `uses` its sales, so they cannot be changed until it is cancelled (BR-57), and a Left Gate entry
`uses` its gatepass the same way (BR-73, BR-75). Keep in step with private.doc_sale and its neighbours.
"""

from __future__ import annotations

import json
import sqlite3
from datetime import timedelta
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.money import display, unit_label
from stockflow.domain.session import Session
from stockflow.services import approvals, books
from stockflow.services.feature_service import is_on
from stockflow.services.ops import advances, final_cost, finance, waste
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
    one,
    q6,
    s,
    text,
)
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

# kind -> (place it is sold from, movement column, unit; "" = the lot's own)
SOURCES = {
    "grey": ("grey_cloth", "than_id", "m"),
    "printed": ("printed", "printed_lot_id", "m"),
    "packed": ("packed", "packed_lot_id", ""),
    "fent": ("fents", "fent_lot_id", "m"),
    "tana": ("tana_store", "lot_id", "lbs"),
    "bana": ("bana_store", "lot_id", "lbs"),
    "waste": ("waste", "waste_source", "lbs"),
}
COLUMNS = ("than_id", "printed_lot_id", "packed_lot_id", "fent_lot_id", "lot_id", "waste_source")
CLOTH = ("grey", "printed", "packed", "fent")
REASONS = ("Weaving fault", "Print fault", "Short length", "Wrong item", "Other")
_RATE_OF = {"printed": "rate_printed", "packed": "rate_packed"}


def parts(value: Any, name: str = "lines") -> tuple[str, str]:
    kind, _, item = str(value or "").partition("|")
    if kind not in SOURCES or not item:
        raise ValidationError(name, "choose an item")
    return kind, item


# -- what is in stock ----------------------------------------------------------
def stock_of(conn: sqlite3.Connection, kind: str, item: str) -> tuple[Decimal, str, dict[str, str]]:
    """(quantity of our own in stock, unit, movement keys) of one item where it is sold from."""
    place, column, unit = SOURCES[kind]
    rows = conn.execute(
        f"SELECT quality_id, grade, unit, dsum(quantity) AS total FROM stock_movement_live "  # noqa: S608
        f"WHERE place=? AND {column}=? AND owner='own' GROUP BY quality_id, grade, unit",
        (place, item),
    ).fetchall()
    held = [r for r in rows if Decimal(r["total"]) > 0]
    have = sum((Decimal(r["total"]) for r in held), ZERO)
    keys = {column: item}
    if held:
        keys |= {k: held[0][k] for k in ("quality_id", "grade") if held[0][k]}
        unit = unit or held[0]["unit"]
    return have, unit, keys


def item_info(conn: sqlite3.Connection, kind: str, item: str) -> dict[str, Any]:
    """Number, quality and cost per unit of an item; `quality_id` is None for yarn and waste."""
    if kind == "grey":
        than = need(conn, "than", item, "lines")
        cost = Decimal(than["cost"]) / Decimal(than["meters"]) if than.get("cost") else None
        final = finance.locked_cost(conn, str(than.get("doc_date") or ""))  # a locked month's cost is final
        cost = final if final is not None else cost
        if cost is None:  # provisional until the month is locked (§2.8)
            cost = finance.latest_cost(conn, str(than.get("doc_date") or ""))
        fixed = final_cost.than_per_m(conn, item) is not None
        return {"no": than["than_no"], "quality_id": than["quality_id"], "cost": cost, "final": fixed}
    if kind in ("printed", "packed", "fent"):
        lot = need(conn, "processed_lot", item, "lines")
        if lot["kind"] != kind:
            raise ValidationError("lines", f"{lot['lot_no']} is not a {kind} lot")
        cost, fixed = final_cost.lot_cost(conn, lot)
        return {"no": lot["lot_no"], "quality_id": lot["quality_id"], "cost": cost, "final": fixed}
    if kind == "waste":
        return {"no": f"{item.replace('_', ' ')} waste", "quality_id": None, "cost": None}
    lot = need(conn, "yarn_lot", item, "lines")
    cost = Decimal(lot["cost_per_lb"]) if lot.get("cost_per_lb") else None
    return {"no": lot["lot_no"], "quality_id": None, "cost": cost}


def _default_rate(conn: sqlite3.Connection, kind: str, quality_id: str | None, party: dict[str, Any]) -> Decimal | None:
    if quality_id is None:
        return None
    if kind == "grey" and party.get("rate_grey_m"):
        return Decimal(party["rate_grey_m"])
    column = "sale_rate" if kind == "grey" else _RATE_OF.get(kind)
    if column is None:
        return None
    row = conn.execute(f"SELECT {column} FROM quality WHERE id=?", (quality_id,)).fetchone()  # noqa: S608
    return Decimal(row[0]) if row and row[0] else None


def awaiting(conn: sqlite3.Connection, sale_id: str | None = None) -> list[dict[str, Any]]:
    """What is sold and has not left, per sale and item."""
    keys = ("sale_id", *COLUMNS, "quality_id", "grade", "owner", "owner_party_id", "unit")
    where = " AND sale_id=?" if sale_id else ""
    rows = conn.execute(
        f"SELECT {', '.join(keys)}, dsum(quantity) AS total FROM stock_movement_live "  # noqa: S608
        f"WHERE place='sold_awaiting_dispatch'{where} GROUP BY {', '.join(keys)} ORDER BY sale_id",
        (sale_id,) if sale_id else (),
    ).fetchall()
    return [dict(r) for r in rows if Decimal(r["total"]) > 0]


def key_of(row: dict[str, Any]) -> tuple[str, str]:
    column = next(c for c in COLUMNS if row.get(c))
    return column, row[column]


def sale_no(conn: sqlite3.Connection, sale_id: str) -> str:
    row = conn.execute("SELECT doc_no FROM document WHERE id=?", (sale_id,)).fetchone()
    return str(row[0]) if row else "?"


def dispatch_status(conn: sqlite3.Connection, doc_id: str) -> str:
    left = awaiting(conn, doc_id)
    if not left:
        return "Dispatched"
    gone = conn.execute(
        "SELECT 1 FROM stock_movement_live WHERE sale_id=? AND source_type='dispatch' GROUP BY sale_id "
        "HAVING CAST(dsum(quantity) AS REAL) <> 0",
        (doc_id,),
    ).fetchone()
    return "Partly dispatched" if gone else "Not dispatched"


# -- credit ---------------------------------------------------------------------
def credit_problem(ctx: Context, party: dict[str, Any], total: Decimal, received: Decimal) -> str:
    """Why this sale goes past the party's credit, or "" (FIN-30 to FIN-35)."""
    if not is_on(ctx.conn, "credit_limits"):
        return ""
    limit = Decimal(party.get("credit_limit") or 0)
    if limit == 0:
        if received != total:
            return "the party buys for cash only: receive the whole total now"
    else:
        balance = books.party_balance(ctx.conn, party["id"]) + total - received
        if balance > limit:
            return f"the balance would be {display(balance)}, over the credit limit of {display(limit)}"
    days = party.get("overdue_block_days")
    days = int(read(ctx.conn, "overdue_block_days") if days is None else days)
    before = (ctx.on - timedelta(days=days)).isoformat()
    bills = ctx.conn.execute(
        "SELECT id, bill_no FROM bill_live WHERE party_id=? AND direction='receivable' AND due_date<? "
        "AND id NOT IN (SELECT bill_id FROM bill_void_live)",
        (party["id"], before),
    ).fetchall()
    for bill in bills:
        if books.bill_state(ctx.conn, bill["id"], ctx.on).balance > 0:
            return f"invoice {bill['bill_no']} is more than {days} days overdue"
    return ""


# -- documents -------------------------------------------------------------------
class _Sale(DocType):
    kinds: tuple[str, ...] = CLOTH

    def lines(self, ctx: Context, data: dict[str, Any], party: dict[str, Any]) -> list[dict[str, Any]]:
        out: list[dict[str, Any]] = []
        seen: set[str] = set()
        for raw in data.get("lines") or []:
            kind, item = parts(raw.get("item"))
            if kind not in self.kinds:
                raise ValidationError("lines", f"{kind} is not sold here")
            if kind in ("printed", "packed") and not is_on(ctx.conn, "processing"):
                raise ValidationError("lines", "Processing is switched off")
            if raw["item"] in seen:
                raise ValidationError("lines", "the same item twice")
            seen.add(raw["item"])
            info = item_info(ctx.conn, kind, item)
            have, unit, _ = stock_of(ctx.conn, kind, item)
            if have <= 0:
                raise ValidationError("lines", f"{info['no']} is not in stock")
            quantity = number(raw, "quantity", default=have, positive=True)
            if quantity > have:
                raise ValidationError("lines", f"only {display(have)} {unit} of {info['no']} are in stock")
            rate = number(raw, "rate", default=_default_rate(ctx.conn, kind, info["quality_id"], party), positive=True)
            out.append(
                {
                    "item": raw["item"],
                    "item_no": info["no"],
                    "sale_type": kind,
                    "quality_id": info["quality_id"],
                    "quantity": s(quantity),
                    "unit": unit,
                    "rate": s(rate),
                    "amount": s(q6(quantity * rate)),
                    "cost": s(None if info["cost"] is None else q6(info["cost"] * quantity)),
                    "final": info.get("final", True),  # yarn and waste are costed from what happened
                }
            )
        if not out:
            raise ValidationError("lines", "add at least one item")
        return out

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"))
        lines = self.lines(ctx, data, party)
        subtotal = sum((Decimal(x["amount"]) for x in lines), ZERO)
        discount = number(data, "discount", default="0")
        freight = number(data, "freight", default="0")
        other = number(data, "other_charges", default="0")
        if discount > subtotal:
            raise ValidationError("discount", "more than the amount")
        old = (ctx.old or {}).get("data", {})
        tax_pct = Decimal(old.get("tax_pct") or read(conn, "sales_tax_pct") or 0)  # frozen on the document
        tax = q6((subtotal - discount) * tax_pct / 100)
        total = q6(subtotal - discount + freight + other + tax)
        received = number(data, "received_now", default="0")
        if received > total:
            raise ValidationError("received_now", f"cannot be more than the sale ({display(total)})")
        account_id = data.get("received_into") or None
        if received > 0:
            need(conn, "account", account_id, "received_into")
        credit_days = int(number(data, "credit_days", default=party["credit_days"]))
        due = formulas.due_date(ctx.on, credit_days)
        override = text(data, "override_reason")
        problem = credit_problem(ctx, party, total, received)
        if problem:
            if ctx.session.offline and read(conn, "offline_over_limit") == "block":
                raise ValidationError("party_id", f"{problem}; over-limit sales wait until online")
            if party.get("over_limit_action") != "block":
                ctx.warnings.append(problem)
            elif ctx.session.permissions.has_flag("override_credit_limit") and not override:
                raise ValidationError("override_reason", f"{problem}: say why you allow it")
        dispatching = is_on(conn, "dispatch_gatepass")
        costs = [Decimal(x.pop("cost")) for x in lines if x["cost"] is not None]
        fixed = all([line.pop("final") for line in lines])
        for line in lines:
            line.pop("cost", None)
        cost = sum(costs, ZERO) if len(costs) == len(lines) else None
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "delivery_address": text(data, "delivery_address"),
            "lines": lines,
            "subtotal": s(subtotal),
            "discount": s(discount),
            "freight": s(freight),
            "other_charges": s(other),
            "tax_pct": s(tax_pct) if tax_pct else None,
            "tax": s(tax) if tax else None,
            "total": s(total),
            "received_now": s(received),
            "received_into": account_id if received > 0 else None,
            "credit_days": credit_days,
            "due_date": due.isoformat(),
            "override_reason": override,
            "cost_of_goods": s(cost),
            "cost_note": None if cost is None else "final" if fixed else "provisional",  # PD-78
            "gross_profit": s(None if cost is None else q6(subtotal - discount - cost)),
            "dispatch": "gatepass" if dispatching else "at_save",
            "vehicle_no": "" if dispatching else text(data, "vehicle_no"),
            "driver_name": "" if dispatching else text(data, "driver_name"),
            "notes": text(data, "notes"),
        }

        def post(p: Posting) -> None:
            for line in lines:
                self.move_out(ctx, p, line, dispatching)
            bill_id = p.bill("sales_invoice", "receivable", party["id"], bill_no=ctx.doc_no, due_date=due, total=total)
            p.ledger("sales_invoice", party["id"], debit=s(total) or "0")
            if received <= 0:  # with Received Now, after the receipt made with the sale (service._receive_now)
                advances.apply(p, party["id"], bill_id)  # money received earlier and not yet used (FIN-07)

        uses = []
        for line in lines:
            kind, item = parts(line["item"])
            token = {"grey": "than", "printed": "plot", "packed": "klot", "fent": "flot", "tana": "lot", "bana": "lot"}
            if kind in token:
                uses.append(f"{token[kind]}:{item}")
        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"sale:{ctx.doc_id}"])

    def move_out(self, ctx: Context, p: Posting, line: dict[str, Any], dispatching: bool) -> None:
        kind, item = parts(line["item"])
        place, _, _ = SOURCES[kind]
        quantity = Decimal(line["quantity"])
        _, unit, keys = stock_of(ctx.conn, kind, item)
        if kind != "waste":
            p.movement("sale", place, -quantity, unit, **keys)
            if dispatching:
                p.movement("sale", "sold_awaiting_dispatch", quantity, unit, sale_id=ctx.doc_id, **keys)
            return
        left = quantity
        for group in waste._groups(ctx.conn, item, "own", None):
            part = min(left, group["lbs"])
            if part <= 0:
                continue
            where = {k: group[k] for k in ("lot_id", "beam_id") if group[k]}
            p.movement("sale", "waste", -part, "lbs", waste_source=item, **where)
            left -= part
        if dispatching:
            p.movement("sale", "sold_awaiting_dispatch", quantity, "lbs", sale_id=ctx.doc_id, waste_source=item)

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        return dispatch_status(conn, row["id"])

    def approval(self, ctx: Context, data: dict[str, Any]) -> str:
        """Over a Block limit without the right to allow it: nothing posts until the Owner approves (PERM-17)."""
        if ctx.session.permissions.has_flag("override_credit_limit"):
            return ""
        party = need_party(ctx.conn, data["party_id"])
        if party.get("over_limit_action") != "block":
            return ""
        problem = credit_problem(ctx, party, Decimal(data["total"]), Decimal(data["received_now"] or 0))
        return approvals.request_if(ctx.session, "credit_override", bool(problem))


class SalesInvoice(_Sale):
    name, title, menu, series = "sales_invoice", "Sales Invoice", "sales.invoice", "sales_invoice"


class OtherSale(_Sale):
    """Waste, yarn or fents (BR-56)."""

    name, title, menu, series = "other_sale", "Other Sales", "sales.other_sales", "other_sale"
    kinds = ("waste", "tana", "bana", "fent")


class DispatchGatepass(DocType):
    name, title, series = "dispatch_gatepass", "Dispatch Gatepass", "dispatch_gatepass"
    menu = "sales.dispatch_gatepass"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        vehicle = text(data, "vehicle_no", required=True)
        taken: dict[tuple[str, str], tuple[dict[str, Any], Decimal]] = {}
        for raw in data.get("lines") or []:
            sale_id, column, item = (str(raw.get("item") or "").split("|") + ["", ""])[:3]
            if column == "*":
                found = awaiting(conn, sale_id)
            else:
                found = [r for r in awaiting(conn, sale_id) if key_of(r) == (column, item)]
            if not found:
                raise ValidationError("lines", "nothing of that is waiting to leave")
            for row in found:
                have = Decimal(row["total"])
                quantity = have if column == "*" else number(raw, "quantity", default=have, positive=True)
                if quantity > have:
                    raise ValidationError("lines", f"only {display(have)} {unit_label(row['unit'])} are waiting")
                key = (sale_id, key_of(row)[1])
                if key in taken:
                    raise ValidationError("lines", "the same item twice")
                taken[key] = (row, quantity)
        if not taken:
            raise ValidationError("lines", "add what goes on the vehicle")
        lines, sales = [], []
        for (sale_id, value), (row, quantity) in taken.items():
            sale = one(conn, "SELECT doc_date, party_id, doc_no FROM document WHERE id=?", sale_id)
            if sale is None or as_date(sale["doc_date"]) > ctx.on:
                raise ValidationError("date", "is before the sale it carries")
            column = key_of(row)[0]
            lines.append(
                {
                    "item": f"{sale_id}|{column}|{value}",
                    "sale_id": sale_id,
                    "sale_no": sale["doc_no"],
                    "party_id": sale["party_id"],
                    "quantity": s(quantity),
                    "unit": row["unit"],
                }
            )
            if sale_id not in sales:
                sales.append(sale_id)
        out = {"date": ctx.on.isoformat(), "vehicle_no": vehicle, "lines": lines} | {
            name: text(data, name)
            for name in (
                "driver_name",
                "driver_phone",
                "driver_cnic",
                "transporter",
                "bilty_no",
                "packages",
                "loaded_by",
                "checked_by",
                "notes",
            )  # fmt: skip
        }

        def post(p: Posting) -> None:
            for (sale_id, value), (row, quantity) in taken.items():
                keys = {k: row[k] for k in ("quality_id", "grade") if row[k]} | {key_of(row)[0]: value}
                p.movement(
                    "dispatch", "sold_awaiting_dispatch", -quantity, row["unit"], sale_id=sale_id,
                    owner=row["owner"], owner_party_id=row["owner_party_id"], **keys,
                )  # fmt: skip

        uses = [f"sale:{x}" for x in sales]
        return Built(out, post, uses=uses, creates=[f"gp:{ctx.doc_id}"])

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        left = left_gate(conn, row["id"])
        return f"Left gate {left}" if left else "Not left"


def left_gate(conn: sqlite3.Connection, gatepass_id: str) -> str:
    row = conn.execute(
        "SELECT data ->> 'left_time' FROM document_live WHERE doc_type='gate_left' AND data ->> 'gatepass_id'=?",
        (gatepass_id,),
    ).fetchone()
    return str(row[0]) if row else ""


class GateLeft(DocType):
    """The guard's tick (BR-73). Only the Owner takes it back (BR-75)."""

    name, title, menu, series = "gate_left", "Left Gate", "sales.dispatch_gatepass", ""
    editable = False
    owner_only_cancel = True

    def number(self, ctx: Context, data: dict[str, Any]) -> str:
        row = one(ctx.conn, "SELECT doc_no FROM document WHERE id=?", str(data.get("gatepass_id") or ""))
        if row is None:
            raise ValidationError("gatepass_id", "choose a gatepass")
        used = ctx.conn.execute(
            "SELECT count(*) FROM document WHERE doc_type='gate_left' AND data ->> 'gatepass_id'=?",
            (data["gatepass_id"],),
        ).fetchone()[0]
        return f"{row['doc_no']}-L{used + 1}"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        gatepass = one(
            ctx.conn,
            "SELECT id, doc_date FROM document_live WHERE id=? AND doc_type='dispatch_gatepass'",
            str(data.get("gatepass_id") or ""),
        )
        if gatepass is None:
            raise ValidationError("gatepass_id", "choose a gatepass")
        if left_gate(ctx.conn, gatepass["id"]):
            raise ValidationError("gatepass_id", "has already left")
        if ctx.on < as_date(gatepass["doc_date"]):
            raise ValidationError("date", "is before the gatepass")
        out = {
            "date": ctx.on.isoformat(),
            "gatepass_id": gatepass["id"],
            "left_time": text(data, "left_time", required=True),
        }
        return Built(out, lambda p: None, uses=[f"gp:{gatepass['id']}"])


def check_owner_cancel(session: Session, kind: DocType) -> None:
    if getattr(kind, "owner_only_cancel", False) and session.role != "owner":
        raise PermissionDenied(f"Only the Owner cancels {kind.title}")


# -- pick lists -------------------------------------------------------------------
CHOICES = ("sale_items", "other_items", "dispatch_items", "return_items", "open_gatepasses")
_NAMES = {"grey": "Grey", "printed": "Printed", "packed": "Packed", "fent": "Fent", "tana": "Tana yarn",
          "bana": "Bana yarn", "waste": "Waste"}  # fmt: skip


_NUMBERS = {"grey": ("than", "than_no"), "printed": ("processed_lot", "lot_no"),
            "packed": ("processed_lot", "lot_no"), "fent": ("processed_lot", "lot_no")}  # fmt: skip


def _numbers(conn: sqlite3.Connection, kind: str) -> dict[str, str]:
    """id -> number of every item of one kind, in one query. Reading `yarn_lot` or `processed_lot` once per item
    scans every saved document each time, which froze the sale screens with a few thousand lots."""
    table, column = _NUMBERS.get(kind, ("yarn_lot", "lot_no"))
    return {r[0]: r[1] for r in conn.execute(f"SELECT id, {column} FROM {table}")}  # noqa: S608


def _number(conn: sqlite3.Connection, kind: str, item: str, known: dict[str, dict[str, str]]) -> str:
    if kind == "waste":
        return f"{item.replace('_', ' ')} waste"
    if kind not in known:
        known[kind] = _numbers(conn, kind)
    return known[kind].get(item) or item_info(conn, kind, item)["no"]  # item_info says why it is not there


def _in_stock(conn: sqlite3.Connection, kinds: tuple[str, ...]) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    known: dict[str, dict[str, str]] = {}
    for kind in kinds:
        place, column, unit = SOURCES[kind]
        rows = conn.execute(
            f"SELECT {column} AS item, unit, dsum(quantity) AS total FROM stock_movement_live "  # noqa: S608
            f"WHERE place=? AND owner='own' AND {column} IS NOT NULL "
            f"GROUP BY {column}, quality_id, grade, unit",
            (place,),
        ).fetchall()
        net: dict[str, Decimal] = {}
        held: dict[str, Decimal] = {}  # as stock_of: only the groups that hold something
        units: dict[str, str] = {}
        for row in rows:
            item, total = row["item"], Decimal(row["total"])
            net[item] = net.get(item, ZERO) + total
            if total > 0:
                held[item] = held.get(item, ZERO) + total
                units.setdefault(item, unit or row["unit"])
        out += [
            (f"{kind}|{item}", f"{_NAMES[kind]} {_number(conn, kind, item, known)} ({display(have)} {units[item]})")
            for item, have in sorted(held.items())
            if net[item] > 0
        ]
    return sorted(out, key=lambda x: x[1])


def _waiting(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    out: list[tuple[str, str]] = []
    known: dict[str, dict[str, str]] = {}
    for row in awaiting(conn):
        sale_id, (column, value) = row["sale_id"], key_of(row)
        number_ = sale_no(conn, sale_id)
        if (f"{sale_id}|*", f"{number_}: everything waiting") not in out:
            out.append((f"{sale_id}|*", f"{number_}: everything waiting"))
        kind = next(k for k, v in SOURCES.items() if v[1] == column)
        name = (
            value if column == "waste_source" else _number(conn, "tana" if column == "lot_id" else kind, value, known)
        )
        out.append(
            (
                f"{sale_id}|{column}|{value}",
                f"{number_}: {name} ({display(Decimal(row['total']))} {unit_label(row['unit'])})",
            )
        )
    return out


def _returnable(conn: sqlite3.Connection) -> list[tuple[str, str]]:
    out = []
    rows = conn.execute(
        "SELECT id, doc_no FROM document_live WHERE doc_type IN ('sales_invoice', 'other_sale') ORDER BY doc_date DESC"
    ).fetchall()
    for sale_id, doc_no in rows:
        for line in sale_lines(conn, sale_id):
            left = returnable(conn, sale_id, line["item"])
            if left > 0 and line["sale_type"] != "waste":
                out.append(
                    (
                        f"{sale_id}|{line['item']}",
                        f"{doc_no}: {line['item_no']} ({display(left)} {unit_label(line['unit'])})",
                    )
                )
    return out


def choices(conn: sqlite3.Connection, key: str, keep: str | None = None) -> list[tuple[str, str]]:
    if key == "sale_items":
        out = _in_stock(conn, CLOTH)
    elif key == "other_items":
        out = _in_stock(conn, OtherSale.kinds)
    elif key == "dispatch_items":
        out = _waiting(conn)
    elif key == "return_items":
        out = _returnable(conn)
    else:
        rows = conn.execute(
            "SELECT id, doc_no FROM document_live WHERE doc_type='dispatch_gatepass' ORDER BY doc_date, doc_no"
        ).fetchall()
        out = [(r[0], r[1]) for r in rows if r[0] == keep or not left_gate(conn, r[0])]
    return out


def saved_choice(conn: sqlite3.Connection, value: str) -> str:
    """The label of an item a saved entry holds, though nothing of it is left to pick."""
    first, _, rest = value.partition("|")
    if first in SOURCES:
        return f"{_NAMES[first]} {item_info(conn, first, rest)['no']}"
    number_ = sale_no(conn, first)
    column, _, item = rest.partition("|")
    if column in SOURCES:
        return f"{number_}: {item_info(conn, column, item)['no']}"
    if column == "waste_source":
        return f"{number_}: {item}"
    kind = next((k for k, v in SOURCES.items() if v[1] == column), "grey")
    return f"{number_}: {item_info(conn, 'tana' if column == 'lot_id' else kind, item)['no']}"


def printable(conn: sqlite3.Connection, doc_id: str) -> dict[str, Any] | None:
    """What the invoice, gatepass or daily report prints: no cost or profit (BR-52)."""
    row = one(conn, "SELECT doc_no, doc_type, doc_date, party_id, data FROM document_live WHERE id=?", doc_id)
    if row is None:
        return None
    data = json.loads(row["data"])

    def party(party_id: str | None) -> str:
        found = one(conn, "SELECT party_name FROM party WHERE id=?", party_id or "")
        return found["party_name"] if found else ""

    lines = []
    for line in data.get("lines") or []:
        item = saved_choice(conn, line["item"]) if "item" in line else str(line.get("than_id", ""))
        buyer = party(line.get("party_id")) if "party_id" in line else ""
        lines.append([item, buyer, line.get("quantity"), line.get("unit"), line.get("rate"), line.get("amount")])
    return {"doc_no": row["doc_no"], "date": row["doc_date"], "party": party(row["party_id"]), "lines": lines,
            "data": data, "gatepass": row["doc_type"] == "dispatch_gatepass"}  # fmt: skip


# -- returns -----------------------------------------------------------------------
def sale_lines(conn: sqlite3.Connection, sale_id: str) -> list[dict[str, Any]]:
    return list(document_data(conn, sale_id).get("lines") or [])


def returnable(conn: sqlite3.Connection, sale_id: str, item: str, without: str = "") -> Decimal:
    """Dispatched and not yet returned (BR-53)."""
    sold = next((Decimal(x["quantity"]) for x in sale_lines(conn, sale_id) if x["item"] == item), ZERO)
    kind, value = parts(item)
    column = SOURCES[kind][1]
    held = sum((Decimal(r["total"]) for r in awaiting(conn, sale_id) if r.get(column) == value), ZERO)
    back = ZERO
    for row in conn.execute(
        "SELECT l.value ->> 'quantity' FROM document_live AS d, json_each(d.data, '$.lines') AS l "
        "WHERE d.doc_type='sales_return' AND d.id<>? AND l.value ->> 'sale_id'=? AND l.value ->> 'sold_item'=?",
        (without, sale_id, item),
    ):
        back += Decimal(row[0])
    return sold - held - back


class SalesReturn(DocType):
    name, title, menu, series = "sales_return", "Sales Return", "sales.return", "sales_return"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        reason = choice(data, "return_reason", REASONS, "Other")
        picked = []
        for raw in data.get("lines") or []:
            sale_id, _, item = str(raw.get("item") or "").partition("|")
            picked.append((sale_id, item, raw))
        if not picked:
            raise ValidationError("lines", "add what came back")
        if len({p[0] for p in picked}) > 1:
            raise ValidationError("lines", "one return is for one invoice")
        sale_id = picked[0][0]
        sale = one(
            conn,
            "SELECT id, doc_no, doc_date, party_id, data FROM document_live WHERE id=? "
            "AND doc_type IN ('sales_invoice', 'other_sale')",
            sale_id,
        )
        if sale is None:
            raise ValidationError("lines", "choose an invoice item")
        if ctx.on < as_date(sale["doc_date"]):
            raise ValidationError("date", "is before the invoice")
        head = json.loads(sale["data"])
        sold = {x["item"]: x for x in head["lines"]}
        subtotal = Decimal(head["subtotal"])
        keep = ONE if not subtotal else (subtotal - Decimal(head["discount"] or 0)) / subtotal  # PD-69
        keep *= 1 + Decimal(head.get("tax_pct") or 0) / 100
        lines: list[dict[str, Any]] = []
        seen: set[str] = set()
        for _, item, raw in picked:
            if item not in sold or item in seen:
                raise ValidationError("lines", "choose each invoice item once")
            seen.add(item)
            line = sold[item]
            most = returnable(conn, sale_id, item, without=ctx.doc_id)
            quantity = number(raw, "quantity", default=most, positive=True)
            if quantity > most:
                raise ValidationError(
                    "lines", f"only {display(most)} {unit_label(line['unit'])} of {line['item_no']} can return"
                )
            kind = parts(item)[0]
            if kind == "waste":
                raise ValidationError("lines", "waste is not returned; adjust the stock instead")
            grade = text(raw, "return_grade") or self._grade(conn, sale_id, item)
            lines.append(
                {
                    "item": f"{sale_id}|{item}",
                    "sale_id": sale_id,
                    "sold_item": item,
                    "item_no": line["item_no"],
                    "quality_id": line["quality_id"],
                    "quantity": s(quantity),
                    "unit": line["unit"],
                    "return_grade": grade,
                    "amount": s(q6(quantity * Decimal(line["rate"]) * keep)),
                }
            )
        total = sum((Decimal(x["amount"]) for x in lines), ZERO)
        bill = one(
            conn,
            "SELECT id FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)",
            sale_id,
        )
        open_amount = books.bill_state(conn, bill["id"], ctx.on).balance if bill else ZERO
        against = min(total, max(open_amount, ZERO))
        settle = choice(data, "settle", ("advance", "refund"), "advance")  # FIN-23
        account_id = data.get("account_id") or None
        refund = total - against if settle == "refund" else ZERO
        if refund > 0:
            need(conn, "account", account_id, "account_id")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": sale["party_id"],
            "invoice_id": sale_id,
            "invoice_no": sale["doc_no"],
            "return_reason": reason,
            "lines": lines,
            "total": s(total),
            "settle": settle,
            "account_id": account_id if refund > 0 else None,
            "refund": s(refund),
            "notes": text(data, "notes"),
        }
        charges = _weaver_charges(ctx, reason, lines)

        def post(p: Posting) -> None:
            for line in lines:
                kind, item = parts(line["sold_item"])
                place, column, _ = SOURCES[kind]
                keys = {column: item} | ({"quality_id": line["quality_id"]} if line["quality_id"] else {})
                if line["return_grade"]:
                    keys["grade"] = line["return_grade"]
                p.movement("return", place, line["quantity"], line["unit"], **keys)
            p.ledger("sales_return", sale["party_id"], credit=s(total) or "0")
            if bill and against > 0:
                p.allocate("sales_return", bill["id"], against)
            if refund > 0:
                p.cash("payment", account_id or "", money_out=s(refund) or "0", party_id=sale["party_id"])
                p.ledger("payment", sale["party_id"], debit=s(refund) or "0")
            for employee_id, amount in charges:
                p.worker("sales_return", employee_id, "adjustment", -amount)

        return Built(out, post, party_id=sale["party_id"], uses=[f"sale:{sale_id}"])

    @staticmethod
    def _grade(conn: sqlite3.Connection, sale_id: str, item: str) -> str:
        kind, value = parts(item)
        column = SOURCES[kind][1]
        row = conn.execute(
            f"SELECT grade FROM stock_movement_live WHERE source_id=? AND {column}=? AND grade IS NOT NULL LIMIT 1",  # noqa: S608
            (sale_id, value),
        ).fetchone()
        return str(row[0]) if row else ""


ONE = Decimal(1)


def _weaver_charges(ctx: Context, reason: str, lines: list[dict[str, Any]]) -> list[tuple[str, Decimal]]:
    """FIN-73, off by default: a weaving fault on grey cloth takes back what was earned on those meters."""
    if reason != "Weaving fault" or not read(ctx.conn, "return_charged_to_weaver"):
        return []
    totals: dict[str, Decimal] = {}
    for line in lines:
        kind, item = parts(line["sold_item"])
        than = one(ctx.conn, "SELECT meters FROM than WHERE id=?", item) if kind == "grey" else None
        if than is None:
            continue
        share = Decimal(line["quantity"]) / Decimal(than["meters"])
        rows = ctx.conn.execute(
            "SELECT employee_id, dsum(amount) FROM worker_line_live WHERE source_id=? "
            "AND kind IN ('earned', 'adjustment') GROUP BY employee_id",
            (item,),
        ).fetchall()
        for employee_id, earned in rows:
            totals[employee_id] = totals.get(employee_id, ZERO) + q6(Decimal(earned) * share)
    return [(k, v) for k, v in totals.items() if v > 0]
