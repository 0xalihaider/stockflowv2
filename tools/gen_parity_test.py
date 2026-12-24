"""Writes supabase/tests/zz_parity_test.sql: the app's own saves, replayed on the server (ADR-0003 point 7).

The scenario runs here on a throwaway SQLite database with fixed ids and times. The SQL test sends the same payloads
to the server functions and checks that every document and every book line comes out the same, then tries the
refused, duplicate and clashing cases. Run `uv run python tools/gen_parity_test.py` after changing either side;
tests/test_parity_sql.py fails when the file is stale.
"""

from __future__ import annotations

# ruff: noqa: S608, E501
import json
import sys
import tempfile
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
TARGET = ROOT / "supabase" / "tests" / "zz_parity_test.sql"
OWNER_ID = "e0000000-0000-0000-0000-0000000000a1"
STAMP = "2026-12-18T00:00:00.000+00:00"

# table -> columns that must match the server line for line
BOOKS = {
    "stock_movement": "place quantity unit lot_id beam_id than_id quality_id grade loom_id owner owner_party_id "
    "printed_lot_id packed_lot_id fent_lot_id design_id processor_party_id issue_id input_stage "
    "waste_source source_type source_id source_no move_date reverses_id",
    "ledger_line": "party_id debit credit source_type source_id source_no entry_date reverses_id",
    "cash_line": "account_id money_in money_out source_type source_id entry_date reverses_id",
    "bill": "direction party_id bill_no total due_date source_id",
    "bill_allocation": "bill_id amount source_type source_id entry_date reverses_id",
    "bill_void": "bill_id",
    "gatepass": "gatepass_no direction party_id source_id returnable",
    "gatepass_event": "gatepass_id kind",
    "worker_line": "employee_id kind amount quantity rate source_type source_id entry_date reverses_id",
}
_NUMERIC = {"quantity", "debit", "credit", "money_in", "money_out", "total", "amount", "rate"}


class _Server:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def call_rpc(self, rpc, params, *, as_user=None):
        payload = params["payload"]
        self.calls.append((rpc, payload))
        result = {"status": "applied", "version": payload["base_version"] + 1, "party_code": None}
        if rpc == "sf_set_feature_switch":
            result["versions"] = {payload["key"]: result["version"]}
        return result


