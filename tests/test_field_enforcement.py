"""Field Visibility in services (PF-05; PRD Part 4 §4.2, PERM-13 to PERM-15, CC-68)."""

import json
from datetime import date

import pytest
from ops_support import D, World, party

from stockflow.domain.errors import ValidationError
from stockflow.domain.fields import FIELDS
from stockflow.domain.session import Session
from stockflow.services.field_service import INCOMPLETE, FieldService, books_warning
from stockflow.services.inventory import stock
from stockflow.services.masters import EMPLOYEE, MasterService
from stockflow.services.ops import DocumentService, queries
from stockflow.services.party_service import PartyService
from stockflow.services.settings_service import SettingsService

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

OWNER = Session.builtin("owner", "u1")
MANAGER = Session.builtin("manager", "u2")
MANAGER2 = Session.builtin("manager", "u9")


def rule(conn, key, level, role="manager", user_id=None):
    FieldService(conn, OWNER).set(key, level, role=None if user_id else role, user_id=user_id)


def stored(conn, doc_id):
    return json.loads(conn.execute("SELECT data FROM document WHERE id=?", (doc_id,)).fetchone()[0])


def salaried(conn):
    """Only a salary worker has a rate on the employee row."""
    return MasterService(conn, OWNER, EMPLOYEE).create(
        {"name": "Salim", "job": "Weaver", "pay_type": "Salary", "rate": "0.12"})  # fmt: skip


def bora_data(w, **over):
    data = {"date": date.today(), "party_id": w.supplier, "owner": "own",
            "lines": [w.line("T-031", "Tana")]}  # fmt: skip
    return data | over


def sizing_data(w, **over):
    data = {"date": date.today(), "party_id": w.sizer, "lot_id": w.lot("T-031"), "bags": "5", "weight": "500",
            "quality_id": w.quality, "beam_length": "1080", "beams": "2", "rate_basis": "beam"}  # fmt: skip
    return data | over


@pytest.fixture
def world(conn):
    w = World(conn)
    conn.execute("UPDATE party SET default_rate='20000' WHERE id=?", (w.sizer,))
    w.bora()
    SettingsService(conn, OWNER).set("manager_edit_own_same_day", True)
    return w


def test_cc68_hidden_rate_hides_the_totals_but_both_are_still_saved(conn, world):
    rule(conn, "sizing_input.rate", "hidden")
    svc = DocumentService(conn, MANAGER)
    preview, _ = svc.preview("sizing_input", sizing_data(world))
    assert "rate" not in preview and "expected_bill" not in preview
    with pytest.raises(ValidationError, match="role cannot"):
        svc.save("sizing_input", sizing_data(world, rate="1"), accept_warnings=True)
    doc = svc.save("sizing_input", sizing_data(world), accept_warnings=True)
    assert (stored(conn, doc)["rate"], stored(conn, doc)["expected_bill"]) == ("20000", "40000")
    for row in (svc.get(doc), svc.entries("sizing_input")[0]):
        assert "rate" not in row["data"] and "expected_bill" not in row["data"]
    assert DocumentService(conn, OWNER).get(doc)["data"]["expected_bill"] == "40000"
    challan = queries.sizing_challan(conn, MANAGER, doc)
    assert challan["weight"] == "500"


def test_manager_defaults_are_the_same_as_before_typing_still_works(conn, world):
    worker = salaried(conn)
    svc = DocumentService(conn, MANAGER)
    data = bora_data(world, lines=[world.line("T-040", "Tana")])
    assert svc.preview("bora_entry", data)[0]["bill_total"] == "150000"
    doc = svc.save("bora_entry", data, accept_warnings=True)
    got = svc.get(doc)["data"]  # what this PC typed is not stripped by a default
    assert got["lines"][0]["rate_per_10"] == "3000" and got["bill_total"] == "150000"
    svc.save("bora_entry", got, doc_id=doc, reason="same day", accept_warnings=True)
    row = stock.yarn_stock(conn, MANAGER)[0]
    assert "rate_per_lb" not in row and "value" not in row and row["balance"] > 0
    assert "value" not in {c["key"] for c in stock.summary(conn, MANAGER)}
    assert "value" in {c["key"] for c in stock.summary(conn, OWNER)}
    assert "rate" not in MasterService(conn, MANAGER, EMPLOYEE).get(worker)
    assert MasterService(conn, OWNER, EMPLOYEE).get(worker)["rate"] == D("0.12")


