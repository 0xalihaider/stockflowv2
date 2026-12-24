"""Acceptance tests of Phase PC, processing (ROADMAP PC-01 to PC-16). The server halves are in zz_parity_test.sql;
PC-17's checks are each broken and flagged in test_integrity.py."""

from datetime import date

import pytest
from ops_support import OWNER, World, master, party
from payroll_support import D
from test_accept_op import on, refused_to_manager, totals
from test_operation_pages import add_line, page_of, put, window  # noqa: F401

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services.ops import NeedsConfirmation, processor_stock, service

PRINTING, PACKING = "5f000008-0000-4000-8000-000000000001", "5f000008-0000-4000-8000-000000000002"
DAY = date(2026, 12, 15)


class Mill(World):
    def __init__(self, conn):
        super().__init__(conn)
        self.chain_to_loom()
        self.printer = party(conn, "Example Printers", "Printer", credit_days=30)
        self.packer = party(conn, "Example Packers", "Packer")
        self.spec = master(conn, "packing_spec", {"name": "Suit", "piece_length_m": "2.5", "pieces_per_pack": "5",
                                                  "packs_per_carton": "10"})  # fmt: skip
        self.than = self.doff("500")

    def doff(self, meters):
        return self.save("doffing", {"date": date(2026, 12, 11), "loom_id": self.loom, "meters": meters, "grade": "A",
                                     "weight_kg": "25"})  # fmt: skip

    def than_id(self, doc):
        return doc  # a than is its doffing entry

    def valued(self):
        """A 500 m than with a known cost (Rs 100 per meter); a woven one has none before the Cost Sheet."""
        piece = {"than_no": "OP-1", "meters": "500", "grade": "A", "cost_per_m": "100"}
        doc = self.save("opening_than", {"date": date(2026, 12, 11), "quality_id": self.quality, "pieces": [piece]})
        return self.data(doc)["pieces"][0]["id"]

    def send(self, *items, process=PRINTING, to=None, **more):
        data = {"date": DAY, "process_type_id": process, "party_id": to or self.printer, "rate": "30",
                "lines": [{"item_id": i} for i in items]}  # fmt: skip
        return self.save("process_issue", data | more)

    def receive(self, issue, **more):
        return self.save("process_receipt", {"date": DAY, "issue_id": issue} | more)

    def data(self, doc):
        return self.svc.get(doc)["data"]

    def pack(self, *items, **more):
        data = {"date": DAY, "piece_length_m": "2.5", "lines": [{"item_id": i} for i in items]}
        return self.save("inhouse_packing", data | more)


@pytest.fixture
def m(conn):
    mill = Mill(conn)
    on(conn, "processing")
    on(conn, "in_house_packing")
    return mill


def the_two_receipts(m, issue):
    first = m.receive(issue, good="300")
    second = m.receive(issue, good="174", rejected="6", close=True)
    return first, second


def test_pc01_the_switch_is_locked_while_cloth_is_out_and_lots_link_back(m):
    than = m.than_id(m.than)
    issue = m.send(than)
    with pytest.raises(ValidationError):
        on(m.conn, "processing", False)
    lot = m.data(m.receive(issue, good="500", close=True))["lots"][0]
    assert lot["lot_no"].startswith("PL-") and [x["than_id"] for x in lot["sources"]] == [than]


def test_pc03_grey_to_a_printer_and_the_printed_lot_to_a_packer_cc30(m):
    than = m.than_id(m.than)
    issue = m.send(than)
    assert (m.stock("grey_cloth", than_id=than), m.stock("at_processor", than_id=than)) == (0, 500)
    assert m.svc.get(issue)["doc_no"].startswith("PI-")
    lot = m.data(m.receive(issue, good="500", close=True))["lots"][0]["id"]
    m.send(lot, process=PACKING, to=m.packer)
    assert m.stock("printed", printed_lot_id=lot) == 0
    m.send(m.than_id(m.doff("200")), process=PACKING, to=m.packer)  # grey straight to packing


def client_than(m, processing_allowed):
    order = m.save("job_order", {"date": date(2026, 12, 1), "party_id": m.client, "quality_id": m.quality,
                                 "meters": "1000", "rate": "1", "processing_allowed": processing_allowed})  # fmt: skip
    m.save("client_beams", {"date": date(2026, 12, 12), "party_id": m.client, "quality_id": m.quality,
                            "order_id": order, "beams_in": [{"beam_no": "CB-1", "length": "900"}]})  # fmt: skip
    ten = master(m.conn, "loom", {"loom_no": "L-10", "loom_type": "Normal Power Loom", "width_in": "72",
                                  "rpm": "140"})  # fmt: skip
    m.save("beam_loading", {"date": date(2026, 12, 12), "loom_id": ten, "beam_id": m.beam("CB-1")})
    return m.than_id(m.save("doffing", {"date": date(2026, 12, 13), "loom_id": ten, "meters": "30", "grade": "A",
                                        "weight_kg": "6"}))  # fmt: skip