def _scenario(conn):
    from ops_support import World, party

    from stockflow.domain.session import Session
    from stockflow.services.feature_service import FeatureService
    from stockflow.services.settings_service import SettingsService
    from stockflow.sync.engine import SyncEngine
    from stockflow.sync.worker import APPLIERS

    server = _Server()
    owner = Session.builtin("owner", OWNER_ID)

    def push():
        SyncEngine(conn, server, APPLIERS).run_once()

    with patch("ops_support.OWNER", owner):
        w = World(conn, owner)
        push()

        def step(result):
            push()
            return result

        def edit(doc, kind, **change):
            data = w.svc.get(doc)["data"] | change
            return step(w.save(kind, data, doc_id=doc, reason="corrected"))

        def cancel(doc):
            w.svc.cancel(doc, "entered in error")
            push()

        features = FeatureService(conn, owner)
        features.set("legacy_gatepasses", True)  # the v2 gatepasses, so both sides post and compare them
        features.set("legacy_waste_sale", True)
        push()
        first = step(w.bora(paid_now="100000", paid_from=w.account))
        lines = w.svc.get(first)["data"]["lines"]
        lines[1] |= {"bags": "6", "weighed_lbs": None, "rate_per_10": "3050"}
        edit(first, "bora_entry", lines=lines, paid_now="90000")
        pay = {"date": date(2026, 12, 2), "party_id": w.supplier, "account_id": w.account, "mode": "Cash"}
        payment = step(w.save("payment", pay | {"amount": "300000"}))  # the rest stays as an advance
        step(w.bora(date=date(2026, 12, 2), lines=[w.line("T-040", "Tana", bags="3", rate="2990.5")]))
        cancel(payment)
        short = step(  # CC-01: billed 500, weighed 492; an edit keeps both weights
            w.bora(
                date=date(2026, 12, 2),
                driver_name="Aslam",
                driver_phone="0300-1234567",
                lines=[w.line("T-041", "Tana") | {"weighed_lbs": "492"}],
            )  # fmt: skip
        )
        edit(short, "bora_entry", notes="wet bags")
        claim = step(  # P6R-10: the claim comes off the bill first, Paid Now takes the rest
            w.bora(
                date=date(2026, 12, 2),
                claim_supplier=True,
                paid_now="150000",
                paid_from=w.account,
                lines=[w.line("T-042", "Tana") | {"weighed_lbs": "492"}],
            )  # fmt: skip
        )
        edit(claim, "bora_entry", notes="claimed")
        dropped = step(w.bora(date=date(2026, 12, 2), claim_supplier=True,
                              lines=[w.line("T-043", "Tana") | {"weighed_lbs": "495.5"}]))  # fmt: skip
        cancel(dropped)
        payment = step(w.save("payment", pay | {"amount": "90000", "mode": "Cheque", "cheque_no": "1"}))
        edit(payment, "payment", amount="80000", allocations=None)

        si = step(w.sizing_input())
        spare = step(w.sizing_input(lot_id=w.lot("T-040"), weight="100", beams="1", beam_length="100",
                                    rate="7.5", rate_basis="lb"))  # fmt: skip
        cancel(spare)
        one = [{"beam_no": "BM-0101", "ends": "4788", "length": "1080", "weight": "248"}]
        two = [{"beam_no": "BM-0102", "ends": "4788", "length": "1080", "weight": "248.3"}]
        step(w.sizing_output(si, beams_in=one, returned="0", close=False, bill="20000"))
        closing = step(w.sizing_output(si, beams_in=two, returned="38", bill="20000"))
        edit(closing, "sizing_output", returned="37.5")

        # CC-04: two lots on one order, received in two parts and split across the lots
        step(w.bora(date=date(2026, 12, 2), lines=[w.line("T-044", "Tana", bags="3"), w.line("T-045", "Tana")]))
        pair = step(w.sizing_input(lot_id=None, bags=None, weight=None, beams="2", rate="7.5", rate_basis="lb",
                                   lines=[{"lot_id": w.lot("T-044"), "weight": "250"},
                                          {"lot_id": w.lot("T-045"), "bags": "3"}]))  # fmt: skip
        first = [{"beam_no": "BM-0201", "ends": "4788", "length": "1080"}]
        second = [{"beam_no": "BM-0202", "ends": "4788", "length": "1080"}]
        step(w.sizing_output(pair, beams_in=first, returned="50", close=False, bill="1000"))
        rest = step(w.sizing_output(pair, beams_in=second, returned="20", bill="1000"))
        edit(rest, "sizing_output", returned="19")

        # P6R-12: unreturned yarn claimed off the sizing bill, and on an order closed with no beams and no bill
        step(w.bora(date=date(2026, 12, 2), lines=[w.line("T-046", "Tana"), w.line("T-047", "Tana")]))
        kept = step(w.sizing_input(lot_id=w.lot("T-046"), beams="2"))
        claimed_so = step(w.sizing_output(kept, beams_in=[{"beam_no": "BM-0301", "ends": "4788", "length": "1080"}],
                                          returned="0", close=True, bill="1000", claim_unreturned=True))  # fmt: skip
        edit(claimed_so, "sizing_output", returned="10")
        lost = step(w.sizing_input(lot_id=w.lot("T-047")))
        step(w.sizing_output(lost, beams_in=[], returned="0", bill=None, claim_unreturned=True, claim_amount="900"))

        order = step(w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                          "meters": "1000", "rate": "0.30", "wastage_pct": "3"}))  # fmt: skip
        step(w.save("client_beams", {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality,
                                     "order_id": order,
                                     "beams_in": [{"beam_no": "CB-1", "length": "900"}]}))  # fmt: skip
        step(w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-9", "Bana", rate="0")]))
        edit(order, "job_order", meters="1200")

        load = step(w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom,
                                            "beam_id": w.beam("BM-0101")}))  # fmt: skip
        SettingsService(conn, owner).set("bana_wastage_posting", "entry")
        push()
        step(w.production(bana_lbs="6.5"))  # P6R-14: the legacy switch is off, so the timing is ignored
        features.set("legacy_bana_posting", True)
        push()
        night = step(w.production(shift="Night", bana_lbs="7.25", stop_min="0"))
        edit(night, "production", meters="31.5")
        SettingsService(conn, owner).set("bana_wastage_posting", "doffing")
        push()
        step(w.production(date=date(2026, 12, 11), meters="33.333", bana_lbs="8"))
        than = step(w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "95",
                                       "grade": "B", "weight_kg": "18.2"}))  # fmt: skip
        edit(than, "doffing", meters="96.5")
        stop = {"date": date(2026, 12, 12), "time": "08:00", "loom_id": w.loom, "stop_reason": "Mechanical"}
        step(w.save("loom_state", stop | {"state": "Repair"}))
        step(w.save("loom_state", stop | {"state": "Running", "time": "9:30"}))
        finish = step(w.save("beam_finish", {"date": date(2026, 12, 20), "load_id": load}))
        cancel(finish)
        SettingsService(conn, owner).set("bana_wastage_posting", "beam_finished")  # P6R-16: waste on doffed meters
        push()
        step(w.save("beam_finish", {"date": date(2026, 12, 21), "load_id": load}))

        # Part 7 §4.3: the client's cloth is woven on its own beam and delivered, with the conversion bill
        step(w.save("beam_loading", {"date": date(2026, 12, 21), "loom_id": w.loom, "beam_id": w.beam("CB-1")}))
        step(w.production(date=date(2026, 12, 21), bana_lot_id=w.lot("C-9"), meters="30", bana_lbs="7"))
        cloth = step(w.save("doffing", {"date": date(2026, 12, 21), "loom_id": w.loom, "meters": "30", "grade": "A"}))
        delivery = step(w.save("job_work_delivery", {"date": date(2026, 12, 22), "order_id": order,
                                                     "lines": [{"than_id": cloth}], "vehicle_no": "LEB-77"}))  # fmt: skip
        cancel(delivery)
        # P6R-18 (PD-70): the same cloth billed per meter, and a second order opened per meter and closed empty
        edit(order, "job_order", rate_basis="meter", rate="12.5")
        spare = step(w.save("job_order", {"date": date(2026, 12, 22), "party_id": w.client, "quality_id": w.quality,
                                          "meters": "10", "rate": "9", "rate_basis": "pick_yard",
                                          "processing_allowed": True}))  # fmt: skip
        edit(spare, "job_order", closed=True)
        step(w.save("job_work_delivery", {"date": date(2026, 12, 22), "order_id": order,
                                          "lines": [{"than_id": cloth}]}))  # fmt: skip

        # Part 6: waste sold (with and without Paid Now), counting differences in every store
        from ops_support import party

        from stockflow.services.ops.inventory import waste_groups

        buyer = party(conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)
        push()
        in_stock = sum((g["lbs"] for g in waste_groups(conn)), Decimal(0))
        first = (in_stock / 8).quantize(Decimal("0.001"))
        sale = step(w.save("waste_sale", {"date": date(2026, 12, 22), "party_id": buyer, "weight": str(first),
                                          "rate": "40", "received_now": "300", "received_into": w.account}))  # fmt: skip
        edit(sale, "waste_sale", weight=str(first * 2))
        cancel(sale)
        step(w.save("waste_sale", {"date": date(2026, 12, 23), "party_id": buyer, "weight": str(first * 3),
                                   "rate": "42.5", "vehicle_no": "LEA-123"}))  # fmt: skip
        left = sum((g["lbs"] for g in waste_groups(conn, "sizing")), Decimal(0))
        step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "waste", "waste_source": "sizing",
                                         "counted": str(left + Decimal("0.5")), "adjust_reason": "Found a bag"}))  # fmt: skip
        ends = sum((g["lbs"] for g in waste_groups(conn, "beam_ends")), Decimal(0))
        step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "waste", "waste_source": "beam_ends",
                                         "counted": str(ends - 5), "adjust_reason": "Sold by weight"}))  # fmt: skip
        bana = w.stock("bana_store", lot_id=w.lot("B-032"))
        adjustment = step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "bana_store",
                                                      "lot_id": w.lot("B-032"), "counted": str(bana - 3),
                                                      "adjust_reason": "Bag weight short"}))  # fmt: skip
        edit(adjustment, "stock_adjustment", counted=str(bana - 4))
        step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "grey_cloth", "than_id": than,
                                         "counted": str(w.stock("grey_cloth", than_id=than) - Decimal("1.5")),
                                         "adjust_reason": "Cut for a sample"}))  # fmt: skip
        # P6R-08: with the switch off a new entry writes no gatepass, and editing an old one only voids it
        old = step(w.bora(date=date(2026, 12, 25), lines=[w.line("T-050", "Tana")]))
        features.set("legacy_gatepasses", False)
        push()
        edit(old, "bora_entry", notes="corrected after the switch")
        step(w.bora(date=date(2026, 12, 25), lines=[w.line("T-051", "Tana")]))

        # P6R-13: a double-beam loom runs two beams; weavers by shift come from the loom or the load
        from ops_support import master

        two = master(conn, "loom", {"loom_no": "L-08", "loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140",
                                    "double_beam": True, "weavers": {"Morning": [w.weaver]}})  # fmt: skip
        push()
        day = date(2026, 12, 26)
        for beam_no, over in (("BM-0102", {}), ("BM-0201", {"weavers": {"Night": [w.weaver]}})):
            step(w.save("beam_loading", {"date": day, "loom_id": two, "beam_id": w.beam(beam_no)} | over))
        for beam_no, shift in (("BM-0102", "Morning"), ("BM-0201", "Morning"), ("BM-0201", "Night")):
            step(w.production(date=day, shift=shift, loom_id=two, beam_id=w.beam(beam_no), weaver_id=None,
                              bana_lot_id=None, bana_lbs="0", meters="20"))  # fmt: skip
        step(w.save("doffing", {"date": day, "loom_id": two, "beam_id": w.beam("BM-0201"), "meters": "30",
                                "grade": "A"}))  # fmt: skip

        # P6R-16 (CC-14): finished with the last than still to come off with the next beam
        step(w.production(date=day, bana_lot_id=None, bana_lbs="0", meters="20"))
        client = conn.execute("SELECT id FROM beam_load WHERE beam_id=?", (w.beam("CB-1"),)).fetchone()[0]
        step(w.save("beam_finish", {"date": day, "load_id": client, "beam_end": "waste", "last_than_crosses": True}))

        # P6R-15: with Daily Production off a than crosses a beam change (tana from both), then weight is switched off
        step(w.bora(date=day, lines=[w.line("T-060", "Tana")]))
        sized = step(w.sizing_input(date=day, lot_id=w.lot("T-060")))
        step(w.sizing_output(sized, date=day, beams_in=[
            {"beam_no": f"BM-090{n}", "ends": "4788", "length": "1080", "weight": "248"} for n in (1, 2)]))  # fmt: skip
        nine = master(conn, "loom", {"loom_no": "L-09", "loom_type": "Normal Power Loom", "width_in": "72",
                                     "rpm": "140"})  # fmt: skip
        features.set("daily_production", False)
        push()
        first = step(w.save("beam_loading", {"date": day, "loom_id": nine, "beam_id": w.beam("BM-0901")}))
        step(w.save("beam_finish", {"date": day, "load_id": first, "beam_end": "reuse"}))  # P6R-16: a BE-yarn lot
        step(w.save("beam_loading", {"date": day, "loom_id": nine, "beam_id": w.beam("BM-0902")}))
        crossed = step(w.save("doffing", {"date": day, "loom_id": nine, "prev_beam_id": w.beam("BM-0901"),
                                          "prev_meters": "40", "meters": "100", "grade": "A",
                                          "weight_kg": "19"}))  # fmt: skip
        features.set("than_weight_check", False)
        push()
        edit(crossed, "doffing", meters="90", weight_kg="")
        step(w.save("doffing", {"date": day, "loom_id": nine, "meters": "1000", "grade": "B", "weight_kg": "5"}))

        # Phase PY: attendance, advances, sheets, payments and a final settlement, on both sides
        salaried = master(conn, "employee", {"name": "Bashir", "job": "Weaver", "pay_type": "Salary", "rate": "30000",
                                             "joining_date": date(2026, 1, 1)})  # fmt: skip
        leaver = master(conn, "employee", {"name": "Chand", "job": "Weaver", "pay_type": "Salary", "rate": "24000",
                                           "joining_date": date(2026, 1, 1)})  # fmt: skip
        features.set("attendance_register", True)
        push()
        month = date(2026, 12, 27)
        step(w.save("attendance", {"date": month, "lines": [{"employee_id": salaried, "ot_hours": "2"}]}))
        features.set("attendance_register", False)
        push()

        def advance(who, amount, **more):
            return step(w.save("advance", {"date": month, "employee_id": who, "amount": amount,
                                           "paid_from": w.account} | more))  # fmt: skip

        advance(salaried, "2000")
        gone = advance(salaried, "500")
        cancel(gone)
        forgiven = advance(w.weaver, "700", recovery_plan="manual")
        step(w.save("advance_write_off", {"date": month, "advance_id": forgiven, "write_off_reason": "Flood"}))
        step(w.save("earning_adjustment", {"date": month, "employee_id": w.weaver, "amount": "150",
                                           "adjust_reason": "Bonus"}))  # fmt: skip
        sheet = step(w.save("salary_sheet", {"date": month, "lines": [
            {"employee_id": salaried, "days_present": "28", "ot_hours": "4", "bonus": "100"}]}))  # fmt: skip
        piece = step(w.save("contract_sheet", {"date": month, "period_from": date(2026, 12, 1),
                                               "period_to": month, "lines": [{"employee_id": w.weaver}]}))  # fmt: skip
        paid = step(w.save("pay_worker", {"date": month, "employee_id": salaried, "paid_from": w.account,
                                          "amount": "1000", "sheet_id": sheet}))  # fmt: skip
        cancel(paid)
        step(w.save("pay_worker", {"date": month, "employee_id": salaried, "paid_from": w.account,
                                   "amount": "90000", "sheet_id": sheet}))  # fmt: skip
        step(w.save("pay_worker", {"date": month, "employee_id": w.weaver, "paid_from": w.account,
                                   "amount": "20", "sheet_id": piece}))  # fmt: skip
        advance(leaver, "1000")
        step(w.save("final_settlement", {"date": month, "employee_id": leaver, "paid_from": w.account}))

        # Phase OP: purchase return, direct beam receipt, beam transfer, bana issue, client yarn return
        bought = step(w.bora(date=month, lines=[w.line("T-070", "Tana"), w.line("B-071", "Bana")]))
        back = step(w.save("yarn_return", {"date": month, "entry_id": bought, "lot_id": w.lot("T-070"), "lbs": "100",
                                           "return_reason": "Wrong count"}))  # fmt: skip
        edit(back, "yarn_return", lbs="120")
        cancel(back)
        step(w.save("yarn_return", {"date": month, "entry_id": bought, "lot_id": w.lot("T-070"), "bags": "1",
                                    "return_reason": "Damaged"}))  # fmt: skip
        features.set("direct_beam_receipt", True)
        push()
        direct = {"date": month, "party_id": w.sizer, "quality_id": w.quality, "rate": "15000",
                  "beams_in": [{"beam_no": "DB-1", "length": "900"}]}  # fmt: skip
        received = step(w.save("direct_beam", direct))
        cancel(received)
        step(w.save("direct_beam", direct | {"beams_in": [{"beam_no": "DB-2", "length": "900"}]}))
        step(w.save("direct_beam", {"date": month, "party_id": w.client, "quality_id": w.quality, "order_id": order,
                                    "beams_in": [{"beam_no": "DB-3", "length": "500"}]}))  # fmt: skip
        ten, eleven = (master(conn, "loom", {"loom_no": no, "loom_type": "Normal Power Loom", "width_in": "72",
                                             "rpm": "140"}) for no in ("L-10", "L-11"))  # fmt: skip
        push()
        step(w.save("beam_loading", {"date": month, "loom_id": ten, "beam_id": w.beam("DB-2")}))
        issue = step(w.save("bana_issue", {"date": month, "loom_id": ten, "bana_lot_id": w.lot("B-071"),
                                           "bana_lbs": "20"}))  # fmt: skip
        edit(issue, "bana_issue", bana_lbs="25")
        move = step(w.save("beam_transfer", {"date": month, "loom_id": ten, "to_loom_id": eleven,
                                             "move_reason": "Breakdown"}))  # fmt: skip
        cancel(move)
        cancel(issue)
        step(w.save("beam_transfer", {"date": month, "loom_id": ten, "to_loom_id": eleven, "move_reason": "Again"}))
        client_back = step(w.save("client_yarn_return", {"date": month, "order_id": order, "lot_id": w.lot("C-9"),
                                                         "lbs": "10", "return_reason": "Not needed"}))  # fmt: skip
        cancel(client_back)
        step(w.save("client_yarn_return", {"date": month, "order_id": order, "lot_id": w.lot("C-9"), "lbs": "5",
                                           "return_reason": "Left over", "vehicle_no": "LEA-9"}))  # fmt: skip
        # Phase PC: a printer, packing and unpacking, on both sides
        for key in ("processing", "in_house_packing", "multi_unit_packed"):
            features.set(key, True)
            push()
        printing, packing = ("5f000008-0000-4000-8000-000000000001", "5f000008-0000-4000-8000-000000000002")
        printer = party(conn, "Example Printers", "Printer", credit_days=30)
        packer = party(conn, "Example Packers", "Packer")
        spec = master(conn, "packing_spec", {"name": "Suit", "piece_length_m": "2.5", "pieces_per_pack": "5",
                                             "packs_per_carton": "10"})  # fmt: skip
        helper = master(conn, "employee", {"name": "Bilal", "job": "Helper", "pay_type": "Contract",
                                           "contract_basis": "piece"})  # fmt: skip
        master(conn, "rate_card", {"job": "Helper", "basis": "piece", "rate": "15",
                                   "effective_from": date(2026, 1, 1)})  # fmt: skip
        push()
        pieces = [{"than_no": no, "meters": m, "grade": "A", "cost_per_m": "100"}
                  for no, m in (("OP-1", "500"), ("OP-2", "200"), ("OP-3", "300"), ("OP-4", "250"))]  # fmt: skip
        opened = step(w.save("opening_than", {"date": month, "quality_id": w.quality, "pieces": pieces}))
        t1, t2, t3, t4 = (x["id"] for x in w.svc.get(opened)["data"]["pieces"])

        def send(item, **more):
            data = {"date": month, "process_type_id": printing, "party_id": printer, "rate": "30",
                    "lines": [{"item_id": item}]}  # fmt: skip
            return step(w.save("process_issue", data | more))

        def receive(issue, **more):
            return step(w.save("process_receipt", {"date": month, "issue_id": issue} | more))

        def made(doc):
            return w.svc.get(doc)["data"]["lots"]

        spare = send(t3)
        cancel(spare)
        run = send(t1)
        edit(run, "process_issue", vehicle_no="LEA-1")
        receive(run, good="300")
        closing = receive(run, good="174", rejected="6", close=True, bill_no="PR-9")
        printed = made(closing)[0]["id"]
        edit(closing, "process_receipt", notes="checked")
        over = send(t3)
        claimed = receive(over, good="250", close=True, claim_loss=True)
        cancel(claimed)
        receive(over, good="250", returned="20", close=True, claim_loss=True)

        step(w.save("process_issue", {"date": month, "process_type_id": packing, "party_id": packer, "rate": "5",
                                      "packing_spec_id": spec, "lines": [{"item_id": printed, "meters": "100"}]}))  # fmt: skip
        inside = {"date": month, "piece_length_m": "2.5", "pieces": "78", "fents": "4", "material_cost": "200",
                  "lines": [{"item_id": t2}], "packers": [{"employee_id": helper, "pieces": "78"}]}  # fmt: skip
        first_pack = step(w.save("inhouse_packing", inside))
        edit(first_pack, "inhouse_packing", pieces="76", fents="9", packers=[{"employee_id": helper, "pieces": "76"}])
        cancel(first_pack)
        packed = step(w.save("inhouse_packing", inside))
        lot = made(packed)[0]["id"]

        def unpack(of, units, **more):
            data = {"date": month, "lot_id": of, "units": units, "unpack_reason": "Wrong fold"}
            return step(w.save("unpack", data | more))

        cancel(unpack(lot, "10"))
        unpack(lot, "10")
        unpack(lot, "20", repack=True, piece_length_m="5", pieces="10", packers=[{"employee_id": helper,
                                                                                 "pieces": "10"}])  # fmt: skip
        cartons = step(w.save("inhouse_packing", {"date": month, "packing_spec_id": spec, "output_unit": "carton",
                                                  "piece_length_m": "2.5", "pieces": "100",
                                                  "lines": [{"item_id": t4}]}))  # fmt: skip
        unpack(made(cartons)[0]["id"], "1")

        # Phase IV: openings, waste disposal and sale, than tools, use change, adjustments, waste tracking off
        def doc(type_, /, **data):
            return step(w.save(type_, {"date": month} | data))

        doc("opening_yarn", lines=[{"lot_no": "OY-1", "yarn_type": "Cotton", "count": "30", "total_lbs": "400",
                                    "cost_per_lb": "300", "use": "Bana"}])  # fmt: skip
        doc("opening_beams", quality_id=w.quality, beams_in=[{"beam_no": "OB-1", "length": "900"}])
        ours = doc("opening_lot", quality_id=w.quality, kind="printed",
                   lots=[{"lot_no": "OL-1", "quantity": "50", "grade": "A", "cost_per_unit": "120"}])  # fmt: skip
        doc("opening_waste", waste_source="sizing", lbs="30")

        def dispose(**more):
            return doc("waste_disposal", **({"waste_source": "sizing", "action": "write_off", "lbs": "2",
                                             "disposal_reason": "Rotten"} | more))  # fmt: skip

        cancel(dispose())
        dispose()
        dispose(action="give_away", party_id=w.supplier)
        dispose(action="reuse", reuse_lot_id=w.lot("OY-1"))
        dispose(action="sell", party_id=w.supplier, rate="40")
        sold = dispose(action="sell", party_id=w.supplier, rate="40")
        cancel(conn.execute("SELECT id FROM document_live WHERE doc_type='other_sale' AND data ->> 'lines' LIKE "
                            "'%waste%' ORDER BY doc_no DESC LIMIT 1").fetchone()[0])  # fmt: skip
        assert w.svc.get(sold)["status"] == "cancelled"
        doc("use_change", lot_id=w.lot("OY-1"), to_use="Tana", lbs="50", change_reason="Tana short")
        yarn = doc("other_sale", party_id=w.supplier, lines=[{"item": f"tana|{w.lot('OY-1')}", "quantity": "10",
                                                              "rate": "310"}])  # fmt: skip
        assert yarn
        woven = conn.execute("SELECT m.than_id FROM stock_movement_live AS m JOIN document_live AS d ON d.id = "
                             "m.than_id AND d.doc_type = 'doffing' WHERE m.place='grey_cloth' AND m.owner='own' AND m.grade='A' "
                             "GROUP BY m.than_id HAVING dsum(m.quantity) >= 12 ORDER BY d.doc_no LIMIT 3").fetchall()  # noqa: E501  # fmt: skip
        first = woven[0][0]
        fresh = doc("opening_than", quality_id=w.quality, pieces=[
            {"than_no": no, "meters": "60", "grade": "A", "cost_per_m": "100"} for no in ("OP-8", "OP-9")])  # fmt: skip
        second, third = (x["id"] for x in w.svc.get(fresh)["data"]["pieces"])
        regrade = doc("than_tool", than_id=first, tool="regrade", new_grade="B", tool_reason="Holes")
        edit(regrade, "than_tool", new_grade="C")
        cancel(regrade)
        doc("than_tool", than_id=first, tool="regrade", new_grade="B", tool_reason="Holes")
        left = w.stock("grey_cloth", than_id=second)
        doc("than_tool", than_id=second, tool="split", cut_loss="1", tool_reason="Fault",
            pieces=[{"meters": "10"}, {"meters": str(left - 11)}])  # fmt: skip
        doc("than_tool", than_id=third, tool="fent", tool_reason="Torn")
        lot = w.svc.get(ours)["data"]["lots"][0]["id"]
        doc("stock_adjustment", place="printed", processed_lot_id=lot, counted="48", adjust_reason="Count")
        doc("stock_adjustment", place="waste", waste_source="sizing", counted="1", adjust_reason="Count")
        features.set("waste_tracking", False)
        push()
        doc("opening_waste", waste_source="beam_ends", lbs="3")
        step(w.bora(date=month, lines=[w.line("T-090", "Tana")]))
        last = doc("sizing_input", party_id=w.sizer, lot_id=w.lot("T-090"), bags="5", weight="500",
                   quality_id=w.quality, beam_length="1080", beams="2", rate="20000", rate_basis="beam")  # fmt: skip
        step(w.sizing_output(last, date=month, beams_in=[
            {"beam_no": f"BM-095{n}", "ends": "4788", "length": "1080", "weight": "230"} for n in (1, 2)]))  # fmt: skip
        features.set("waste_tracking", True)
        push()
        # Phase 7: invoices, gatepasses, returns, other sales, a processed-cloth delivery, tax and Received Now
        buyer = party(conn, "Example Traders", "Buyer", credit_days=30)
        push()
        goods = doc("opening_than", quality_id=w.quality, pieces=[
            {"than_no": no, "meters": "900", "grade": "A", "cost_per_m": "150"} for no in ("OS-T1", "OS-T2")])  # fmt: skip
        g1, g2 = (x["id"] for x in w.svc.get(goods)["data"]["pieces"])

        def stock_lot(kind, no, quantity, cost, **head):
            made_ = doc("opening_lot", quality_id=w.quality, kind=kind, lots=[
                {"lot_no": no, "quantity": quantity, "grade": "A", "cost_per_unit": cost}], **head)  # fmt: skip
            return w.svc.get(made_)["data"]["lots"][0]["id"]

        packed_lot = stock_lot("packed", "PK-OA", "100", "700")
        measured = stock_lot("packed", "PK-OB", "40", "700", piece_length_m="2.5")
        fent_lot = stock_lot("fent", "FT-OA", "40", "50")

        def item(kind, of, quantity=None, rate="200"):
            return {"item": f"{kind}|{of}", "quantity": quantity, "rate": rate}

        def sell(*lines, type_="sales_invoice", **more):
            return doc(type_, **({"party_id": buyer, "lines": list(lines)} | more))

        first_sale = sell(item("grey", g1, "900"), item("packed", packed_lot, "78", "950"), discount="100",
                          freight="500", other_charges="200", delivery_address="Gate 4")  # fmt: skip
        edit(first_sale, "sales_invoice", freight="600")
        gone_sale = sell(item("packed", measured, "10", "950"), item("fent", fent_lot, "5", "60"))
        cancel(gone_sale)
        paid_sale = sell(item("grey", g2, "100"), received_now="5000", received_into=w.account)
        edit(paid_sale, "sales_invoice", delivery_address="Back gate")
        part = doc("dispatch_gatepass", vehicle_no="LEA-1", driver_cnic="1", bilty_no="B-9", packages="4",
                   lines=[{"item": f"{first_sale}|packed_lot_id|{packed_lot}"}, {"item": f"{paid_sale}|*"}])  # fmt: skip
        assert part
        rest = doc("dispatch_gatepass", vehicle_no="LEA-2", lines=[{"item": f"{first_sale}|*"}])
        cancel(rest)
        rest = doc("dispatch_gatepass", vehicle_no="LEA-3", lines=[{"item": f"{first_sale}|*"}])
        tick = doc("gate_left", gatepass_id=rest, left_time="14:00")
        cancel(tick)
        doc("gate_left", gatepass_id=rest, left_time="15:00")

        def back(sale, of, quantity, **more):
            return doc("sales_return", **({"return_reason": "Wrong item",
                                           "lines": [{"item": f"{sale}|{of}", "quantity": quantity}]} | more))  # fmt: skip

        cancel(back(first_sale, f"packed|{packed_lot}", "5"))
        back(first_sale, f"packed|{packed_lot}", "5")
        back(first_sale, f"grey|{g1}", "100")
        back(paid_sale, f"grey|{g2}", "100", settle="refund", account_id=w.account)
        waste_dealer = party(conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)
        push()
        for kind, of, qty in (("fent", fent_lot, "5"), ("tana", w.lot("OY-1"), "20"), ("waste", "sizing", "0.5")):
            other = sell(item(kind, of, qty, "10"), type_="other_sale", party_id=waste_dealer)
        edit(other, "other_sale", notes="weighed again")
        cancel(other)
        SettingsService(conn, owner).set("sales_tax_pct", "10")
        push()
        sell(item("packed", measured, "10", "950"))
        SettingsService(conn, owner).set("sales_tax_pct", "0")
        push()
        # Phase 8: bills, receipts, cheques, the manual ledger, transfers, cash closing, expenses, month lock
        till = master(conn, "account", {"name": "Till", "type": "Cash", "opening_balance": "1000",
                                        "opening_date": month})  # fmt: skip
        head = master(conn, "expense_head", {"name": "Power bills", "cost_group": "Fixed"})
        push()
        pbill = doc("purchase_bill", party_id=w.supplier, head_id=head, amount="5000", for_month="2026-11")
        edit(pbill, "purchase_bill", amount="5200")
        cancel(doc("purchase_bill", party_id=w.supplier, head_id=head, amount="70"))
        cash_in = doc("receipt", party_id=buyer, amount="1000", account_id=w.account)
        edit(cash_in, "receipt", amount="1200")
        cancel(doc("receipt", party_id=buyer, amount="30", account_id=till))

        def cheque_of(kind, who, no):
            return doc(kind, party_id=who, amount="2000", account_id=w.account, mode="Cheque", cheque_no=no,
                       cheque_date=month)  # fmt: skip

        def mark(of, state, **more):
            return doc("cheque_status", cheque_id=of, status=state, **more)

        got = cheque_of("receipt", buyer, "CH-1")
        mark(got, "Deposited")
        mark(got, "Cleared")
        mark(got, "Bounced", bounce_charge="50")
        undone = cheque_of("receipt", buyer, "CH-2")
        cancel(mark(undone, "Cleared"))
        mark(undone, "Cancelled")
        given = cheque_of("payment", w.supplier, "CH-3")
        mark(given, "Cleared")
        mark(cheque_of("payment", w.supplier, "CH-4"), "Bounced")
        doc("ledger_entry", party_id=buyer, side="debit", amount="15", entry_reason="old khata")
        cancel(doc("ledger_entry", party_id=buyer, side="credit", amount="9", entry_reason="typo"))
        transfer = doc("account_transfer", account_id=w.account, to_account_id=till, amount="300")
        edit(transfer, "account_transfer", amount="350")
        cancel(doc("account_transfer", account_id=till, to_account_id=w.account, amount="5"))
        doc("cash_closing", account_id=till, counted="900")
        cancel(doc("cash_closing", account_id=w.account, counted="1"))
        spent = doc("expense", head_id=head, amount="100", paid_from=till)
        edit(spent, "expense", amount="120")
        cancel(doc("expense", head_id=head, amount="75", party_id=w.supplier))
        doc("expense", head_id=head, amount="80", party_id=w.supplier)
        doc("month_lock", month="2026-01", locked=True, cost_per_meter="250")
        doc("month_lock", month="2026-01", locked=False)
        doc("month_lock", month="2026-02", locked=True)
        for closed in (True, False):
            SettingsService(conn, owner).set("opening_stock_closed", closed)
            push()
    return server.calls


