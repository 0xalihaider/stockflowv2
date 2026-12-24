"""Money paid, claimed or returned as yarn, but not yet set against a bill is used on the next bill (FIN-07, PD-76)."""

from __future__ import annotations

import json
from decimal import Decimal

from stockflow.services import books
from stockflow.services.posting import Posting


def apply(posting: Posting, party_id: str, bill_id: str, *, keep: Decimal = Decimal(0)) -> None:
    """`keep` of the bill is left open for a debit note made with it."""
    conn = posting.conn
    bill = conn.execute("SELECT direction FROM bill WHERE id=?", (bill_id,)).fetchone()
    owed_to_us = bill is not None and bill["direction"] == "receivable"
    types = "'receipt'" if owed_to_us else "'payment', 'debit_note', 'yarn_return'"  # constants only
    payments = conn.execute(
        "SELECT id, doc_no, data FROM document_live AS d WHERE party_id=? "  # noqa: S608
        f"AND doc_type IN ({types}) AND NOT EXISTS (SELECT 1 FROM document_live AS c "
        "WHERE c.doc_type='cheque_status' AND c.data ->> 'cheque_id'=d.id "
        "AND c.data ->> 'status' IN ('Bounced', 'Cancelled')) ORDER BY doc_date, doc_no, id",
        (party_id,),
    ).fetchall()
    for payment in payments:
        used = conn.execute(
            "SELECT dsum(amount) FROM bill_allocation_live WHERE source_id=?", (payment["id"],)
        ).fetchone()[0]
        unused = Decimal(json.loads(payment["data"]).get("amount") or 0) - Decimal(used or 0)  # 0: hidden from role
        take = min(unused, books.bill_state(conn, bill_id, posting.on).balance - keep)
        if take > 0:
            posting.allocate("advance", bill_id, take, source=(payment["id"], payment["doc_no"]))
