"""Debit note: a claim against a supplier or processor (FIN-19). Always made by the entry that found the fault.

That entry puts `claim_amount` in its data; DocumentService then posts the note against the bill it made. What the
bill cannot take stays an advance (PD-76), used on the next bill (services/ops/advances.py).
"""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from stockflow.services import books
from stockflow.services.ops.base import Built, Context, DocType, number, s
from stockflow.services.posting import Posting


class DebitNote(DocType):
    name, title, menu, series = "debit_note", "Debit Note", "operations.bora_entry", "debit_note"
    child_only = True

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        party_id, bill_id = data["party_id"], data["bill_id"]  # no bill: all of it is an advance
        amount = number(data, "amount", positive=True)
        out = {
            "date": ctx.on.isoformat(),
            "party_id": party_id,
            "amount": s(amount),
            "bill_id": bill_id,
            "notes": data["notes"],
        }

        def post(p: Posting) -> None:
            p.ledger("debit_note", party_id, debit=s(amount) or "0")
            take = min(amount, books.bill_state(p.conn, bill_id, p.on).balance) if bill_id else Decimal(0)
            if take > 0:
                p.allocate("debit_note", bill_id, take)

        return Built(out, post, party_id=party_id)