def _local_checks(conn) -> str:
    out = []
    for table, columns in BOOKS.items():
        names = ["id", *columns.split()]
        rows = conn.execute(f"SELECT {', '.join(names)} FROM {table} ORDER BY id").fetchall()  # noqa: S608
        records = [
            {n: (bool(v) if n == "returnable" else str(v) if isinstance(v, Decimal) else v)
             for n, v in zip(names, row, strict=True)}
            for row in rows
        ]  # fmt: skip
        select = ", ".join(f"round(x.{n}::numeric, 6)" if n in _NUMERIC else f"x.{n}::text" for n in names)
        server = ", ".join(f"round(t.{n}, 6)" if n in _NUMERIC else f"t.{n}::text" for n in names)
        types = ", ".join(f"{n} text" for n in names)
        body = json.dumps(records, separators=(",", ":"))
        if "returnable" in names:
            types = types.replace("returnable text", "returnable boolean")
        out.append(
            f"    select count(*) into n from (select {select} from jsonb_to_recordset($j${body}$j$) x({types})\n"
            f"        except select {server} from public.{table} t) d;\n"
            f"    assert n = 0, '{table}: ' || n || ' line(s) of the app are missing or differ on the server';\n"
            f"    select count(*) into n from public.{table} t where t.created_by = '{OWNER_ID}';\n"
            f"    assert n = {len(records)}, '{table}: the server has ' || n || ' lines, the app {len(records)}';\n"
        )
    documents = [
        {"id": r[0], "status": r[1], "doc_no": r[2], "data": json.loads(r[3])}
        for r in conn.execute("SELECT id, status, doc_no, data FROM document ORDER BY id")
    ]
    body = json.dumps(documents, separators=(",", ":"))
    out.append(
        f"    for doc in select * from jsonb_to_recordset($j${body}$j$)\n"
        "               x(id uuid, status text, doc_no text, data jsonb) loop\n"
        "        select * into row_ from public.document where id = doc.id;\n"
        "        assert row_.status = doc.status and row_.doc_no = doc.doc_no, 'document ' || doc.doc_no;\n"
        "        for k in select key from jsonb_each(doc.data) where doc.status = 'active' loop\n"
        "            assert row_.data -> k is not distinct from doc.data -> k, doc.doc_no || ' ' || k || ': app '\n"
        "                || coalesce((doc.data -> k)::text, '-') || ' server ' || coalesce((row_.data -> k)::text, '-');\n"
        "        end loop;\n"
        "    end loop;\n"
    )
    return "".join(out)


