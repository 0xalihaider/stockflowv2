"""Receive from Processing (PRD Part 7 §3.2; BR-63, F-44 to F-46, FIN-21): cloth back from a printer or packer.

Every meter sent ends in one bucket: good, rejected, returned unprocessed, fents or loss. Edit and cancel are the
usual reversal; "pr:" blocks a change to an earlier receipt once a later one has closed the issue, and the lot
tokens block it while a lot is used elsewhere. Keep in step with private.doc_process_receipt.
"""

from __future__ import annotations

import json
import sqlite3
import uuid
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import approvals, books
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.number_series import LocalSeries
from stockflow.services.ops import advances
from stockflow.services.ops.base import (
    ZERO,
    Built,
    Context,
    DocType,
    as_date,
    document_data,
    need,
    number,
    one,
    q6,
    s,
    text,
)
from stockflow.services.ops.processing import _TOKEN, STAGE_PLACE, _item, _order_of
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

# the bucket, the lot's grade and what its number ends with (PRD Part 7 §3.2: PL-0002 and PL-0002-B)
_OUTPUTS = (("good", "A", ""), ("rejected", "B", "-B"), ("fents", "Fent", "-F"))
_Takes = list[tuple[dict[str, Any], Decimal]]


def _dec(value: Any) -> Decimal | None:
    return None if value in (None, "") else Decimal(value)


def _total(rows: list[dict[str, Any]], key: str) -> Decimal | None:
    """Σ over earlier receipts; None where one of them does not know it (hidden on this PC)."""
    values = [_dec(r.get(key)) for r in rows]
    return None if None in values else sum((v for v in values if v is not None), ZERO)


def earlier_receipts(conn: sqlite3.Connection, issue_id: str, doc_id: str = "") -> list[dict[str, Any]]:
    rows = conn.execute(
        "SELECT id, data FROM document_live WHERE doc_type='process_receipt' AND data ->> 'issue_id'=? "
        "AND id <> ? ORDER BY doc_date, doc_no, id",
        (issue_id, doc_id),
    ).fetchall()
    return [json.loads(r["data"]) | {"doc_id": r["id"]} for r in rows]


def later_receipts(conn: sqlite3.Connection, adjustment: dict[str, Any]) -> list[str]:
    """Numbers of the receipts made after this at-processor stock adjustment, on the same issue (BR-06).

    "After" is by posting order, so editing an earlier receipt does not move it past the adjustment. A close that took
    nothing posts no movement; its entry time is used. Keep in step with private.adjustment_after_receipt.
    """
    rows = conn.execute(
        "SELECT r.doc_no FROM document_live AS r WHERE r.doc_type='process_receipt' AND r.data ->> 'issue_id'=? "
        "AND coalesce((SELECT min(rowid) FROM stock_movement WHERE source_id=r.id) "
        "> (SELECT min(rowid) FROM stock_movement WHERE source_id=?), r.created_at > ?) ORDER BY r.doc_no",
        (adjustment["data"]["issue_id"], adjustment["id"], adjustment["created_at"]),
    )
    return [r[0] for r in rows.fetchall()]


def still_at_processor(conn: sqlite3.Connection, issue_id: str, line: dict[str, Any], owner: str) -> Decimal:
    key = _TOKEN[line["stage"]][0]
    return books.stock_balance(conn, "at_processor", issue_id=issue_id, owner=owner, **{key: line["item_id"]})


def unit_meters(unit: str, spec: dict[str, Any] | None) -> Decimal:
    """Meters of cloth in one output unit."""
    if unit == "m":
        return Decimal(1)
    if spec is None:
        raise ValidationError("packing_spec_id", "choose the packing spec: it says how long a piece is")
    per = Decimal(spec["piece_length_m"])
    if unit != "pcs":
        per *= spec["pieces_per_pack"]
    if unit in ("carton", "bale"):
        per *= spec["packs_per_carton"] or 1
    return per


