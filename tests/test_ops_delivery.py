"""P7-17, P7-18 (brought forward), P5-43: Job Work Delivery and the conversion bill (PRD Part 7 §4.3, F-19, F-21)."""

from datetime import date
from decimal import Decimal

import pytest
from ops_support import OWNER, World

from stockflow.domain.errors import ValidationError
from stockflow.services import books
from stockflow.services.ops import queries
from stockflow.services.settings_service import SettingsService


@pytest.fixture
def w(conn):
    return World(conn)


def client_cloth(w, meters="1000"):
    """A client's order, its beam and yarn, woven and doffed as client cloth."""
    order = w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                 "meters": "1000", "rate": "0.30", "wastage_pct": "3"})  # fmt: skip
    beams = [{"beam_no": "CB-1", "ends": "4788", "length": "1080", "weight": "248"}]
    w.save("client_beams", {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality,
                            "order_id": order, "beams_in": beams})  # fmt: skip
    w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-B", "Bana", rate="0")])
    w.save("beam_loading", {"date": date(2026, 12, 3), "loom_id": w.loom, "beam_id": w.beam("CB-1")})
    w.production(bana_lot_id=w.lot("C-B"))
    doff = w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": meters, "grade": "A"})
    return order, doff


def deliver(w, order, *thans, **kw):
    data = {"date": date(2026, 12, 15), "order_id": order, "lines": [{"than_id": t} for t in thans]} | kw
    return w.save("job_work_delivery", data)


def test_1000_meters_at_ppi_68_and_rate_030_bills_20400(w):
    order, doff = client_cloth(w, "1000")
    doc = deliver(w, order, doff)
    data = w.svc.get(doc)["data"]
    assert (data["meters"], data["picks"], data["amount"]) == ("1000", "68000", "20400")
    assert books.stock_balance(w.conn, "grey_cloth", than_id=doff) == 0
    bill = w.conn.execute("SELECT total, source_type FROM bill_live WHERE source_id=?", (doc,)).fetchone()
    assert (Decimal(bill[0]), bill[1]) == (Decimal("20400"), "job_work_delivery")
    assert books.party_balance(w.conn, w.client) == Decimal("20400")
    # with Dispatch Gatepass on, the gatepass is made there, not at save (P7-19)
    assert w.conn.execute("SELECT count(*) FROM gatepass WHERE source_id=?", (doc,)).fetchone()[0] == 0


def test_per_yard_changes_the_picks(w):
    SettingsService(w.conn, OWNER).set("pick_rate_unit", "yard")
    order, doff = client_cloth(w, "100")
    data = w.svc.get(deliver(w, order, doff))["data"]
    assert Decimal(data["picks"]) > Decimal("6800")  # yards are more than meters (F-19)


def test_only_this_clients_cloth_and_only_once(w):
    order, doff = client_cloth(w, "50")
    deliver(w, order, doff)
    with pytest.raises(ValidationError, match="no cloth in stock"):
        deliver(w, order, doff)
    own = w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                               "meters": "10", "rate": "0.3"})  # fmt: skip
    with pytest.raises(ValidationError, match="add at least one than"):
        deliver(w, own)


def test_cancel_returns_the_cloth_and_voids_the_bill(w):
    order, doff = client_cloth(w, "40")
    doc = deliver(w, order, doff)
    w.svc.cancel(doc, "wrong than")
    assert books.stock_balance(w.conn, "grey_cloth", than_id=doff) == 40
    assert books.party_balance(w.conn, w.client) == 0


def test_the_doffing_cannot_be_cancelled_while_delivered(w):
    order, doff = client_cloth(w, "40")
    deliver(w, order, doff)
    with pytest.raises(ValidationError):
        w.svc.cancel(doff, "oops")


def test_order_shows_delivered_meters_and_status(w):
    order, doff = client_cloth(w, "40")
    assert queries.job_reconciliation(w.conn, order)["delivered_meters"] == 0
    deliver(w, order, doff)
    assert queries.job_reconciliation(w.conn, order)["delivered_meters"] == 40
    assert w.svc.entries("job_order")[0]["status_text"] == "Partly delivered"


def test_client_processed_lot_with_stock_is_a_delivery_choice(w):
    doc = w.save(
        "opening_lot",
        {
            "date": date(2026, 12, 1),
            "quality_id": w.quality,
            "kind": "printed",
            "owner": "client",
            "party_id": w.client,
            "lots": [{"lot_no": "CLIENT-PRINTED", "quantity": "25", "grade": "A"}],
        },
    )
    lot_id = w.svc.get(doc)["data"]["lots"][0]["id"]

    assert dict(queries.choices(w.conn, "client_thans"))[lot_id] == "CLIENT-PRINTED"