def render() -> str:
    counter = iter(range(1, 1_000_000))

    def fixed_uuid() -> uuid.UUID:
        return uuid.uuid5(uuid.NAMESPACE_OID, f"parity-{next(counter)}")

    from stockflow.infrastructure.db.connection import connect
    from stockflow.infrastructure.db.migrations import migrate

    with tempfile.TemporaryDirectory() as folder, patch("uuid.uuid4", fixed_uuid):
        stamps = ("sync.outbox", "services.posting", "services.gatepass", "services.ops.service")  # fmt: skip
        patches = [patch(f"stockflow.{name}.utc_now", lambda: STAMP) for name in stamps]
        for p in patches:
            p.start()
        try:
            conn = connect(Path(folder) / "parity.sqlite3")
            migrate(conn, Path(folder) / "backups")
            calls = _scenario(conn)
            checks = _local_checks(conn)
            from stockflow.services.reconciliation import reconcile

            findings = sorted([x.rule, x.subject] for x in reconcile(conn))
            conn.close()
        finally:
            for p in patches:
                p.stop()
    sends = []
    for number, (rpc, payload) in enumerate(calls, 1):
        body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        sends.append(f"select pg_temp.send({number}, '{rpc}', $j${body}$j$);\n")
    first = next(p for rpc, p in calls if rpc == "sf_save_document")
    each: dict[str, dict] = {}
    for rpc, payload in calls:
        if rpc == "sf_save_document" and payload["action"] == "save":
            each.setdefault(payload["doc_type"], payload)
    return (
        _HEADER
        + "".join(sends)
        + _CHECKS.replace("--BOOKS--\n", checks).replace(
            "--FIRST--", json.dumps(first, separators=(",", ":"), sort_keys=True)
        )
        + _LOOMS.replace("--EACH--", json.dumps(list(each.values()), separators=(",", ":"), sort_keys=True))
        + _EACH_TYPE.replace("--FINDINGS--", json.dumps(findings))
        .replace("--EACH--", json.dumps(list(each.values()), separators=(",", ":"), sort_keys=True))
        .replace("--COUNT--", str(len(each)))
        + "rollback;\n"
    )


