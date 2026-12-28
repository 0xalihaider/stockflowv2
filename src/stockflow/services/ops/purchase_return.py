"""Yarn Purchase Return (PRD Part 6 §2.2; BR-31, FIN-20, F-37, CC-02): yarn goes back to the supplier.

The lbs leave the lot and F-37 is a ledger Debit. It takes down the Bora Entry's bill; what the bill cannot take
stays an advance from the supplier, used on the next bill (advances.py). Keep in step with private.doc_yarn_return.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.ops.base import Built, Context, DocType, need_party, number, one, q6, s, text
from stockflow.services.posting import Posting


class YarnReturn(DocType):
    name, title, menu, series = "yarn_return", "Yarn Purchase Return", "operations.purchase_return", "yarn_return"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        entry = one(
            conn, "SELECT * FROM document_live WHERE id=? AND doc_type='bora_entry'", data.get("entry_id") or ""
        )
        if entry is None:
            raise ValidationError("entry_id", "choose a Bora Entry")
        bought = json.loads(entry["data"])
        if bought.get("owner") == "client":
            raise ValidationError("entry_id", "is client yarn: use the Job Work yarn return")
        if data.get("party_id") and data["party_id"] != entry["party_id"]:
            raise ValidationError("entry_id", "is not this supplier's entry")
        party = need_party(conn, entry["party_id"])
        line = next((x for x in bought["lines"] if x["id"] == data.get("lot_id")), None)
        if line is None:
            raise ValidationError("lot_id", "choose a lot of this Bora Entry")
        place = "tana_store" if line["use"] == "Tana" else "bana_store"
        bags = number(data, "bags", default="0")
        per_bag = Decimal(line.get("lbs_per_bag") or 0)
        lbs = number(data, "lbs", default=q6(bags * per_bag) if bags and per_bag else None, positive=True)
        have = books.stock_balance(conn, place, lot_id=line["id"], owner="own")
        if lbs > have:
            raise ValidationError("lbs", f"only {display(have)} Pounds of lot {line['lot_no']} are in store")
        reason = text(data, "return_reason", required=True)
        rate = _rate(line)
        amount = None if rate is None else q6(formulas.purchase_return_amount(lbs, rate))
        bill = one(
            conn,
            "SELECT id FROM bill_live WHERE source_id=? AND id NOT IN (SELECT bill_id FROM bill_void_live)",
            entry["id"],
        )
        if amount is None:  # this PC was not sent the yarn cost (PD-39): the server posts the money
            ctx.warnings.append("the return amount is worked out on the server")
        elif bill and amount > books.bill_state(conn, bill["id"], ctx.on).balance:
            ctx.warnings.append("this is more than the bill still has to be paid; the rest is a supplier advance")
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "entry_id": entry["id"],
            "lot_id": line["id"],
            "lot_no": line["lot_no"],
            "use": line["use"],
            "bags": s(bags),
            "lbs": s(lbs),
            "rate_per_lb": s(rate),
            "amount": s(amount),
            "return_reason": reason,
            "vehicle_no": text(data, "vehicle_no"),
            "driver_name": text(data, "driver_name"),
        }

        def post(p: Posting) -> None:
            p.movement("purchase_return", place, -lbs, "lbs", lot_id=line["id"])
            if not amount:
                return
            p.ledger("purchase_return", party["id"], debit=s(amount) or "0")
            if bill:
                take = min(amount, books.bill_state(p.conn, bill["id"], p.on).balance)
                if take > 0:
                    p.allocate("purchase_return", bill["id"], take)

        return Built(out, post, party_id=party["id"], uses=[f"lot:{line['id']}"])


def _rate(line: dict[str, Any]) -> Decimal | None:
    """The lot's rate per lb as it was billed; None when the cost is not on this PC."""
    if line.get("rate_per_lb"):
        return Decimal(line["rate_per_lb"])
    return Decimal(line["rate_per_10"]) / 10 if line.get("rate_per_10") else None