@pytest.mark.parametrize("allowed", [True, False])
def test_pc03_client_cloth_only_if_its_order_allows_processing_cc35(m, allowed):
    than = client_than(m, allowed)
    if allowed:
        m.send(than)
    else:
        with pytest.raises(ValidationError, match="does not allow processing"):
            m.send(than)


def test_pc03_more_than_the_stock_and_a_failed_save_leave_nothing(m, monkeypatch):
    than, before = m.than_id(m.than), totals(m.conn)
    with pytest.raises(ValidationError):
        m.save("process_issue", {"date": DAY, "process_type_id": PRINTING, "party_id": m.printer,
                                 "lines": [{"item_id": than, "meters": "501"}]})  # fmt: skip

    def boom(*a, **k):
        raise RuntimeError("power cut")

    monkeypatch.setattr(service, "audit", boom)
    with pytest.raises(RuntimeError):
        m.send(than)
    assert totals(m.conn) == before


def test_pc04_pick_print_and_hide_the_cost(qtbot, conn, m, tmp_path):
    page = page_of(window(qtbot, conn), "processing.process_issue")
    put(page, date=DAY, process_type_id=PRINTING, party_id=m.printer, rate="30")
    add_line(page.grid, item_id=m.than_id(m.than))
    page.save()
    [(doc,)] = conn.execute("SELECT id FROM document WHERE doc_type='process_issue'").fetchall()
    page.load(doc)
    page.print_challan(to_pdf=tmp_path / "c.pdf")
    assert (tmp_path / "c.pdf").read_bytes().startswith(b"%PDF")
    theirs = page_of(window(qtbot, conn, Session.builtin("manager", "m1")), "processing.process_issue")
    theirs.load(doc)
    assert page.summary_shown("cost_sent") and not theirs.summary_shown("cost_sent")


def test_pc05_cancel_nets_and_receipts_block_it(m):
    than, before = m.than_id(m.than), totals(m.conn)
    issue = m.send(than)
    receipt = m.receive(issue, good="100")
    number = m.svc.get(receipt)["doc_no"]
    with pytest.raises(ValidationError, match=number):
        m.svc.cancel(issue, "wrong")
    m.svc.cancel(receipt, "wrong")
    refused_to_manager(m.conn, issue)
    m.svc.cancel(issue, "wrong")
    assert totals(m.conn) == before


def test_pc07_two_receipts_close_with_loss_and_bill_cc23(m):
    issue = m.send(m.valued())
    first, second = the_two_receipts(m, issue)
    out = m.data(second)
    assert (D(out["loss"]), D(out["bill"])) == (20, 14400)
    assert [x["lot_no"].endswith("-B") for x in out["lots"]] == [False, True]
    assert D(out["cost_per_meter"]) > 100 and D(out["cost_per_unit"]) == D(out["cost_per_meter"])


def test_pc07_unprinted_cloth_goes_back_to_grey_cc27(m):
    than = m.than_id(m.than)
    m.receive(m.send(than), returned="50")
    assert m.stock("grey_cloth", than_id=than) == 50


def test_pc07_a_little_over_warns_cc25(m):
    issue = m.send(m.than_id(m.than))
    with pytest.raises(NeedsConfirmation, match="more than is still"):
        m.svc.save("process_receipt", {"date": DAY, "issue_id": issue, "good": "510"})


def test_pc07_a_lot_over_waits_for_the_owner_cc25(m):
    from dataclasses import replace

    from stockflow.domain.permissions import Permissions
    from stockflow.services.ops import DocumentService

    issue = m.send(m.than_id(m.than))
    base = Session.builtin("manager", "m1")
    grants = base.permissions.grants | {("processing.process_receipt", "add")}
    boss = replace(base, permissions=Permissions(grants, base.permissions.flags))
    doc = DocumentService(m.conn, boss).save(
        "process_receipt", {"date": DAY, "issue_id": issue, "good": "525"}, accept_warnings=True
    )
    assert m.conn.execute("SELECT status FROM document WHERE id=?", (doc,)).fetchone()[0] == "pending"