_HEADER = f"""-- GENERATED by tools/gen_parity_test.py. Do not edit. Rolled back.
-- The app's saves replayed on the server: same documents, same lines; then denied, duplicate and clashing cases.
begin;
insert into auth.users values ('{OWNER_ID}'), ('e0000000-0000-0000-0000-0000000000b1'),
                              ('e0000000-0000-0000-0000-0000000000d1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('{OWNER_ID}', 'P Owner', 'owner'),
    ('e0000000-0000-0000-0000-0000000000b1', 'P Manager', 'manager'),
    ('e0000000-0000-0000-0000-0000000000d1', 'P Viewer', 'viewer');

create function pg_temp.call(p_user text, p_rpc text, p_payload jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', p_user, true);
    set local role authenticated;
    execute format('select public.%I($1)', p_rpc) into r using p_payload;
    reset role;
    return r;
end $$;

create function pg_temp.send(p_step integer, p_rpc text, p_payload jsonb) returns void language plpgsql as $$
declare
    r jsonb := pg_temp.call('{OWNER_ID}', p_rpc, p_payload);
begin
    assert r ->> 'status' = 'applied', 'step ' || p_step || ' ' || p_rpc || ' '
        || coalesce(p_payload ->> 'doc_type', '') || ': ' || r::text;
end $$;

"""