class ProcessReceipt(DocType):
    name, title, menu = "process_receipt", "Receive from Processing", "processing.process_receipt"
    series = "process_receipt"

    def status_text(self, conn: sqlite3.Connection, row: dict[str, Any]) -> str:
        return "Closed the issue" if row["data"].get("close") else "Saved"

    def approval(self, ctx: Context, data: dict[str, Any]) -> str:
        return approvals.over_receipt(
            ctx.conn, ctx.session, Decimal(data["received_total"]), Decimal(data["still_before"])
        )

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        issue_id = str(data.get("issue_id") or "")
        row = one(conn, "SELECT * FROM document_live WHERE id=? AND doc_type='process_issue'", issue_id)
        if row is None:
            raise ValidationError("issue_id", "choose an open issue")
        issue = json.loads(row["data"])
        if ctx.on < as_date(row["doc_date"]):
            raise ValidationError("date", f"is before {row['doc_no']} was sent")
        kind = one(conn, "SELECT * FROM process_type WHERE id=?", issue["process_type_id"]) or {}
        before = earlier_receipts(conn, issue_id, ctx.doc_id)
        if any(r["close"] for r in before):
            raise ValidationError("issue_id", f"{row['doc_no']} is closed")

        unit = kind["output_unit"]
        if unit not in ("m", "pcs") and not is_on(conn, "multi_unit_packed"):
            raise ValidationError("good", "Multi-unit packed goods is switched off: this process returns packs")
        spec_id = data.get("packing_spec_id") or issue.get("packing_spec_id") or None
        spec = need(conn, "packing_spec", spec_id, "packing_spec_id") if spec_id else None
        per = unit_meters(unit, spec)
        qty = {name: number(data, name, default="0") for name, _, _ in _OUTPUTS}
        for name in ("good", "rejected"):
            if unit != "m" and qty[name] != int(qty[name]):
                raise ValidationError(name, "whole numbers only")
        returned = number(data, "returned", default="0")
        meters = {
            "good": q6(qty["good"] * per),
            "rejected": q6(qty["rejected"] * per),
            "returned": returned,
            "fents": qty["fents"],
        }
        consumed = sum(meters.values(), ZERO)
        close = bool(data.get("close"))
        if consumed == 0 and not close:
            raise ValidationError("good", "enter what came back, or close the issue")

        lines = issue["lines"]
        owner, owner_party = issue["owner"], issue["owner_party_id"]
        left = {x["item_id"]: still_at_processor(conn, issue_id, x, owner) for x in lines}
        quality_id = data.get("quality_id") or None
        open_ones = list(dict.fromkeys(x["quality_id"] for x in lines if left[x["item_id"]] > 0))
        if quality_id is None:
            if len(open_ones) > 1 and consumed:
                raise ValidationError("quality_id", "choose which quality came back")
            quality_id = open_ones[0] if open_ones else lines[0]["quality_id"]
        mine = [x for x in lines if x["quality_id"] == quality_id]
        if not mine:
            raise ValidationError("quality_id", "was not sent on this issue")
        still = sum((max(left[x["item_id"]], ZERO) for x in mine), ZERO)
        if returned > still:
            raise ValidationError("returned", f"only {display(still)} m can come back unprocessed")

        def take(need_m: Decimal, order: list[dict[str, Any]]) -> _Takes:
            out: _Takes = []
            for line in order:
                part = min(need_m, max(left[line["item_id"]], ZERO))
                if part > 0:
                    out.append((line, part))
                    left[line["item_id"]] -= part
                    need_m -= part
            return out

        takes = {"returned": take(returned, list(reversed(mine)))}
        for name, _, _ in _OUTPUTS:
            takes[name] = take(meters[name], mine)

        sent = Decimal(issue["meters"])
        received_before = sum((Decimal(r["received_total"]) for r in before), ZERO)
        loss = sent - received_before - consumed if close else ZERO
        if loss < 0:
            raise ValidationError("close", "more came back than was sent: the loss cannot be negative")
        takes["loss"] = take(sum((max(v, ZERO) for v in left.values()), ZERO), lines) if close else []
        loss_pct = q6(formulas.process_loss_pct(loss, sent))
        allowed = _dec(kind["allowed_loss_pct"])
        if consumed > still:
            ctx.warnings.append(f"this is {display(consumed - still)} m more than is still at the processor")
        over_allowed = close and allowed is not None and loss_pct > allowed
        if over_allowed and allowed is not None:
            ctx.warnings.append(f"loss is {display(loss_pct)}%, allowed {display(allowed)}%")

        cost_sent = _dec(issue.get("cost_sent"))
        per_m_sent = None if cost_sent is None else cost_sent / sent
        claim = bool(data.get("claim_loss"))
        claim_amount = ZERO
        if claim:
            if not over_allowed or allowed is None:
                raise ValidationError("claim_loss", "there is no loss above the allowance to claim")
            excess = loss - sent * allowed / 100
            value = None if per_m_sent is None else q6(excess * per_m_sent)
            if data.get("claim_amount") in (None, "", "0") and not value:
                raise ValidationError("claim_amount", "type the amount to claim")
            claim_amount = number(data, "claim_amount", default=value, positive=True)

        def total_of(name: str, this: Decimal) -> Decimal:
            return this + sum((Decimal(r[name]) for r in before), ZERO)

        per_issue = read(conn, "processing_bill_per") == "issue"
        billed_before = _total(before, "bill")
        expected = self._expected(
            issue, unit, close, per_issue, billed_before,
            received_m=total_of("good_m", meters["good"]) + total_of("rejected_m", meters["rejected"])
            if per_issue else meters["good"] + meters["rejected"],
            sent_m=sent - total_of("returned", returned) if per_issue else consumed - returned + loss,
            units=total_of("good", qty["good"]) + total_of("rejected", qty["rejected"])
            if per_issue else qty["good"] + qty["rejected"],
        )  # fmt: skip
        bill: Decimal | None
        if data.get("bill") not in (None, ""):
            bill = number(data, "bill")
        elif per_issue and not close:
            bill = ZERO
        elif "rate" not in issue:  # this PC was sent the issue without its rate (PD-39): the server works it out
            bill = None
        else:
            bill = expected or ZERO
        if bill is not None and (close or not per_issue):
            if expected is not None and bill != expected:
                secret = {"bill", "expected_bill"} & hidden(conn, ctx.session, "process_receipt")
                ctx.warnings.append(f"the bill differs from the expected {'amount' if secret else display(expected)}")
        elif bill:
            ctx.warnings.append("the processor bill is made when the issue is closed (Settings)")

        # F-46: cloth used + processing charge - claim, over the meters that came out of it
        cloth_m = sum((m for name in ("good", "rejected", "fents", "loss") for _, m in takes[name]), ZERO)
        cloth = None if per_m_sent is None else q6(per_m_sent * cloth_m)
        out_m = meters["good"] + meters["rejected"] + meters["fents"]
        if per_issue and not close:  # not billed yet: what the rate says for this part
            charge = bill or self._expected(
                issue, unit, True, False, ZERO, received_m=meters["good"] + meters["rejected"],
                sent_m=consumed - returned, units=qty["good"] + qty["rejected"],
            )  # fmt: skip
            if issue.get("rate_basis") == "Lump sum":
                charge = ZERO
        elif per_issue:
            earlier_charge = _total(before, "charge")
            charge = None
            if bill is not None and billed_before is not None and earlier_charge is not None:
                charge = billed_before + bill - earlier_charge
        else:
            charge = bill
        per_meter = None
        if cloth is not None and charge is not None and out_m:
            per_meter = q6((cloth + charge - claim_amount) / out_m)
        issue_per_meter = None
        if close:
            cloths, charges = _total(before, "cloth_cost"), billed_before
            all_m = out_m + sum(
                (Decimal(r["good_m"]) + Decimal(r["rejected_m"]) + Decimal(r["fents"]) for r in before), ZERO
            )
            if cloth is not None and cloths is not None and bill is not None and charges is not None and all_m:
                issue_per_meter = q6((cloth + cloths + bill + charges - claim_amount) / all_m)

        source_lines = {x["item_id"]: _item(conn, x["item_id"])[1] for x in mine}
        lots = self._lots(
            ctx, data, issue, unit, quality_id, qty, takes, mine, source_lines, per, per_meter
        )  # fmt: skip
        party_id = row["party_id"]
        party = need(conn, "party", party_id, "issue_id")
        due = as_date(data.get("due_date"), "due_date") if data.get("due_date") else None
        due = due or formulas.due_date(ctx.on, party["credit_days"])
        bill_no = text(data, "bill_no")
        out = {
            "date": ctx.on.isoformat(),
            "issue_id": issue_id,
            "party_id": party_id,
            "process_type_id": issue["process_type_id"],
            "design_id": issue.get("design_id"),
            "colour_way": issue.get("colour_way") or "",
            "quality_id": quality_id,
            "owner": owner,
            "owner_party_id": owner_party,
            "packing_spec_id": spec_id,
            "output_unit": unit,
            "good": s(qty["good"]),
            "rejected": s(qty["rejected"]),
            "returned": s(returned),
            "fents": s(qty["fents"]),
            "close": close,
            "claim_loss": claim,
            "claim_amount": s(claim_amount),
            "bill": s(bill),
            "expected_bill": s(expected),
            "bill_no": bill_no,
            "due_date": due.isoformat(),
            "notes": text(data, "notes"),
            "meters_sent": s(sent),
            "received_before": s(received_before),
            "still_before": s(still),
            "good_m": s(meters["good"]),
            "rejected_m": s(meters["rejected"]),
            "meters_used": s(meters["good"] + meters["rejected"]) if unit != "m" else None,
            "received_total": s(consumed),
            "loss": s(loss),
            "loss_pct": s(loss_pct),
            "cloth_cost": s(cloth),
            "charge": s(charge),
            "cost_per_meter": s(per_meter),
            "cost_per_unit": s(None if per_meter is None else per_meter * per),
            "issue_cost_per_meter": s(issue_per_meter),
            "issue_cost_per_unit": s(None if issue_per_meter is None else issue_per_meter * per),
            "lots": lots,
        }

        def post(p: Posting) -> None:
            who = {"owner": owner, "owner_party_id": owner_party}
            design = {"design_id": issue["design_id"]} if issue.get("design_id") else {}
            for name in ("returned", "good", "rejected", "fents", "loss"):
                for line, m in takes[name]:
                    key = _TOKEN[line["stage"]][0]
                    cloth_of = {key: line["item_id"], "quality_id": line["quality_id"], "grade": line["grade"]}
                    p.movement(
                        "process_receipt", "at_processor", -m, "m", processor_party_id=party_id, issue_id=issue_id,
                        input_stage=line["stage"].lower(), **who, **cloth_of, **design,
                    )  # fmt: skip
                    if name == "returned":
                        p.movement("process_receipt", STAGE_PLACE[line["stage"]], m, "m", **who, **cloth_of)
            for lot in lots:
                place, key = _PLACES[lot["kind"]]
                made = {key: lot["id"], "quality_id": lot["quality_id"], "grade": lot["grade"]}
                if lot["design_id"]:
                    made["design_id"] = lot["design_id"]
                p.movement("process_receipt", place, lot["quantity"], lot["unit"], **who, **made)
            if bill is not None and bill > 0:
                bill_id = p.bill(
                    "process_receipt", "payable", party_id, bill_no=bill_no or ctx.doc_no, due_date=due, total=bill
                )
                p.ledger("process_bill", party_id, credit=s(bill) or "0")
                advances.apply(p, party_id, bill_id, keep=claim_amount)  # the claim comes off its own bill

        uses = [f"issue:{issue_id}"]
        if close:  # the loss and the cost count the earlier receipts, so they cannot change under it
            uses += [f"pr:{r['doc_id']}" for r in before]
        creates = [f"pr:{ctx.doc_id}", *(f"{_TOKENS[x['kind']]}:{x['id']}" for x in lots)]
        return Built(out, post, party_id=party_id, uses=uses, creates=creates)

    def _expected(
        self,
        issue: dict[str, Any],
        unit: str,
        close: bool,
        per_issue: bool,
        billed_before: Decimal | None,
        *,
        received_m: Decimal,
        sent_m: Decimal,
        units: Decimal,
    ) -> Decimal | None:
        """Rate x basis quantity (FIN-21). Per issue it is asked for at close, less what was billed already."""
        rate, basis = _dec(issue.get("rate")), issue.get("rate_basis")
        if rate is None or (per_issue and (not close or billed_before is None)):
            return None
        if basis == "Lump sum":
            total = rate if close else ZERO
        elif basis == "Per meter sent":
            total = rate * sent_m
        elif basis == "Per meter received":
            total = rate * received_m
        elif unit == "m":  # per piece, but meters came back
            return None
        else:
            total = rate * units
        if per_issue and billed_before is not None:
            total = max(total - billed_before, ZERO)
        return q6(total)

    def _lots(
        self,
        ctx: Context,
        data: dict[str, Any],
        issue: dict[str, Any],
        unit: str,
        quality_id: str,
        qty: dict[str, Decimal],
        takes: dict[str, _Takes],
        mine: list[dict[str, Any]],
        records: dict[str, dict[str, Any]],
        per: Decimal,
        per_meter: Decimal | None,
    ) -> list[dict[str, Any]]:
        """PL- or PK- lot for the good output, "-B" for the rejected, "-F" for the fents (PRD Part 7 §7.0).

        An entry sent again (edit, approval) keeps the ids and numbers it had.
        """
        conn = ctx.conn
        given = data.get("lots") or (ctx.old or {}).get("data", {}).get("lots") or []
        kept = {x["grade"]: x for x in given}
        main = "printed" if unit == "m" else "packed"
        base = next((x["lot_no"].removesuffix("-B").removesuffix("-F") for x in kept.values()), "")
        first = records[mine[0]["item_id"]]
        out = []
        for name, grade, suffix in _OUTPUTS:
            if not qty[name]:
                continue
            old = kept.get(grade) or {}
            if old:
                lot_no = old["lot_no"]
            else:
                base = base or LocalSeries().next(conn, f"{main}_lot", ctx.on)
                lot_no = base + suffix
            if conn.execute("SELECT 1 FROM processed_lot WHERE lower(lot_no)=lower(?)", (lot_no,)).fetchone():
                raise ValidationError("good", f"lot {lot_no} is already used")
            kind = "fent" if name == "fents" else main
            used = takes[name] or [(mine[0], ZERO)]  # all of it over-receipt
            source = records[used[0][0]["item_id"]]
            cost = None if per_meter is None else per_meter if kind == "fent" else q6(per_meter * per)
            out.append(
                {
                    "id": old.get("id") or str(uuid.uuid4()),
                    "lot_no": lot_no,
                    "kind": kind,
                    "quality_id": quality_id,
                    "design_id": issue.get("design_id") or source.get("design_id") or first.get("design_id"),
                    "colour_way": issue.get("colour_way") or source.get("colour_way") or "",
                    "grade": grade,
                    "owner": issue["owner"],
                    "owner_party_id": issue["owner_party_id"],
                    "order_id": _order_of(conn, used[0][0]["stage"], source) if issue["owner"] == "client" else None,
                    "quantity": s(qty[name]),
                    "unit": "m" if kind == "fent" else unit,
                    "cost_per_unit": s(cost),
                    "sources": [
                        {_TOKEN[line["stage"]][0]: line["item_id"], "meters": s(m)} for line, m in used
                    ],
                }
            )  # fmt: skip
        return out


_PLACES = {"printed": ("printed", "printed_lot_id"), "packed": ("packed", "packed_lot_id"),
           "fent": ("fents", "fent_lot_id")}  # fmt: skip
_TOKENS = {"printed": "plot", "packed": "klot", "fent": "flot"}


def issue_status(conn: sqlite3.Connection, issue_id: str) -> str:
    """Open, Partly received or Closed (PRD Part 7 §3.1)."""
    receipts = earlier_receipts(conn, issue_id)
    if not receipts:
        return "Open"
    if any(r["close"] for r in receipts):
        return "Closed"
    sent = Decimal(document_data(conn, issue_id).get("meters") or 0)
    got = sum((Decimal(r["received_total"]) for r in receipts), ZERO)
    return "Closed" if got >= sent else "Partly received"
