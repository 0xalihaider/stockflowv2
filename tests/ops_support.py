"""Shared set-up for the Phase 5 document tests: masters, and a yarn -> beam -> loom chain (PRD Part 13)."""

from datetime import date
from decimal import Decimal

from stockflow.domain.session import Session
from stockflow.services import books, masters
from stockflow.services.feature_service import apply_server_row
from stockflow.services.masters import MasterService
from stockflow.services.ops import DocumentService
from stockflow.services.party_service import PartyService

OWNER = Session.builtin("owner", "u1")
D = Decimal


def legacy_gatepasses(conn, on=True, version=2):
    """The v2 operations gatepasses (P6R-08), as if the switch arrived from another PC."""
    apply_server_row(conn, {"key": "legacy_gatepasses", "enabled": on, "version": version})


def legacy_waste_sale(conn, on=True, version=2):
    apply_server_row(conn, {"key": "legacy_waste_sale", "enabled": on, "version": version})


def master(conn, entity, data):
    return MasterService(conn, OWNER, masters.MASTERS[entity]).create(data)


def party(conn, name, role, **extra):
    data = {"party_name": name, "party_type": "Company", "roles": [role], **extra}
    return PartyService(conn, OWNER).create(data)


class World:
    """Masters only; the chain methods post documents."""

    def __init__(self, conn, session=OWNER):
        self.conn = conn
        self.svc = DocumentService(conn, session)
        self.supplier = party(conn, "Example Cotton Mills", "Supplier", credit_days=30)
        self.sizer = party(conn, "Example Sizing", "Sizing Unit", credit_days=15)
        self.client = party(conn, "Example Client", "Job Work Client")
        self.quality = master(conn, "quality", {
            "tana_count": "30", "tana_yarn_type": "Cotton", "bana_count": "30", "bana_yarn_type": "Cotton",
            "epi": "76", "ppi": "68", "width_in": "63", "weave": "Plain"})  # fmt: skip
        self.loom = master(conn, "loom", {
            "loom_no": "L-07", "loom_type": "Normal Power Loom", "width_in": "72", "rpm": "140"})  # fmt: skip
        self.weaver = master(conn, "employee", {"name": "Akram", "job": "Weaver", "pay_type": "Contract"})
        # PY-05: a contract weaver's than cannot be doffed without a rate
        master(conn, "rate_card", {"job": "Weaver", "basis": "meter", "rate": "0.12",
                                   "effective_from": date(2026, 1, 1)})  # fmt: skip
        self.account = master(conn, "account", {"name": "Meezan", "type": "Bank", "opening_balance": "550000",
                                                "opening_date": date(2026, 12, 1)})  # fmt: skip

    def save(self, kind, data, **kw):
        kw.setdefault("accept_warnings", True)
        return self.svc.save(kind, data, **kw)

    def bora(self, **over):
        data = {"date": date(2026, 12, 1), "party_id": self.supplier, "owner": "own", "credit_days": 30,
                "lines": [self.line("T-031", "Tana"), self.line("B-032", "Bana")]} | over  # fmt: skip
        return self.save("bora_entry", data)

    def line(self, lot_no, use, bags="5", rate="3000", count="30"):
        return {"yarn_type": "Cotton", "count": count, "use": use, "lot_no": lot_no, "bags": bags,
                "lbs_per_bag": "100", "rate_per_10": rate}  # fmt: skip

    def lot(self, lot_no):
        return self.conn.execute("SELECT id FROM yarn_lot WHERE lot_no=?", (lot_no,)).fetchone()[0]

    def stock(self, place, **keys):
        return books.stock_balance(self.conn, place, **keys)

    def sizing_input(self, **over):
        data = {"date": date(2026, 12, 3), "party_id": self.sizer, "lot_id": self.lot("T-031"), "bags": "5",
                "weight": "500", "quality_id": self.quality, "beam_length": "1080", "beams": "2",
                "rate": "20000", "rate_basis": "beam"} | over  # fmt: skip
        return self.save("sizing_input", data)

    def sizing_output(self, input_id, **over):
        beams = [{"beam_no": f"BM-010{n}", "ends": "4788", "length": "1080", "weight": "248"} for n in (1, 2)]
        data = {"date": date(2026, 12, 8), "input_id": input_id, "beams_in": beams, "returned": "38",
                "close": True, "bill": "40000"} | over  # fmt: skip
        return self.save("sizing_output", data)

    def beam(self, beam_no):
        return self.conn.execute("SELECT id FROM beam WHERE beam_no=?", (beam_no,)).fetchone()[0]

    def chain_to_loom(self):
        self.bora()
        so = self.sizing_output(self.sizing_input())
        load = self.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": self.loom,
                                          "beam_id": self.beam("BM-0101")})  # fmt: skip
        return so, load

    def production(self, accept_warnings=True, **over):
        lot = over["bana_lot_id"] if "bana_lot_id" in over else self.lot("B-032")
        data = {"date": date(2026, 12, 10), "shift": "Morning", "loom_id": self.loom, "meters": "30",
                "bana_lot_id": lot, "bana_lbs": "6", "stop_min": "60",
                "stop_reason": "Power cut", "weaver_id": self.weaver} | over  # fmt: skip
        return self.save("production", data, accept_warnings=accept_warnings)