_CHECKS = f"""
do $$
declare
    n    bigint;
    doc  record;
    row_ public.document;
    k    text;
    r    jsonb;
    p    jsonb := $j$--FIRST--$j$;
    line jsonb;
    fresh jsonb;
begin
--BOOKS--
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied', 'duplicate: ' || r;
    r := pg_temp.call('e0000000-0000-0000-0000-0000000000d1', 'sf_save_document',
                      p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', 'viewer: ' || r;
    r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'action', 'cancel', 'base_version',
        (select version from public.document where id = (p ->> 'id')::uuid), 'reason', 'no'));
    assert r ->> 'status' = 'rejected', 'manager cancel: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'base_version', 99, 'reason', 'stale'));
    assert r ->> 'status' = 'conflict' and r ->> 'reason' like 'changed by % at %', 'stale: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'base_version',
        (select version from public.document where id = (p ->> 'id')::uuid), 'reason', 'lot is in use'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%used by%', 'dependants: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'post_id', gen_random_uuid(), 'doc_no', 'BE-9999'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'lot_no%', 'used lot: ' || r;

    -- P6R-09: our own yarn needs a rate; a payload saved by version 2 (one weight) is billed at that weight
    line := (p #> '{{data,lines,0}}') - 'bill_lbs' - 'weighed_lbs'
        || jsonb_build_object('id', gen_random_uuid(), 'lot_no', 'V2-1', 'total_lbs', '492');
    fresh := jsonb_set(p, '{{data,lines}}', jsonb_build_array(line)) #- '{{data,paid_now}}'
        #- '{{data,gatepass_no}}' || jsonb_build_object('doc_no', 'BE-9001');
    fresh := jsonb_set(fresh, '{{data,gatepass_no}}', '"GP-IN-9001"') || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'id', gen_random_uuid(), 'post_id', gen_random_uuid());
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(fresh, '{{data,lines,0,rate_per_10}}', '"0"'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'rate_per_10%', 'own yarn without a rate: ' || r;
    -- P6R-10: no claim without a short weight; a client cannot send a debit note of its own
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(jsonb_set(fresh, '{{data,claim_supplier}}', 'true'),
        '{{data,lines,0,total_lbs}}', '"500"') || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'claim_supplier%', 'claim with no short: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', fresh || jsonb_build_object('client_doc_id',
        gen_random_uuid(), 'doc_type', 'debit_note', 'doc_no', 'DN-999'));
    assert r ->> 'status' = 'rejected', 'a debit note of its own: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document',
                      fresh || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'applied', 'version 2 payload: ' || r;
    select data into line from public.document where id = (fresh ->> 'id')::uuid;
    assert line ->> 'bill_total' = '147600' and line #>> '{{lines,0,bill_lbs}}' = '492', 'version 2 bill: ' || line;
    assert (select value ? 'cost_per_lb' from public.app_setting where key = 'cost_fields'), 'lot cost is hidden';

    perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-0000000000d1', true);
    set local role authenticated;
    assert (select count(*) from public.sf_pull_documents(0) x where x ->> 'doc_type' = 'bora_entry') > 0,
        'a viewer reads operations';
    assert not exists (select 1 from public.sf_pull_documents(0) x where x ->> 'doc_type' = 'payment'),
        'a viewer reads no payments';
    reset role;
end $$;
"""


