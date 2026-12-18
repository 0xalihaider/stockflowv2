"""P5-44 (PERM-E3, PD-39): a PC whose role may not see costs is sent documents without them and still works."""

from datetime import date

import pytest
from ops_support import World

from stockflow.domain.errors import ValidationError
from stockflow.domain.settings import DEFAULTS, check


def test_the_cost_field_list_is_a_setting_with_checks():
    assert {"rate", "rate_per_lb", "amount", "bill"} <= set(DEFAULTS["cost_fields"])
    assert check("cost_fields", ["rate", "bill"]) == ["rate", "bill"]
    assert check("cost_fields", []) == []  # the Owner may show everything to everyone
    for bad in ("rate", ["Rate"], ["rate", "rate"], [1], ["a b"]):
        with pytest.raises(ValidationError):
            check("cost_fields", bad)


def test_sizing_output_saves_when_the_order_arrived_without_its_rate(conn):
    w = World(conn)
    w.bora()
    order = w.sizing_input()
    # what the server sends a Manager: the same order, minus the cost keys
    conn.execute("UPDATE document SET data = json_remove(data, '$.rate', '$.expected_bill') WHERE id=?", (order,))
    beams = [{"beam_no": f"BM-010{n}", "ends": "4788", "length": "1080", "weight": "248"} for n in (1, 2)]
    out = w.save(
        "sizing_output",
        {"date": date(2026, 12, 8), "input_id": order, "beams_in": beams, "returned": "38", "close": True},
    )
    data = w.svc.get(out)["data"]
    assert data["bill"] is None and data["expected_bill"] is None  # the server fills the bill in
    assert w.stock("beams_ready", unit="beam") == 2  # stock is posted all the same
    assert (
        conn.execute("SELECT COUNT(*) FROM bill_live WHERE bill_no=?", (w.svc.get(out)["doc_no"],)).fetchone()[0] == 0
    )
