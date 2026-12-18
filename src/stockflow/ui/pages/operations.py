"""The Phase 5 screens and Make Payment: a description of each form, plus the few extra buttons."""

from __future__ import annotations

import sqlite3
from collections.abc import Callable
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtPrintSupport import QPrintDialog
from PySide6.QtWidgets import QPushButton

from stockflow.domain.errors import ValidationError
from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services.masters import WEAVES, YARN_TYPES  # noqa: F401
from stockflow.services.ops import queries
from stockflow.services.ops.purchase import MODES, USES
from stockflow.services.ops.weaving import GRADES, STOP_REASONS
from stockflow.services.settings_service import read
from stockflow.ui import label
from stockflow.ui.line_grid import Column
from stockflow.ui.pages.document_page import DocumentPage, F, Spec


def _same(*values: str) -> tuple[tuple[str, str], ...]:
    return tuple((v, v) for v in values)


_BEAMS = (
    Column("beam_no", "Beam No"),
    Column("ends", "Ends", "number"),
    Column("length", "Length (m)", "number", total=True),
    Column("weight", "Weight (lbs)", "number", total=True),
    Column("yarn_lbs", "Yarn in Beam", "linked", total=True),
    Column("pickup_pct", "Pick-up %", "linked"),
)

SPECS = {
    "bora_entry": Spec(
        "bora_entry",
        (
            F("date", "Date", "date"),
            F("party_id", "Supplier", "ref", "suppliers"),
            F("owner", "Owner", "choice", options=(("own", "Own"), ("client", "Client (job work)")), default="own"),
            F("order_id", "Job Work Order", "ref", "job_orders"),
            F("invoice_no", "Invoice No"),
            F("vehicle_no", "Vehicle No"),
            F("credit_days", "Credit Days", "number"),
            F("paid_now", "Paid Now", "number"),
            F("paid_from", "Paid From", "ref", "accounts"),
            F("notes", "Notes"),
        ),
        summary=(("total_bags", "Total Bags"), ("total_lbs", "Total Weight (lbs)"), ("bill_total", "Bill Amount"),
                 ("due_date", "Due Date"), ("gatepass_no", "Gatepass")),
        lines_key="lines",
        columns=(
            Column("yarn_type", "Yarn Type", "dropdown", list(_same(*YARN_TYPES))),
            Column("count", "Count", "number"),
            Column("use", "Use", "dropdown", list(_same(*USES))),
            Column("lot_no", "Lot No"),
            Column("bags", "Bags", "number", total=True),
            Column("lbs_per_bag", "lbs/Bag", "number"),
            Column("total_lbs", "Total lbs", "number"),
            Column("rate_per_10", "Rate per 10 lbs", "number"),
        ),
        photo=True,
    ),
    "sizing_input": Spec(
        "sizing_input",
        (
            F("date", "Date", "date"),
            F("party_id", "Sizing Party", "ref", "sizers"),
            F("lot_id", "Yarn Lot", "ref", "tana_lots"),
            F("bags", "Bags Sent", "number"),
            F("weight", "Total Weight (lbs)", "number"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("ends", "Total Ends", "number"),
            F("beam_length", "Beam Length (m)", "number"),
            F("beams", "No. of Beams", "number"),
            F("rate", "Sizing Rate", "number"),
            F("rate_basis", "Rate Basis", "choice", options=(("beam", "Per beam"), ("lb", "Per lb")), default="beam"),
            F("order_id", "Job Work Order", "ref", "job_orders"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
        ),
        summary=(("yarn_needed", "Yarn Needed (lbs)"), ("spare", "Spare (lbs)"),
                 ("expected_cloth", "Expected Cloth per Beam (m)"), ("expected_bill", "Expected Bill"),
                 ("gatepass_no", "Gatepass")),
    ),
    "sizing_output": Spec(
        "sizing_output",
        (
            F("date", "Date", "date"),
            F("input_id", "Sizing Input", "ref", "open_sizing"),
            F("returned", "Returned Yarn (lbs)", "number"),
            F("close", "Everything received (close)", "check", default=True),
            F("bill", "Sizing Bill", "number"),
            F("due_date", "Due Date", "optional_date"),
            F("vehicle_no", "Vehicle No"),
        ),
        summary=(("wastage", "Wastage (lbs)"), ("wastage_pct", "Wastage %"), ("expected_bill", "Expected Bill"),
                 ("due_date", "Due Date"), ("gatepass_no", "Gatepass")),
        lines_key="beams_in",
        columns=_BEAMS,
        live_columns=("yarn_lbs", "pickup_pct"),
        photo=True,
    ),
    "client_beams": Spec(
        "client_beams",
        (
            F("date", "Date", "date"),
            F("party_id", "Job Work Client", "ref", "clients"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("order_id", "Job Work Order", "ref", "job_orders"),
            F("vehicle_no", "Vehicle No"),
        ),
        summary=(("gatepass_no", "Gatepass"),),
        lines_key="beams_in",
        columns=_BEAMS,
        live_columns=("yarn_lbs", "pickup_pct"),
    ),
    "beam_loading": Spec(
        "beam_loading",
        (
            F("date", "Date", "date"),
            F("loom_id", "Loom", "ref", "free_looms"),
            F("beam_id", "Beam", "ref", "ready_beams"),
            F("fitter_id", "Fitter", "ref", "employees"),
        ),
        summary=(("expected_finish", "Expected Finish"),),
    ),
    "production": Spec(
        "production",
        (
            F("date", "Date", "date"),
            F("shift", "Shift", "choice"),
            F("loom_id", "Loom", "ref", "running_looms"),
            F("weaver_id", "Weaver", "ref", "weavers"),
            F("pick_counter", "Pick Counter", "number"),
            F("meters", "Meters", "number"),
            F("bana_lot_id", "Bana Lot", "ref", "bana_lots"),
            F("bana_lbs", "Bana Issued (lbs)", "number"),
            F("stop_min", "Stop Minutes", "number"),
            F("stop_reason", "Stop Reason", "choice", options=_same(*STOP_REASONS)),
        ),
        summary=(("max_meters", "Max Meters"), ("efficiency", "Efficiency %"),
                 ("running_efficiency", "Running Efficiency %"), ("bana_expected", "Bana Expected (lbs)"),
                 ("picks", "Picks for Pay"), ("tana_used", "Tana Used (m)")),
    ),
    "doffing": Spec(
        "doffing",
        (
            F("date", "Date", "date"),
            F("loom_id", "Loom", "ref", "running_looms"),
            F("meters", "Meters", "number"),
            F("grade", "Grade", "choice", options=_same(*GRADES), default="A"),
            F("fault_notes", "Fault Notes"),
            F("weight_kg", "Weight (kg)", "number"),
        ),
        summary=(("measured_gsm", "Measured GSM"),),
    ),
    "job_order": Spec(
        "job_order",
        (
            F("date", "Date", "date"),
            F("party_id", "Client", "ref", "clients"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("meters", "Meters Ordered", "number"),
            F("rate", "Conversion Rate per Pick per Meter", "number"),
            F("wastage_pct", "Allowed Wastage %", "number"),
            F("closed", "Closed", "check"),
            F("notes", "Notes"),
        ),
    ),
    "waste_sale": Spec(
        "waste_sale",
        (
            F("date", "Date", "date"),
            F("party_id", "Buyer", "ref", "parties"),
            F("weight", "Weight (lbs)", "number"),
            F("rate", "Rate per lb", "number"),
            F("credit_days", "Credit Days", "number"),
            F("received_now", "Received Now", "number"),
            F("received_into", "Received Into", "ref", "accounts"),
            F("vehicle_no", "Vehicle No"),
            F("notes", "Notes"),
        ),
        summary=(("amount", "Amount"), ("due_date", "Due Date"), ("gatepass_no", "Gatepass")),
    ),
    "stock_adjustment": Spec(
        "stock_adjustment",
        (
            F("date", "Date", "date"),
            F(
                "place", "Stock Place", "choice", default="tana_store",
                options=(("tana_store", "Tana store"), ("bana_store", "Bana store"),
                         ("grey_cloth", "Grey cloth"), ("waste", "Waste")),
            ),
            F("lot_id", "Lot", "ref", "all_lots"),
            F("than_id", "Than", "ref", "all_thans"),
            F("waste_source", "Waste Source", "choice",
              options=(("sizing", "Sizing"), ("bana", "Bana"), ("beam_ends", "Beam ends"))),
            F("counted", "Counted Quantity", "number"),
            F("adjust_reason", "Reason", "text"),
        ),
        summary=(("system", "System Quantity"), ("difference", "Difference")),
    ),
    "payment": Spec(
        "payment",
        (
            F("date", "Date", "date"),
            F("party_id", "Party", "ref", "parties"),
            F("amount", "Amount Paying", "number"),
            F("account_id", "From Account", "ref", "accounts"),
            F("mode", "Mode", "choice", options=_same(*MODES)),
            F("cheque_no", "Cheque No"),
            F("cheque_date", "Cheque Date", "optional_date"),
            F("reference", "Reference"),
            F("notes", "Notes"),
        ),
        summary=(("allocated", "Allocated"), ("advance", "Unallocated (advance)")),
        lines_key="allocations",
        columns=(
            Column("bill_no", "Bill", "linked"),
            Column("bill_date", "Date", "linked"),
            Column("balance", "Balance", "linked", total=True),
            Column("amount", "Pay", "number", total=True),
        ),
        fixed_lines=True,
    ),
}  # fmt: skip


def _day(value: Any) -> str:
    return f"{date.fromisoformat(str(value)):%d-%m-%Y}"


class BoraPage(DocumentPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["bora_entry"], **kw)
        if read(conn, "paid_now_needs_payment_permission") and not session.permissions.can(
            "finance.make_payment", "add"
        ):  # PD-07
            for name in ("paid_now", "paid_from"):
                self.form.set_visible(name, False)

    def lines_of(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        lines = super().lines_of(data)
        for line in lines:  # a total that is just bags x lbs stays blank, so changing bags changes it
            if line["total_lbs"] == line["bags"] * line["lbs_per_bag"]:
                line["total_lbs"] = None
        return lines


class SizingOutputPage(DocumentPage):
    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        data = self.service.get(doc_id)["data"]
        if data.get("bill") == data.get("expected_bill"):
            self.form.field("bill").set_value("")


class BeamLoadingPage(DocumentPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["beam_loading"], **kw)
        self.finish_btn = QPushButton("Beam Finished")
        self.finish_btn.clicked.connect(self.finish_beam)
        self.buttons.addWidget(self.finish_btn)
        self._set_mode()

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "finish_btn"):
            self.finish_btn.setVisible(self.doc_id is not None and self.can_add)  # PD-16

    def finish_beam(self) -> None:
        load_id = self.doc_id
        if not load_id:
            return
        on = max(date.today(), date.fromisoformat(self.service.get(load_id)["doc_date"]))

        def action() -> str:
            self.service.save("beam_finish", {"date": on, "load_id": load_id}, accept_warnings=True)
            return "Beam finished"

        self.run(action)


class ProductionEntryPage(DocumentPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["production"], **kw)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        widget: Any = self.form.field("shift")
        was, self._busy = self._busy, True
        chosen = data.get("shift") if data else widget.value()
        widget.set_options([(s["name"], f"{s['name']} ({s['hours']} h)") for s in read(self.conn, "shifts")])
        widget.set_value(chosen)
        self._busy = was

    def default_of(self, f: F) -> Any:
        if f.name == "date":
            return queries.work_date(self.conn, datetime.now())
        return super().default_of(f)


class DoffingPage(DocumentPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["doffing"], **kw)
        self.print_btn = QPushButton("Print label")
        self.print_btn.clicked.connect(lambda: self.print_label())
        self.buttons.addWidget(self.print_btn)
        self._set_mode()

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)

    def print_label(self, to_pdf: Path | None = None) -> None:
        if not self.doc_id:
            return
        row = self.conn.execute(
            "SELECT t.than_no, t.doc_date, t.meters, t.grade, q.quality_name, l.loom_no, b.beam_no FROM than AS t "
            "LEFT JOIN quality AS q ON q.id = t.quality_id LEFT JOIN loom AS l ON l.id = t.loom_id "
            "LEFT JOIN beam AS b ON b.id = t.beam_id WHERE t.id=?",
            (self.doc_id,),
        ).fetchone()
        if row is None:
            self.message.setText("This than is cancelled")
            return
        than = dict(row) | {"quality": row["quality_name"], "date": f"{date.fromisoformat(row['doc_date']):%d-%m-%Y}"}
        printer = label.printer_for(
            float(read(self.conn, "label_width_mm")), float(read(self.conn, "label_height_mm")), to_pdf
        )
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        try:
            label.draw(printer, than)
        except OSError as exc:
            self.message.setText(str(exc))


class JobOrderPage(DocumentPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["job_order"], **kw)

    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        report = queries.job_reconciliation(self.conn, doc_id) if self.service.get(doc_id)["status"] == "active" else {}
        if report:
            flag = "  OVER the allowed wastage" if report["over_allowed"] else ""
            self.extra_info.setText(
                f"Received {display(report['received'])} lbs = in cloth {display(report['in_cloth'])} "
                f"({display(report['woven_meters'])} m) + returned {display(report['returned'])} + held "
                f"{display(report['held'])} + wastage {display(report['wastage'])} "
                f"({display(report['wastage_pct'], 1)}%){flag}"
            )

    def new(self) -> None:
        super().new()
        self.extra_info.setText("")


class StockAdjustmentPage(DocumentPage):
    """Only the item of the chosen place is asked for: a lot, a than or a waste source."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["stock_adjustment"], **kw)
        self._show_item()

    def _show_item(self) -> None:
        place = self.form.field("place").value()
        for name, places in (("lot_id", ("tana_store", "bana_store")), ("than_id", ("grey_cloth",)),
                             ("waste_source", ("waste",))):  # fmt: skip
            self.form.set_visible(name, place in places)

    def _preview(self) -> None:
        self._show_item()
        super()._preview()


class PaymentPage(DocumentPage):
    """Bills are listed with the amount suggested oldest first (FIN-06); the person may change it."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        self._filled: tuple[Any, ...] = ()
        self._ticked: str | None = None
        super().__init__(conn, session, SPECS["payment"], **kw)

    def open_for(self, party_id: str, bill_id: str) -> None:
        """From Payables: this party, this bill first."""
        self.new()
        self._ticked = bill_id
        self.form.field("party_id").set_value(party_id)

    def new(self) -> None:
        self._filled, self._ticked = (), None
        super().new()

    def _preview(self) -> None:
        if not self._busy and self.doc_id is None:
            self._suggest()
        super()._preview()

    def _suggest(self) -> None:
        assert self.grid is not None
        party, amount = self.form.field("party_id").value(), self.form.field("amount").value()
        key = (party, amount, self._ticked)
        if key == self._filled:
            return
        self._filled, self._busy = key, True
        self.grid.model.clear()
        if party:
            left = amount or Decimal(0)
            bills = queries.open_bills(self.conn, party, date.today())
            bills.sort(key=lambda b: b["id"] != self._ticked)
            for bill in bills:
                take = min(left, bill["balance"])
                left -= take
                self.grid.add_line(
                    {"bill_id": bill["id"], "bill_no": bill["bill_no"], "bill_date": _day(bill["bill_date"]),
                     "balance": bill["balance"], "amount": take}
                )  # fmt: skip
        owed = -queries.books.party_balance(self.conn, party) if party else None
        self.extra_info.setText("" if owed is None else f"We owe this party: {display(owed)}")
        self._busy = False

    def data(self) -> dict[str, Any]:
        values = super().data()
        if any(line.get("amount") is not None and line["amount"] < 0 for line in values["allocations"]):
            raise ValidationError("allocations", "cannot be below 0")
        return values

    def lines_of(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        out = []
        for line in data.get("allocations") or []:
            bill = self.conn.execute(
                "SELECT bill_no, bill_date, total FROM bill WHERE id=?", (line["bill_id"],)
            ).fetchone()
            out.append(
                {"bill_id": line["bill_id"], "amount": Decimal(line["amount"]), "bill_no": bill["bill_no"],
                 "bill_date": _day(bill["bill_date"]), "balance": bill["total"]}
            )  # fmt: skip
        return out


def _sizing_input(conn: sqlite3.Connection, session: Session, **kw: Any) -> DocumentPage:
    return DocumentPage(conn, session, SPECS["sizing_input"], **kw)


PAGES: dict[str, Callable[..., Any]] = {
    "operations.bora_entry": BoraPage,
    "operations.sizing_input": _sizing_input,
    "operations.beam_loading": BeamLoadingPage,
    "operations.doffing": DoffingPage,
    "operations.job_work_orders": JobOrderPage,
    "finance.make_payment": PaymentPage,
    "inventory.stock_adjustment": StockAdjustmentPage,
}