# P6R-13: the server itself refuses one beam too many and a double-beam entry that does not say which beam
_LOOMS = f"""
do $$
declare
    p     jsonb;
    r     jsonb;
    two   uuid := (select id from public.loom where loom_no = 'L-08');
    one   uuid := (select id from public.loom where loom_no = 'L-09');
    spare uuid := (select id from private.beam where beam_no = 'BM-0202' and status = 'Ready');
    v_case record;
begin
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'beam_loading';
    for v_case in select * from (values (one, 'already has a beam'), (two, 'already has two beams')) x(loom, said) loop
        r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(jsonb_set(jsonb_set(p,
            '{{data,loom_id}}', to_jsonb(v_case.loom)), '{{data,beam_id}}', to_jsonb(spare)),
            '{{data,date}}', '"2026-12-27"') || jsonb_build_object('client_doc_id', gen_random_uuid(),
            'id', gen_random_uuid(), 'post_id', gen_random_uuid(), 'doc_no', 'BL-9001'));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%' || v_case.said || '%', v_case.said || ': ' || r;
    end loop;
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'production';
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(p #- '{{data,beam_id}}', '{{data,loom_id}}',
        to_jsonb(two)) || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid(),
        'post_id', gen_random_uuid(), 'doc_no', 'PR-9001'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%two beams%', 'no beam named: ' || r;
    -- P6R-16: BM-0201 has cloth woven and not doffed
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'beam_finish';
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(jsonb_set(p, '{{data}}', jsonb_build_object(
        'date', '2026-12-27', 'load_id', (select l.id from private.beam_load l join private.beam b on b.id = l.beam_id
            where b.beam_no = 'BM-0201'))), '{{data,date}}', '"2026-12-27"') || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'id', gen_random_uuid(), 'post_id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%last than%', 'undoffed cloth: ' || r;
    -- P6R-15 (CC-16): only the Owner saves more than the beam's cloth left
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'doffing';
    r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document', jsonb_set(jsonb_set(
        jsonb_set(p #- '{{data,beam_id}}' #- '{{data,prev_beam_id}}', '{{data,loom_id}}',
            (select to_jsonb(id) from public.loom where loom_no = 'L-09')), '{{data,meters}}', '"1"'),
        '{{data,date}}', '"2026-12-27"') || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'post_id', gen_random_uuid(), 'doc_no', 'TH-9001'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%only the Owner%', 'manager over length: ' || r;
    -- OP-13 (CC-21): a stop needs a time and a listed reason
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'loom_state';
    for v_case in select * from (values ('{{data,time}}', '"25:00"', 'time%'),
                  ('{{data,stop_reason}}', 'null', 'stop_reason%'), ('{{data,stop_reason}}', '"Lunch"', 'stop_reason%'))
                  x(path, value, said) loop
        r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(p, v_case.path::text[], v_case.value::jsonb)
            || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid(),
            'post_id', gen_random_uuid(), 'doc_no', 'LS-9001'));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like v_case.said, v_case.said || ': ' || r;
    end loop;
    assert private.doc_menu('loom_state') = 'operations.loom_status', 'the Loom Status permission';
end $$;
"""