def test_a_per_user_exception_widens_one_field(conn, world):
    worker = salaried(conn)
    rule(conn, "yarn_stock.value", "editable", user_id=MANAGER2.user_id)
    rule(conn, "employee.rate", "view", user_id=MANAGER2.user_id)
    widened = stock.yarn_stock(conn, MANAGER2)[0]
    assert widened["value"] > 0 and "rate_per_lb" not in widened
    assert "value" not in stock.yarn_stock(conn, MANAGER)[0]
    assert "value" in {c["key"] for c in stock.summary(conn, MANAGER2)}
    assert MasterService(conn, MANAGER2, EMPLOYEE).get(worker)["rate"] == D("0.12")
    assert "rate" not in MasterService(conn, MANAGER, EMPLOYEE).get(worker)


def test_cc68_hidden_required_fields_take_their_default(conn, world):
    for key in ("bora_entry.credit_days", "bora_entry.lbs_per_bag", "bora_entry.lot_no", "bora_entry.owner",
                "bora_entry.paid_now"):  # fmt: skip
        rule(conn, key, "hidden")
    svc = DocumentService(conn, MANAGER)
    line = world.line("", "Bana") | {"lbs_per_bag": ""}
    doc = svc.save("bora_entry", bora_data(world, owner="own", lines=[line]), accept_warnings=True)
    data = stored(conn, doc)
    assert (data["credit_days"], data["owner"], data["paid_now"]) == (30, "own", "0")
    assert (data["lines"][0]["lbs_per_bag"], data["lines"][0]["lot_no"]) == ("100", "B-033")
    assert "lbs_per_bag" not in svc.get(doc)["data"]["lines"][0]
    for over in ({"credit_days": "7"}, {"lines": [world.line("", "Bana") | {"lbs_per_bag": "90"}]}):
        with pytest.raises(ValidationError, match="role cannot"):
            svc.save("bora_entry", bora_data(world, **over), accept_warnings=True)


def test_view_only_is_refused_and_hidden_keeps_its_value_on_edit(conn, world):
    svc = DocumentService(conn, MANAGER)
    data = bora_data(world, vehicle_no="LEA-1", lines=[world.line("T-040", "Tana")])
    doc = svc.save("bora_entry", data, accept_warnings=True)
    rule(conn, "bora_entry.vehicle_no", "view")
    with pytest.raises(ValidationError, match="role cannot"):
        new = bora_data(world, vehicle_no="X", lines=[world.line("T-041", "Tana")])
        svc.save("bora_entry", new, accept_warnings=True)
    got = svc.get(doc)["data"]
    for bad in ("LEA-2", ""):
        with pytest.raises(ValidationError, match="role cannot"):
            svc.save("bora_entry", got | {"vehicle_no": bad}, doc_id=doc, reason="r", accept_warnings=True)
    svc.save("bora_entry", got | {"notes": "n"}, doc_id=doc, reason="r", accept_warnings=True)
    rule(conn, "bora_entry.vehicle_no", "hidden")
    got = svc.get(doc)["data"]
    assert "vehicle_no" not in got
    svc.save("bora_entry", got, doc_id=doc, reason="r", accept_warnings=True)
    assert stored(conn, doc)["vehicle_no"] == "LEA-1"


def test_view_only_required_without_a_default_is_typed_once_then_locked(conn, world):
    rule(conn, "bora_entry.rate_per_10", "view")
    svc = DocumentService(conn, MANAGER)
    doc = svc.save("bora_entry", bora_data(world, lines=[world.line("T-040", "Tana")]), accept_warnings=True)
    got = svc.get(doc)["data"]
    got["lines"][0]["rate_per_10"] = "9"
    with pytest.raises(ValidationError, match="role cannot"):
        svc.save("bora_entry", got, doc_id=doc, reason="r", accept_warnings=True)


