"""The sale pick lists must not read the stock and the lot once per item: with thousands of lots that froze."""

from datetime import date

from stockflow.domain.session import Session
from stockflow.services.ops import DocumentService, sales
from stockflow.services.party_service import PartyService


def test_yarn_pick_list_uses_a_fixed_number_of_queries(conn):
    owner = Session.builtin("owner", "u1")
    party = PartyService(conn, owner).create({"party_name": "Mills", "party_type": "Company", "roles": ["Supplier"]})
    line = {"yarn_type": "Cotton", "count": "30", "use": "Tana", "bags": "5", "lbs_per_bag": "100"}
    lines = [line | {"lot_no": f"L-{n:02}", "rate_per_10": "3000"} for n in range(30)]
    DocumentService(conn, owner).save(
        "bora_entry",
        {"date": date.today(), "party_id": party, "owner": "own", "credit_days": 30, "lines": lines},
        accept_warnings=True,
    )
    statements: list[str] = []
    conn.set_trace_callback(statements.append)
    found = sales.choices(conn, "other_items")
    conn.set_trace_callback(None)
    assert len(found) == 30 and found[0][1].startswith("Tana yarn L-00 (")
    assert len([s for s in statements if s.lstrip().upper().startswith("SELECT")]) < 12