# every document type: a resend changes nothing, a viewer may not add it
_EACH_TYPE = f"""
create function pg_temp.same_findings(app jsonb) returns void language plpgsql as $$
declare
    c record;
    found jsonb;
    bad text := '';
    got jsonb := '[]';
begin
    for c in select key, fn from private.integrity_check order by position loop
        execute format('select private.%I()', c.fn) into found;
        got := got || coalesce((select jsonb_agg(jsonb_build_array(f ->> 'rule', f ->> 'subject'))
                                  from jsonb_array_elements(found) f), '[]');
    end loop;
    select string_agg(x.line, E'\\n') into bad from (
        select 'server only ' || v::text as line from jsonb_array_elements(got) v where not app @> jsonb_build_array(v)
        union all
        select 'app only ' || v::text from jsonb_array_elements(app) v where not got @> jsonb_build_array(v)) x;
    assert bad is null, bad;
end $$;
do $$
declare
    p    jsonb;
    r    jsonb;
    seen integer := 0;
begin
    for p in select value from jsonb_array_elements($j$--EACH--$j$) loop
        r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p);
        assert r ->> 'status' = 'duplicate', (p ->> 'doc_type') || ' duplicate: ' || r;
        r := pg_temp.call('e0000000-0000-0000-0000-0000000000d1', 'sf_save_document',
                          p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', (p ->> 'doc_type') || ' viewer: ' || r;
        seen := seen + 1;
    end loop;
    assert seen = --COUNT--, 'every type was checked';
    -- PY-07, 13, 24, 27: a Manager makes, cancels and receives no pay
    update public.role_flag set view_salaries = false where role = 'manager';  -- an earlier script leaves it on
    for p in select value from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' in
             ('earning_adjustment', 'advance', 'salary_sheet', 'contract_sheet', 'pay_worker', 'final_settlement') loop
        r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document',
                          p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
        assert r ->> 'status' = 'rejected', (p ->> 'doc_type') || ' manager add: ' || r;
        r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document', p || jsonb_build_object(
            'client_doc_id', gen_random_uuid(), 'action', 'cancel', 'reason', 'no', 'base_version',
            (select version from public.document where id = (p ->> 'id')::uuid)));
        assert r ->> 'status' = 'rejected', (p ->> 'doc_type') || ' manager cancel: ' || r;
    end loop;
    perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    assert not exists (select 1 from public.sf_pull_worker_lines(0)), 'a manager received the worker ledger';
    assert not exists (select 1 from public.sf_pull_employee_pays(0)), 'a manager received pay';
    assert not exists (select 1 from public.sf_pull_rate_cards(0)), 'a manager received rates';
    assert not exists (select 1 from public.sf_pull_documents(0) t where t ->> 'doc_type' in
        ('salary_sheet', 'contract_sheet', 'pay_worker', 'advance', 'final_settlement', 'earning_adjustment')),
        'a manager received a pay entry';
    reset role;
    -- PY-01: pay is in a table no role reads directly
    assert not has_table_privilege('authenticated', 'public.employee_pay', 'insert')
       and not has_column_privilege('authenticated', 'public.employee', 'id', 'insert'), 'pay is written by RPC only';
    assert not exists (select 1 from information_schema.columns
                       where table_name = 'employee' and column_name = 'rate'), 'pay is kept apart';
    -- PC-05, PC-09: the server refuses to cancel cloth that has moved on
    for p in select value from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' in
             ('process_issue', 'process_receipt') loop
        continue when not exists (select 1 from public.document d where d.id = (p ->> 'id')::uuid
                                  and d.status = 'posted');
        r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object(
            'client_doc_id', gen_random_uuid(), 'action', 'cancel', 'reason', 'no', 'base_version',
            (select version from public.document where id = (p ->> 'id')::uuid)));
        assert r ->> 'status' = 'rejected', (p ->> 'doc_type') || ' used cloth cancelled: ' || r;
        exit;
    end loop;
    -- IV-15, IV-16: adjustments and opening stock are the Owner's, also by RPC; a closed opening takes nothing
    for p in select value from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'stock_adjustment'
             or value ->> 'doc_type' like 'opening%' loop
        r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document',
                          p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
        assert r ->> 'status' = 'rejected', (p ->> 'doc_type') || ' manager: ' || r;
    end loop;
    update public.app_setting set value = 'true' where key = 'opening_stock_closed';
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'opening_waste';
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'doc_no', 'OPN-901'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%closed%', 'opening after close: ' || r;
    update public.app_setting set value = 'false' where key = 'opening_stock_closed';
    -- P7-07, P7-29: cloth that left stays sold; only the Owner takes a Left Gate tick back
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'gate_left';
    r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'action', 'cancel', 'reason', 'no', 'base_version',
        (select version from public.document where id = (p ->> 'id')::uuid)));
    assert r ->> 'status' = 'rejected', 'manager took back a Left Gate: ' || r;
    for p in select to_jsonb(s) from public.document s where s.doc_type = 'sales_invoice' and s.status = 'active'
             and exists (select 1 from public.stock_movement m where m.sale_id = s.id and m.source_type = 'dispatch')
             limit 1 loop
        r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_build_object('client_doc_id', gen_random_uuid(),
            'post_id', gen_random_uuid(), 'id', p ->> 'id', 'doc_type', 'sales_invoice', 'action', 'cancel',
            'reason', 'no', 'base_version', p -> 'version', 'doc_no', p ->> 'doc_no', 'data', '{{}}'::jsonb));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%GP-%', 'dispatched sale cancelled: ' || r;
    end loop;
    -- P8-03, P8-23, P8-59: a Manager adds no bill or ledger line, and a locked month takes no entry
    for p in select distinct on (value ->> 'doc_type') value from jsonb_array_elements($j$--EACH--$j$)
             where value ->> 'doc_type' in ('purchase_bill', 'ledger_entry', 'account_transfer', 'cash_closing',
                                            'month_lock') loop
        r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document',
                          p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
        assert r ->> 'status' = 'rejected', (p ->> 'doc_type') || ' manager add: ' || r;
    end loop;
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'expense' limit 1;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'post_id', gen_random_uuid(), 'doc_no', 'EX-LOCKED',
        'data', (p -> 'data') || '{{"date": "2026-02-10"}}'::jsonb));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' ilike '%locked%', 'locked month: ' || r;
    -- PC-10: In-house Packing off is refused by the RPC too
    update public.feature_switch set enabled = false where key = 'in_house_packing';
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'inhouse_packing';
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'doc_no', 'PK-9001'));
    assert r ->> 'status' = 'rejected', 'packed with the switch off: ' || r;
    update public.feature_switch set enabled = true where key = 'in_house_packing';
    -- PC-17, IV-20: the server's Integrity Check finds what the app's finds, and nothing else
    perform pg_temp.same_findings($j$--FINDINGS--$j$);
    -- P6R-12: a type that makes no claim or payment cannot slip one in
    select value into p from jsonb_array_elements($j$--EACH--$j$) where value ->> 'doc_type' = 'job_order';
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', jsonb_set(jsonb_set(p, '{{data,claim_amount}}', '"5"'),
        '{{data,paid_now}}', '"5"') || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'post_id', gen_random_uuid(), 'doc_no', 'JW-9001'));
    assert r ->> 'status' = 'applied', 'injected claim: ' || r;
    assert not exists (select 1 from public.document c join public.document d on d.id = c.parent_id
                       where d.doc_no = 'JW-9001'), 'no debit note or payment is made';
    assert not (select data ?| array['claim_amount', 'paid_now'] from public.document where doc_no = 'JW-9001'),
        'claim and payment are dropped';
    assert (select value ? 'claim_expected' from public.app_setting where key = 'cost_fields'), 'claim is hidden';
end $$;
"""


if __name__ == "__main__":
    TARGET.write_text(render())
    print(f"wrote {TARGET.relative_to(ROOT)}")