def test_pc08_the_page_totals_the_four_buckets_and_closes(qtbot, conn, m):
    issue = m.send(m.than_id(m.than))
    page = page_of(window(qtbot, conn), "processing.process_receipt")
    put(page, date=DAY, issue_id=issue, good="400", rejected="10", returned="5", fents="3", close=True)
    preview, _ = page.service.preview("process_receipt", page.data())
    assert (D(preview["received_total"]), D(preview["loss"])) == (418, 82)
    page.save()
    [(state,)] = conn.execute("SELECT sync_state FROM document WHERE doc_type='process_receipt'").fetchall()
    assert state == "pending", page.message.text()


def test_pc09_cancel_nets_and_a_used_lot_blocks_it(m):
    issue = m.send(m.than_id(m.than))
    before = totals(m.conn)
    receipt = m.receive(issue, good="480", close=True)
    packed = m.pack(m.data(receipt)["lots"][0]["id"], pieces="192")
    with pytest.raises(ValidationError, match=m.svc.get(packed)["doc_no"]):
        m.svc.cancel(receipt, "wrong")
    m.svc.cancel(packed, "wrong")
    m.svc.cancel(receipt, "wrong")
    assert totals(m.conn) == before


def packer(m):
    worker = master(m.conn, "employee", {"name": "Bilal", "job": "Helper", "pay_type": "Contract",
                                         "contract_basis": "piece"})  # fmt: skip
    master(m.conn, "rate_card", {"job": "Helper", "basis": "piece", "rate": "15", "effective_from": date(2026, 1, 1)})
    return worker


def owed(m, worker):
    rows = m.conn.execute("SELECT amount FROM worker_line_live WHERE employee_id=?", (worker,))
    return sum((D(r[0]) for r in rows), D(0))


def test_pc10_pieces_fents_loss_and_the_packer_cc33_cc36_cc63(m):
    than, bilal = m.than_id(m.doff("200")), packer(m)
    out = m.data(m.pack(than, pieces="78", fents="4", packers=[{"employee_id": bilal, "pieces": "78"}]))
    assert (D(out["loss"]), [x["lot_no"][:3] for x in out["lots"]]) == (1, ["PK-", "PK-"])
    assert owed(m, bilal) == 1170
    on(m.conn, "in_house_packing", False)
    other = m.than_id(m.than)
    with pytest.raises(ValidationError):
        m.pack(other, pieces="200")


def test_pc11_pack_and_cancel_from_the_page(qtbot, conn, m):
    bilal = packer(m)
    than = m.than_id(m.doff("200"))
    page = page_of(window(qtbot, conn), "processing.inhouse_packing")
    put(page, date=DAY, piece_length_m="2.5", pieces="80")
    add_line(page.grid, item_id=than)
    add_line(page.packers, employee_id=bilal, pieces="80")
    page.save()
    [(doc,)] = conn.execute("SELECT id FROM document WHERE doc_type='inhouse_packing'").fetchall()
    assert owed(m, bilal) == 1200, page.message.text()
    m.svc.cancel(doc, "miscounted")
    assert owed(m, bilal) == 0 and m.stock("grey_cloth", than_id=than) == 200


def unpack(m, lot, units, **more):
    return m.save("unpack", {"date": DAY, "lot_id": lot, "units": units, "unpack_reason": "Wrong fold"} | more)


def test_pc12_unpack_returns_meters_and_repack_keeps_them_cc34(m):
    than = m.valued()
    packed = m.data(m.pack(than, pieces="200"))
    lot = packed["lots"][0]["id"]
    out = m.data(unpack(m, lot, "10"))
    assert (D(out["meters"]), m.stock("grey_cloth", than_id=than)) == (25, 25)
    assert D(packed["cost_per_meter"]) == 100
    again = m.data(unpack(m, lot, "20", repack=True, piece_length_m="5", pieces="10"))
    assert (D(again["meters"]), D(again["loss"])) == (50, 0)
    assert D(again["cost_per_meter"]) == D(out["cost_per_meter"]) == D(packed["cost_per_meter"])
    with pytest.raises(ValidationError, match="unpack_reason"):
        m.save("unpack", {"date": DAY, "lot_id": lot, "units": "1"})


def test_pc12_a_misprinted_lot_is_opened_to_be_printed_again_cc26(m):
    printed = m.data(m.receive(m.send(m.than_id(m.than)), good="500", close=True))["lots"][0]["id"]
    packed = m.data(m.pack(printed, pieces="200"))["lots"][0]["id"]
    again = m.data(unpack(m, packed, "200"))["lots"][0]
    assert again["kind"] == "printed"
    m.send(again["id"], process=PACKING, to=m.packer)


