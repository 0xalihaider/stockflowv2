"""Money paid but not yet set against a bill is used on the next bill (FIN-07)."""

from __future__ import annotations

import json
from decimal import Decimal

from stockflow.services import books
from stockflow.services.posting import Posting


def apply(posting: Posting, party_id: str, bill_id: str) -> None:
    conn = posting.conn
    payments = conn.execute(
        "SELECT id, doc_no, data FROM document_live WHERE doc_type='payment' AND party_id=? "
        "ORDER BY doc_date, doc_no, id",
        (party_id,),
    ).fetchall()
    for payment in payments:
        used = conn.execute(
            "SELECT dsum(amount) FROM bill_allocation_live WHERE source_id=?", (payment["id"],)
        ).fetchone()[0]
        unused = Decimal(json.loads(payment["data"])["amount"]) - Decimal(used or 0)
        take = min(unused, books.bill_state(conn, bill_id, posting.on).balance)
        if take > 0:
            posting.allocate("advance", bill_id, take, source=(payment["id"], payment["doc_no"]))
