"""The Part 15 golden scenario (P13-01): one lot from purchase to payment, as fixtures on a fresh database.

Numbers printed in the PRD (BE-0045, BM-0101 ...) come from the client's running series. On a fresh database the
series start at 1, so the tests assert values and links, never document numbers. Beam numbers are typed.
"""

from datetime import date

from ops_support import D, World, master, party

from stockflow.services import books

PRINTING = "5f000008-0000-4000-8000-000000000001"


class Golden(World):
    def __init__(self, conn):
        super().__init__(conn)
        self.printer = party(conn, "Example Printers", "Printer", credit_days=30)
        self.buyer = party(conn, "Example Textiles", "Buyer", credit_days=30, credit_limit="500000")
        self.akram = self.weaver
        self.nadeem = master(conn, "employee", {"name": "Nadeem", "job": "Weaver", "pay_type": "Contract"})
        self.bilal = master(conn, "employee", {"name": "Bilal", "job": "Packer", "pay_type": "Contract"})
        # World rates Weaver at 0.12; the golden rate is 20 per meter from a later date
        master(conn, "rate_card", {"job": "Weaver", "basis": "meter", "rate": "20",
                                   "effective_from": date(2026, 11, 1)})  # fmt: skip
        master(conn, "rate_card", {"job": "Packer", "basis": "piece", "rate": "15",
                                   "effective_from": date(2026, 11, 1)})  # fmt: skip
        self.design = master(conn, "design", {"design_no": "D-214", "name": "Blue", "process_type_id": PRINTING})
        # the fixture books 500 m a shift in one entry (the PRD spreads it over PR-2201...2234): a loom that can
        self.loom = master(conn, "loom", {"loom_no": "L-08", "loom_type": "Normal Power Loom", "width_in": "72",
                                          "rpm": "2000"})  # fmt: skip
        self.ids: dict[str, str] = {}

    def one(self, sql, *args):
        row = self.conn.execute(sql, args).fetchone()
        return row[0] if row else None

    def thans(self):
        return [r[0] for r in self.conn.execute("SELECT id FROM than ORDER BY doc_date, than_no")]

    def plot(self, meters):
        return self.one("SELECT id FROM processed_lot WHERE kind='printed' AND CAST(quantity AS REAL)=?", meters)

    def klot(self):
        return self.one("SELECT id FROM processed_lot WHERE kind='packed'")

    # -- the steps of the Part 15 table ---------------------------------------------------------------------------
    def weaving(self):
        """Steps 1 to 7."""
        self.ids["bora"] = self.bora()
        self.ids["si"] = self.sizing_input()
        self.ids["so"] = self.sizing_output(self.ids["si"])
        self.ids["load"] = self.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": self.loom,
                                                      "beam_id": self.beam("BM-0101")})  # fmt: skip
        for shift, weaver in (("Morning", self.akram), ("Night", self.nadeem)):
            self.production(date=date(2026, 12, 14), shift=shift, meters="500", bana_lbs="102.5", weaver_id=weaver)
        for _ in range(10):
            self.save("doffing", {"date": date(2026, 12, 14), "loom_id": self.loom, "meters": "100", "grade": "A"})
        load_id = self.one("SELECT id FROM beam_load WHERE finished_on IS NULL")
        self.ids["finish"] = self.save("beam_finish", {"date": date(2026, 12, 15), "load_id": load_id,
                                                       "beam_end": "waste"})  # fmt: skip
        return self

    def processing(self):
        """Steps 8 to 10."""
        thans = self.thans()
        issue = self.save("process_issue", {
            "date": date(2026, 12, 16), "process_type_id": PRINTING, "party_id": self.printer,
            "design_id": self.design, "rate": "30", "lines": [{"item_id": t} for t in thans[:5]]})  # fmt: skip
        self.ids["issue"] = issue
        self.ids["r1"] = self.save("process_receipt", {"date": date(2026, 12, 18), "issue_id": issue, "good": "300"})
        self.ids["r2"] = self.save("process_receipt", {
            "date": date(2026, 12, 20), "issue_id": issue, "good": "174", "rejected": "6", "close": True,
            "bill": "14400"})  # fmt: skip
        self.ids["packing"] = self.save("inhouse_packing", {
            "date": date(2026, 12, 21), "lines": [{"item_id": self.plot(300), "meters": "200"}],
            "piece_length_m": "2.5", "pieces_per_pack": "1", "pieces": "78", "fents": "4",
            "packers": [{"employee_id": self.bilal, "pieces": "78"}]})  # fmt: skip
        return self

    def sales_and_money(self):
        """Steps 11 to 14. The PRD gives only the total (254,100): the rates here are chosen to reach it."""
        thans = self.thans()
        grey = thans[5:]  # five from the first beam and four woven after them: 900 m
        lines = [{"item": f"grey|{t}", "rate": "250"} for t in grey]
        lines.append({"item": f"packed|{self.klot()}", "quantity": "78", "rate": "370"})
        sale = self.save("sales_invoice", {"date": date(2026, 12, 22), "party_id": self.buyer, "freight": "240",
                                           "lines": lines})  # fmt: skip
        self.ids["sale"] = sale
        self.ids["gatepass"] = self.save("dispatch_gatepass", {
            "date": date(2026, 12, 22), "vehicle_no": "LES-9012", "lines": [{"item": f"{sale}|*"}]})  # fmt: skip
        receipt = self.save("receipt", {"date": date(2026, 12, 23), "party_id": self.buyer, "amount": "100000",
                                        "account_id": self.account, "mode": "Cheque", "cheque_no": "0051"})  # fmt: skip
        self.ids["receipt"] = receipt
        self.save("cheque_status", {"date": date(2026, 12, 24), "cheque_id": receipt, "status": "Cleared"})
        self.ids["payment"] = self.save("payment", {"date": date(2026, 12, 24), "party_id": self.supplier,
                                                    "amount": "200000", "account_id": self.account})  # fmt: skip
        return self

    def more_thans(self, count=4):
        """ "TH-0506...0510 + more thans": Part 15 sells 900 m of grey, so 400 m more are woven from beam 2."""
        self.ids["load2"] = self.save("beam_loading", {"date": date(2026, 12, 16), "loom_id": self.loom,
                                                       "beam_id": self.beam("BM-0102")})  # fmt: skip
        self.production(date=date(2026, 12, 17), meters=str(100 * count), bana_lbs="82", weaver_id=self.nadeem)
        for _ in range(count):
            self.save("doffing", {"date": date(2026, 12, 17), "loom_id": self.loom, "meters": "100", "grade": "A"})
        return self

    def pay_akram(self):
        """Step 15."""
        self.ids["advance"] = self.save("advance", {
            "date": date(2026, 12, 14), "employee_id": self.akram, "advance_type": "Advance", "amount": "2000",
            "paid_from": self.account, "recovery_plan": "full"})  # fmt: skip
        self.ids["pay"] = self.save("pay_worker", {"date": date(2026, 12, 20), "employee_id": self.akram,
                                                   "paid_from": self.account, "amount": "8000"})  # fmt: skip
        return self

    def all(self):
        self.weaving().processing()
        self.more_thans()
        return self.sales_and_money().pay_akram()

    def money(self, party_id):
        return books.party_balance(self.conn, party_id)


__all__ = ["D", "Golden"]