def test_pc13_unpack_and_cancel_from_the_page(qtbot, conn, m):
    than = m.than_id(m.doff("200"))
    lot = m.data(m.pack(than, pieces="80"))["lots"][0]["id"]
    page = page_of(window(qtbot, conn), "processing.unpack")
    put(page, date=DAY, lot_id=lot, units="10", unpack_reason="Wrong fold")
    page.save()
    [(doc,)] = conn.execute("SELECT id FROM document WHERE doc_type='unpack'").fetchall()
    assert m.stock("packed", packed_lot_id=lot) == 70, page.message.text()
    m.svc.cancel(doc, "not opened")
    assert m.stock("packed", packed_lot_id=lot) == 80


def test_pc14_the_reconciliation_balances_and_flags_old_issues_cc28(qtbot, conn, m):
    issue = m.send(m.than_id(m.than))
    the_two_receipts(m, issue)
    old = m.send(m.than_id(m.doff("200")), date=DAY)
    rows = {r["id"]: r for r in processor_stock.rows(conn, OWNER, open_only=False, today=date(2027, 2, 1))}
    one = rows[issue]
    assert (one["sent"], one["good_m"], one["rejected_m"], one["returned"], one["loss"], one["still"]) == (
        500, 474, 6, 0, 20, 0)  # fmt: skip
    assert rows[old]["overdue"] and rows[old]["still"] == 200
    sheet = processor_stock.statement(conn, OWNER, m.printer, today=date(2027, 2, 1))
    assert (sheet["totals"]["sent"], sheet["totals"]["still"]) == (200, 200)


def test_pc15_the_page_lists_and_opens(qtbot, conn, m, tmp_path, monkeypatch):
    from stockflow.ui.pages import processor_stock as page_module

    m.send(m.than_id(m.than))
    page = page_of(window(qtbot, conn), "processing.processor_stock")
    assert page.model.rowCount() == 1 and page.model.row(0)["party_name"] == "Example Printers"
    opened = []
    monkeypatch.setattr(page_module, "show_detail", lambda *a, **k: opened.append(a))
    page.table.doubleClicked.emit(page.model.index(0, 0))
    assert opened


def test_pc16_a_carton_is_fifty_pieces_and_stock_locks_the_switch(m):
    on(m.conn, "multi_unit_packed")
    than = m.than_id(m.doff("250"))
    out = m.data(m.pack(than, pieces="100", packing_spec_id=m.spec, output_unit="carton"))
    lot = out["lots"][0]
    assert (D(out["pieces_per_unit"]), lot["unit"], D(lot["quantity"])) == (50, "carton", 2)
    with pytest.raises(ValidationError):
        on(m.conn, "multi_unit_packed", False)


def payable(m):
    rows = m.conn.execute("SELECT debit, credit FROM ledger_line_live WHERE party_id=?", (m.printer,))
    return sum((D(r["credit"]) - D(r["debit"]) for r in rows), D(0))


def test_pc07_a_loss_above_the_allowance_is_flagged_and_claimed_cc24(m):
    issue = m.send(m.valued())
    data = {"date": DAY, "issue_id": issue, "good": "400", "close": True, "claim_loss": True}
    with pytest.raises(NeedsConfirmation, match="loss is"):
        m.svc.save("process_receipt", data)
    out = m.data(m.save("process_receipt", data))
    # 100 m lost, 6% of 500 allowed, so 70 m at Rs 100 is claimed off the bill of 400 x 30
    assert (D(out["claim_amount"]), D(out["bill"]), payable(m)) == (7000, 12000, 5000)


def test_pc07_a_bill_per_issue_waits_for_close_and_a_different_bill_warns_cc29(m):
    from ops_support import OWNER

    from stockflow.services.settings_service import SettingsService

    SettingsService(m.conn, OWNER).set("processing_bill_per", "issue")
    issue = m.send(m.than_id(m.than))
    first = m.receive(issue, good="200")
    assert payable(m) == 0 and D(m.data(first)["bill"]) == 0
    data = {"date": DAY, "issue_id": issue, "good": "300", "close": True, "bill": "16000"}
    with pytest.raises(NeedsConfirmation, match="differs"):
        m.svc.save("process_receipt", data)
    m.save("process_receipt", data)
    assert payable(m) == 16000