def test_masters_refuse_and_leave_out_fields_by_rule(conn, world):
    buyer = party(conn, "Buyer Co", "Buyer", city="Faisalabad", phone="1")
    rule(conn, "party.city", "hidden", role="owner")
    rule(conn, "party.phone", "view", role="owner")
    svc = PartyService(conn, OWNER)
    assert "city" not in svc.get(buyer)
    assert all("city" not in r for r in svc.list_page())
    for bad in ({"city": "Lahore"}, {"phone": "2"}, {"phone": ""}):
        with pytest.raises(ValidationError, match="role cannot"):
            svc.update(buyer, bad)
    svc.update(buyer, {"address": "Road", "city": "", "phone": "1"})  # what a form sends back
    assert tuple(conn.execute("SELECT city, phone FROM party WHERE id=?", (buyer,)).fetchone()) == ("Faisalabad", "1")
    sent = json.loads(
        conn.execute("SELECT payload FROM outbox WHERE entity_id=? ORDER BY seq DESC", (buyer,)).fetchone()[0]
    )
    assert "city" not in sent and sent["address"] == "Road"  # not uploaded: the server keeps what it has
    with pytest.raises(ValidationError, match="role cannot"):
        svc.create({"party_name": "N", "party_type": "Company", "roles": ["Buyer"], "city": "Lahore"})


def test_reports_and_prints_leave_out_revealing_totals(conn, world):
    session = Session.builtin("accountant", "u5")
    rule(conn, "payables.total", "hidden", role="accountant")
    rows, totals = queries.payables(conn, session, today=date(2026, 12, 2))
    assert rows and not {"total", "balance"} & set(rows[0]) and totals == {}
    rule(conn, "movement_history.quantity", "hidden", role="accountant")
    assert "quantity" not in stock.movements(conn, session)[0][0]
    w_party = party(conn, "Waste Man", "Waste Buyer")
    order = world.sizing_input(lot_id=world.lot("T-031"))
    rule(conn, "sizing_input.weight", "hidden")
    assert queries.sizing_challan(conn, MANAGER, order)["weight"] == ""
    assert queries.sizing_challan(conn, OWNER, order)["weight"] == "500"
    assert w_party


def test_every_default_token_is_one_the_services_apply():
    assert {f.default for f in FIELDS.values() if f.default} == {
        "own", "party_credit_days", "zero", "next_lot_no", "setting_weight_per_bag", "party_default_rate",
        "per_beam", "bags_weight", "quality_ends", "ordered_ends", "grade_a", "setting_pick_rate_unit",
        "setting_wastage_pct", "setting_tana_crimp_pct", "setting_bana_crimp_pct", "account_type", "tana_store",
        "company", "present", "advance", "by_type", "from_party", "quality_count", "all_in_stock", "process_basis",
        "from_issue", "packing_spec", "one",  # In-house Packing: the spec's length, one piece per pack
    }  # fmt: skip


def test_hidden_place_of_a_stock_adjustment_takes_the_tana_store(conn, world):
    lot = world.lot("T-031")
    doc = world.save("stock_adjustment", {"lot_id": lot, "counted": "1", "adjust_reason": "count"})
    assert stored(conn, doc)["place"] == "tana_store"
    assert D(stored(conn, doc)["counted"]) == 1


def test_pd91_a_hidden_amount_warns_that_book_totals_are_partial(conn):
    manager = Session.builtin("manager", "u")
    assert books_warning(conn, manager) == ""
    rule(conn, "bora_entry.bill_total", "hidden")
    assert books_warning(conn, manager) == INCOMPLETE
    assert books_warning(conn, OWNER) == ""


def test_pd91_a_hidden_opening_balance_also_warns(conn):
    rule(conn, "party.opening_balance", "hidden")
    assert books_warning(conn, Session.builtin("manager", "u")) == INCOMPLETE
    assert books_warning(conn, OWNER) == ""
