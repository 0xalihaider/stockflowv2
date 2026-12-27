"""Direct Beam Receipt (PRD Part 6 §2.5; BR-32, FIN-22, CC-07, CC-08): beams that did not come from our Sizing
Input. A job work client's beams are their yarn and make no bill; bought beams make a supplier bill.

Keep in step with private.doc_direct_beam.
"""

from __future__ import annotations

import json
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.services import masters
from stockflow.services.feature_service import is_on
from stockflow.services.ops import advances, weaving_checks
from stockflow.services.ops.base import Built, Context, DocType, choice, need, need_party, number, q6, s, text
from stockflow.services.ops.sizing import _order, beam_rows
from stockflow.services.posting import Posting

CLIENT, SELLERS = "Job Work Client", ("Supplier", "Sizing Unit")


class DirectBeam(DocType):
    name, title, menu, series = "direct_beam", "Direct Beam Receipt", "operations.direct_beam_receipt", "direct_beam"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        party = need_party(conn, data.get("party_id"), *SELLERS, CLIENT)
        roles = set(json.loads(party["roles"]))
        default = "client" if CLIENT in roles and is_on(conn, "job_work") else "own"
        owner = choice(data, "owner", ("own", "client"), default)
        if owner == "client" and CLIENT not in roles:
            raise ValidationError("owner", "the party is not a Job Work Client")
        if owner == "own" and not roles & set(SELLERS):
            raise ValidationError("party_id", f"choose a {' or '.join(SELLERS)} to buy beams from")
        owner_party = party["id"] if owner == "client" else None
        order_id = _order(conn, data.get("order_id"), owner, owner_party)
        quality = need(conn, "quality", data.get("quality_id"), "quality_id")
        count = Decimal(quality["tana_count"])
        ends = masters.quality_values(quality)["total_ends"]
        beams = beam_rows(ctx, data.get("beams_in") or [], ends, count, per_row_count=True)
        if not beams:
            raise ValidationError("beams_in", "add a beam")
        weaving_checks.sized_beams(ctx, beams, quality)
        rate = number(data, "rate", default="0")
        expected = q6(rate * len(beams))
        amount = number(data, "amount", default=expected)
        if owner == "client":
            if rate or amount:
                raise ValidationError("amount", "a client's beams have no supplier bill")
        elif not amount:
            ctx.warnings.append("no rate or amount: no supplier bill is made")
        elif rate and amount != expected:
            ctx.warnings.append("the amount is not the rate times the number of beams")
        due = formulas.due_date(ctx.on, party["credit_days"]) if amount else None
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party["id"],
            "owner": owner,
            "owner_party_id": owner_party,
            "order_id": order_id,
            "quality_id": quality["id"],
            "count": s(count),
            "lot_id": None,
            "beams_in": beams,
            "rate": s(rate) if rate else None,
            "amount": s(amount) if amount else None,
            "due_date": due.isoformat() if due else None,
            "vehicle_no": text(data, "vehicle_no"),
            "driver_name": text(data, "driver_name"),
        }

        def post(p: Posting) -> None:
            for beam in beams:
                p.movement(
                    "beam_receipt", "beams_ready", 1, "beam", owner=owner, owner_party_id=owner_party,
                    beam_id=beam["id"],
                )  # fmt: skip
            if due:
                bill_id = p.bill("purchase", "payable", party["id"], bill_no=ctx.doc_no, due_date=due, total=amount)
                p.ledger("purchase_bill", party["id"], credit=s(amount) or "0")
                advances.apply(p, party["id"], bill_id)

        uses = [f"order:{order_id}"] if order_id else []
        return Built(out, post, party_id=party["id"], uses=uses, creates=[f"beam:{b['id']}" for b in beams])
