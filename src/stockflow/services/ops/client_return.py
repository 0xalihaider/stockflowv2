"""Client Yarn Return (PRD Part 6 §2.10; BR-36, PD-37): a Job Work Client's unwoven yarn goes back to them.

The lbs leave the client's stock. No money moves. Keep in step with private.doc_client_yarn_return.
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.services import books
from stockflow.services.ops.base import Built, Context, DocType, need_open_order, number, one, s, text
from stockflow.services.posting import Posting

STORES = {"Tana": ("tana_store", "bana_store"), "Bana": ("bana_store", "tana_store")}  # the lot's own store first


ZERO = Decimal(0)


class ClientYarnReturn(DocType):
    name, title, menu = "client_yarn_return", "Client Yarn Return", "operations.job_work_orders"
    series = "client_yarn_return"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        conn = ctx.conn
        order = need_open_order(conn, data.get("order_id"))
        lot = one(conn, "SELECT * FROM yarn_lot WHERE id=? AND order_id=?", data.get("lot_id") or "", order["id"])
        if lot is None:
            raise ValidationError("lot_id", "choose a yarn lot of this Job Work Order")
        lbs = number(data, "lbs", positive=True)
        who = {"owner": "client", "owner_party_id": order["party_id"]}
        held = [(p, books.stock_balance(conn, p, lot_id=lot["id"], owner="client")) for p in STORES[lot["use"]]]
        have = sum((q for _, q in held), ZERO)
        if lbs > have:
            raise ValidationError("lbs", f"only {display(have)} Pounds of lot {lot['lot_no']} are in store")
        out = {
            "date": ctx.on.isoformat(),
            "order_id": order["id"],
            "party_id": order["party_id"],
            "lot_id": lot["id"],
            "lot_no": lot["lot_no"],
            "lbs": s(lbs),
            "return_reason": text(data, "return_reason", required=True),
            "vehicle_no": text(data, "vehicle_no"),
        }

        def post(p: Posting) -> None:
            left = lbs
            for place, quantity in held:
                take = min(left, quantity)
                if take > 0:
                    p.movement("client_return", place, -take, "lbs", lot_id=lot["id"], **who)
                    left -= take

        uses = [f"lot:{lot['id']}", f"order:{order['id']}"]
        return Built(out, post, party_id=order["party_id"], uses=uses)
