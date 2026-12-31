"""The Phase 5 screens and Make Payment: a description of each form, plus the few extra buttons."""

from __future__ import annotations

import json
import sqlite3
from collections.abc import Callable, Mapping
from dataclasses import replace
from datetime import date, datetime
from decimal import Decimal
from pathlib import Path
from typing import Any

from PySide6.QtCore import Qt
from PySide6.QtPrintSupport import QPrintDialog, QPrinter
from PySide6.QtWidgets import (
    QCheckBox,
    QComboBox,
    QDialog,
    QDialogButtonBox,
    QLabel,
    QListWidget,
    QListWidgetItem,
    QPushButton,
    QTabWidget,
    QToolButton,
    QVBoxLayout,
    QWidget,
)

from stockflow.domain.errors import DomainError, ValidationError
from stockflow.domain.money import display
from stockflow.domain.pay import ADVANCE_TYPES, ATTENDANCE_STATUSES, RECOVERY_PLANS
from stockflow.domain.session import Session
from stockflow.domain.units import POUND, TYPED, WEIGHT_UNITS
from stockflow.services import masters, share_service
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import Locks, books_warning, hidden
from stockflow.services.inventory import stock
from stockflow.services.masters import CHARGE_BASES, WEAVES, list_options, lot_no_required  # noqa: F401
from stockflow.services.ops import TYPES, NeedsConfirmation, earnings, queries, sales
from stockflow.services.ops.base import Context
from stockflow.services.ops.purchase import MODES, USES
from stockflow.services.ops.sales import REASONS
from stockflow.services.settings_service import read
from stockflow.ui import challan, label
from stockflow.ui.field_help import ScreenHelp
from stockflow.ui.line_grid import Column, LineGrid
from stockflow.ui.pages.document_page import DocumentPage, F, Spec
from stockflow.ui.share_dialog import ShareDialog


def _same(*values: str) -> tuple[tuple[str, str], ...]:
    return tuple((v, v) for v in values)


_BEAMS = (
    Column("beam_no", "Beam No"),
    Column("ends", "Ends", "number"),
    Column("length", "Length (m)", "number", total=True),
    Column("weight", "Weight (Pounds)", "number", total=True),
    Column("yarn_lbs", "Yarn in Beam", "linked", total=True),
    Column("pickup_pct", "Pick-up %", "linked"),
)

_UNITS = (("pcs", "Pieces"), ("pack", "Packs"), ("carton", "Cartons"), ("bale", "Bales"))

_OWNERS = (("own", "Own"), ("client", "Client"))
_WASTE = (("sizing", "Sizing"), ("bana", "Bana"), ("beam_ends", "Beam ends"))
_TOOLS = (("regrade", "Regrade"), ("split", "Split"), ("fent", "Mark as Fent / Rag"))
_ACTIONS = (("write_off", "Write off"), ("sell", "Sell"), ("reuse", "Reuse"), ("give_away", "Give away"),
            ("return_client", "Return to client"))  # fmt: skip


def _sale_spec(doc_type: str) -> Spec:
    return Spec(
        doc_type,
        (
            F("date", "Date", "date"),
            F("party_id", "Party", "ref", "parties"),
            F("delivery_address", "Delivery Address"),
            F("discount", "Discount", "number"),
            F("freight", "Freight", "number"),
            F("other_charges", "Other Charges", "number"),
            F("received_now", "Received Now", "number"),
            F("received_into", "Into Account", "ref", "accounts"),
            F("override_reason", "Credit Override Reason"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
            F("notes", "Notes"),
        ),
        summary=(
            ("subtotal", "Amount"),
            ("tax", "Sales Tax"),
            ("total", "Total"),
            ("due_date", "Due"),
            ("cost_of_goods", "Cost of Goods"),
            ("cost_note", "Cost Basis"),
            ("gross_profit", "Gross Profit"),
        ),
        lines_key="lines",
        columns=(
            Column("item", "Item", "dropdown"),
            Column("quantity", "Quantity (empty = all)", "number"),
            Column("rate", "Rate", "number"),
            Column("amount", "Amount", "linked", total=True),
        ),
        photo=True,
        live_columns=("amount",),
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
            F("driver_name", "Driver Name"),
            F("driver_phone", "Driver Phone"),
            F("credit_days", "Credit Days", "number"),
            F("paid_now", "Paid Now", "number"),
            F("paid_from", "Paid From", "ref", "accounts"),
            F("claim_supplier", "Claim from supplier", "check"),
            F("notes", "Notes"),
        ),
        summary=(("total_bags", "Total Bags"), ("total_lbs", "Total Weight (Pounds)"),
                 ("short_excess_lbs", "Short / Excess (Pounds)"), ("bill_total", "Bill Amount"),
                 ("claim_amount", "Claim"), ("debit_note_no", "Debit Note"), ("due_date", "Due Date")),
        lines_key="lines",
        columns=(
            Column("yarn_type", "Yarn Type", "dropdown", []),  # filled by the page from the Lists master
            Column("count", "Count", "number"),
            Column("use", "Use", "dropdown", list(_same(*USES))),
            Column("lot_no", "Lot No"),
            Column("bags", "Bags", "number", total=True),
            Column("weight_unit", "Weight Unit", "dropdown", list(WEIGHT_UNITS), default=POUND),
            Column("lbs_per_bag", "Weight/Bag", "number", exact=True),  # in the line's unit
            Column("bill_lbs", "Total Pounds", "linked", total=True),
            Column("weighed_lbs", "Weighed", "number", exact=True),  # in the line's unit
            Column("short_excess_lbs", "Short / Excess", "linked"),
            Column("rate_per_10", "Rate per 10 Pounds", "number", source="rate_from"),
            Column("rate_per_bag", "Rate per Bag", "number", source="rate_from"),
            Column("amount", "Amount", "number", total=True, source="rate_from"),
        ),
        photo=True,
        live_columns=("bill_lbs", "short_excess_lbs", "rate_per_10", "amount"),
    ),
    "yarn_return": Spec(
        "yarn_return",
        (
            F("date", "Date", "date"),
            F("party_id", "Supplier", "ref", "suppliers"),
            F("entry_id", "Against Bora Entry", "ref", "return_entries"),
            F("lot_id", "Lot", "ref", "return_lots"),
            F("bags", "Bags Returned", "number"),
            F("lbs", "Pounds Returned", "number"),
            F("return_reason", "Reason"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
        ),
        summary=(("lbs", "Weight Returned (Pounds)"), ("rate_per_lb", "Rate per Pound"), ("amount", "Return Amount")),
    ),
    "sizing_input": Spec(
        "sizing_input",
        (
            F("date", "Date", "date"),
            F("party_id", "Sizing Party", "ref", "sizers"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("ends", "Total Ends", "number"),
            F("beam_length", "Beam Length (m)", "number"),
            F("beams", "No. of Beams", "number"),
            F("rate", "Sizing Rate", "number"),
            F("rate_basis", "Rate Basis", "choice", options=(("beam", "Per beam"), ("lb", "Per Pound")),
              default="beam"),
            F("order_id", "Job Work Order", "ref", "job_orders"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
        ),
        summary=(("count", "Count"), ("yarn_type", "Yarn Type"), ("owner", "Owner"), ("bags", "Total Bags"),
                 ("weight", "Total Weight (Pounds)"), ("yarn_needed", "Yarn Needed (Pounds)"),
                 ("spare", "Spare (Pounds)"),
                 ("expected_cloth", "Expected Cloth per Beam (m)"), ("expected_bill", "Expected Bill")),
        lines_key="lines",
        columns=(
            Column("lot_id", "Yarn Lot", "dropdown"),
            Column("bags", "Bags Sent", "number", total=True),
            Column("weight", "Weight (Pounds, part bags)", "number"),
        ),
    ),
    "sizing_output": Spec(
        "sizing_output",
        (
            F("date", "Date", "date"),
            F("input_id", "Sizing Input", "ref", "open_sizing"),
            F("returned", "Returned Yarn (Pounds)", "number"),
            F("close", "Close Sizing Input?", "check"),
            F("claim_unreturned", "Claim unreturned yarn", "check"),
            F("claim_amount", "Claim Amount", "number"),
            F("bill", "Sizing Bill", "number"),
            F("due_date", "Due Date", "optional_date"),
            F("vehicle_no", "Vehicle No"),
        ),
        summary=(("wastage", "Wastage (Pounds)"), ("wastage_pct", "Wastage %"), ("expected_bill", "Expected Bill"),
                 ("claim_amount", "Claim"), ("debit_note_no", "Debit Note"), ("due_date", "Due Date")),
        lines_key="beams_in",
        columns=_BEAMS,
        live_columns=("yarn_lbs", "pickup_pct"),
        photo=True,
    ),
    "direct_beam": Spec(
        "direct_beam",
        (
            F("date", "Date", "date"),
            F("party_id", "From Party", "ref", "beam_senders"),
            F("owner", "Owner", "choice", options=(("own", "Own (bought)"), ("client", "Client (job work)"))),
            F("order_id", "Job Work Order", "ref", "job_orders"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("rate", "Rate per beam", "number"),
            F("amount", "Amount", "number"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
        ),
        summary=(("amount", "Bill Amount"), ("due_date", "Due Date")),
        lines_key="beams_in",
        columns=(*_BEAMS[:3], Column("count", "Count", "number"), *_BEAMS[3:]),
        live_columns=("yarn_lbs", "pickup_pct"),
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
            F("fitter_id", "Fitter (Knotter)", "ref", "employees"),
            F("weavers", "Weavers by shift", "weavers"),
        ),
        summary=(("expected_finish", "Expected Finish"),),
    ),
    "beam_transfer": Spec(
        "beam_transfer",
        (
            F("date", "Date", "date"),
            F("loom_id", "From Loom", "ref", "running_looms"),
            F("beam_id", "Beam (two-beam loom)", "ref", "loom_beams"),
            F("to_loom_id", "To Loom", "ref", "free_looms"),
            F("move_reason", "Reason for moving"),
        ),
        summary=(("meters_left", "Tana left (m)"),),
    ),
    "bana_issue": Spec(
        "bana_issue",
        (
            F("date", "Date", "date"),
            F("loom_id", "Loom", "ref", "running_looms"),
            F("beam_id", "Beam (two-beam loom)", "ref", "loom_beams"),
            F("bana_lot_id", "Bana Lot", "ref", "bana_lots"),
            F("bana_lbs", "Bana Issued (Pounds)", "number"),
        ),
    ),
    "production": Spec(
        "production",
        (
            F("date", "Date", "date"),
            F("shift", "Shift", "choice"),
            F("loom_id", "Loom", "ref", "running_looms"),
            F("beam_id", "Beam (two-beam loom)", "ref", "loom_beams"),
            F("weaver_id", "Weaver", "ref", "weavers"),
            F("pick_counter", "Pick Counter", "number"),
            F("meters", "Meters", "number"),
            F("bana_lot_id", "Bana Lot", "ref", "bana_lots"),
            F("bana_lbs", "Bana Issued (Pounds)", "number"),
            F("stop_min", "Stop Minutes", "number"),
            F("stop_reason", "Stop Reason", "ref", "list:stop_reason"),
        ),
        summary=(("max_meters", "Max Meters"), ("efficiency", "Efficiency %"),
                 ("running_efficiency", "Running Efficiency %"), ("bana_expected", "Bana Expected (Pounds)"),
                 ("picks", "Picks"), ("tana_used", "Tana Used (m)")),
    ),
    "doffing": Spec(
        "doffing",
        (
            F("date", "Date", "date"),
            F("loom_id", "Loom", "ref", "running_looms"),
            F("beam_id", "Beam (two-beam loom)", "ref", "loom_beams"),
            F("prev_beam_id", "Previous beam (than crosses a beam change)", "ref", "previous_beams"),
            F("prev_meters", "Meters from previous beam", "number"),
            F("meters", "Meters", "number"),
            F("grade", "Grade", "ref", "list:grade", default="A"),
            F("fault_notes", "Fault Notes"),
            F("weight_kg", "Weight (kg)", "number"),
            F("split_method", "Split Method", "choice", options=(("shift_meters", "By shift meters"),
                                                                ("equal", "Equal"), ("manual", "Manual %"))),
            F("split_reason", "Reason for a 0 share"),
        ),
        summary=(("measured_gsm", "Measured GSM"), ("split_text", "Shares")),
        lines_key="shares",
        columns=(
            Column("employee_id", "Worker", "dropdown", []),  # filled by the page
            Column("pct", "Share %", "number", total=True),
        ),
    ),
    "earning_adjustment": Spec(
        "earning_adjustment",
        (
            F("date", "Date", "date"),
            F("employee_id", "Worker", "ref", "employees"),
            F("amount", "Amount (+ / −)", "number"),
            F("adjust_reason", "Reason"),
            F("linked_id", "Linked entry", "ref", "earning_entries"),
            F("notes", "Notes"),
        ),
    ),
    "attendance": Spec(
        "attendance",
        (F("date", "Date", "date"),),
        lines_key="lines",
        columns=(
            Column("employee_id", "Worker", "dropdown", []),  # filled by the page
            Column("attendance_status", "Status", "dropdown", list(_same(*ATTENDANCE_STATUSES))),
            Column("in_time", "In (HH:MM)"),
            Column("out_time", "Out (HH:MM)"),
            Column("ot_hours", "Overtime Hours", "number", total=True),
        ),
    ),
    "salary_sheet": Spec(
        "salary_sheet",
        (F("month", "Month", "choice"),),
        summary=(("total_gross", "Total Gross"), ("total_net", "Total Net Salary")),
        lines_key="lines",
        columns=(
            Column("employee_id", "Worker", "dropdown", []),  # filled by the page
            Column("monthly_salary", "Monthly Salary", "linked"),
            Column("working_days", "Working Days", "linked"),
            Column("days_present", "Days Present", "number"),
            Column("earned_salary", "Earned", "linked", total=True),
            Column("ot_hours", "Overtime Hours", "number"),
            Column("ot_amount", "Overtime Amount", "linked", total=True),
            Column("bonus", "Bonus", "number", total=True),
            Column("gross", "Gross", "linked", total=True),
            Column("advance_outstanding", "Advances Outstanding", "linked"),
            Column("advance_deduction", "Advance Deduction", "number", total=True),
            Column("other_deduction", "Other Deduction", "number", total=True),
            Column("deduction_reason", "Deduction Reason"),
            Column("net", "Net Salary", "linked", total=True),
        ),
        live_columns=(
            "monthly_salary", "working_days", "earned_salary", "ot_amount", "gross", "advance_outstanding", "net",
        ),
    ),
    "contract_sheet": Spec(
        "contract_sheet",
        (
            F("date", "Date", "date"),
            F("period_from", "From", "date"),
            F("period_to", "To", "date"),
        ),
        summary=(
            ("total_earnings", "Total Earnings"),
            ("total_net", "Total Net Payable"),
            ("total_pay_now", "Total Pay Now"),
        ),
        lines_key="lines",
        columns=(
            Column("employee_id", "Worker", "dropdown", []),  # filled by the page
            Column("detail", "Meters / Pieces", "linked_text"),
            Column("earnings", "Earnings", "linked", total=True),
            Column("adjustments", "Adjustments", "linked", total=True),
            Column("earlier", "Earlier Balance", "linked", total=True),
            Column("advance_outstanding", "Advances Outstanding", "linked"),
            Column("advance_deduction", "Suggested Deduction", "number", total=True),
            Column("other_deduction", "Other Deduction", "number", total=True),
            Column("deduction_reason", "Deduction Reason"),
            Column("net", "Net Payable", "linked", total=True),
            Column("pay_now", "Pay Now", "number", total=True),
            Column("carry", "Carry Forward", "linked", total=True),
        ),
        live_columns=("detail", "earnings", "adjustments", "earlier", "advance_outstanding", "net", "carry"),
    ),
    "advance": Spec(
        "advance",
        (
            F("date", "Date", "date"),
            F("employee_id", "Worker", "ref", "employees"),
            F("advance_type", "Type", "choice", options=_same(*ADVANCE_TYPES), default="Advance"),
            F("amount", "Amount", "number"),
            F("paid_from", "Paid From", "ref", "accounts"),
            F("recovery_plan", "Recovery Plan (blank = by type)", "choice", options=RECOVERY_PLANS),
            F("instalment", "Instalment", "number"),
            F("notes", "Reason / Notes"),
        ),
    ),
    "advance_write_off": Spec(
        "advance_write_off",
        (
            F("date", "Date", "date"),
            F("advance_id", "Advance", "ref", "advances"),
            F("write_off_reason", "Reason"),
        ),
        summary=(("amount", "Written off"), ("expense_head", "Expense Head")),
    ),
    "final_settlement": Spec(
        "final_settlement",
        (
            F("date", "Leaving Date", "date"),
            F("employee_id", "Worker", "ref", "employees"),
            F("days_present", "Days Present (blank = by dates)", "number"),
            F("ot_hours", "Overtime Hours", "number"),
            F("bonus", "Bonus", "number"),
            F("other_deduction", "Other Deduction", "number"),
            F("deduction_reason", "Deduction Reason"),
            F("received", "Cash received from worker", "number"),
            F("write_off", "Write off what is still receivable", "check", default=False),
            F("write_off_reason", "Write-off Reason"),
            F("paid_from", "Account (paid from / received into)", "ref", "accounts"),
            F("notes", "Notes"),
        ),
        summary=(
            ("monthly_salary", "Monthly Salary"),
            ("earned_salary", "Salary to Leaving Date"),
            ("ot_amount", "Overtime Amount"),
            ("balance_before", "Ledger Balance before"),
            ("advance_outstanding", "Advances Outstanding"),
            ("amount", "To Pay Worker"),
            ("written_off_amount", "Written off"),
            ("balance_after", "Balance after (− = receivable from worker)"),
        ),
    ),
    "pay_worker": Spec(
        "pay_worker",
        (
            F("date", "Date", "date"),
            F("employee_id", "Worker", "ref", "employees"),
            F("paid_from", "From Account", "ref", "accounts"),
            F("amount", "Pay Amount (blank = net payable)", "number"),
            F("other_deduction", "Other Deduction", "number"),
            F("deduction_reason", "Deduction Reason"),
            F("notes", "Notes"),
        ),
        summary=(
            ("unpaid", "Unpaid Earnings"),
            ("advance_outstanding", "Advances Outstanding"),
            ("net_payable", "Net Payable"),
            ("advance_recovered", "Advance Recovered"),
            ("new_advance", "New Advance"),
            ("balance_after", "Balance after payment"),
        ),
    ),
    "loom_state": Spec(
        "loom_state",
        (
            F("date", "Date", "date"),
            F("time", "Time", "time"),
            F("loom_id", "Loom", "ref", "looms"),
            F("state", "Status", "choice", options=_same("Stopped", "Repair", "Running"), default="Stopped"),
            F("stop_reason", "Reason (not for Running)", "ref", "list:stop_reason"),
            F("notes", "Notes"),
        ),
    ),
    "job_order": Spec(
        "job_order",
        (
            F("date", "Date", "date"),
            F("party_id", "Client", "ref", "clients"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("meters", "Meters Ordered", "number"),
            F("rate", "Conversion Rate", "number"),
            F("rate_basis", "Basis", "choice", options=(("pick_meter", "Per pick per meter"),
                                                        ("pick_yard", "Per pick per yard"),
                                                        ("meter", "Per meter"))),
            F("wastage_pct", "Allowed Wastage %", "number"),
            F("processing_allowed", "Processing by us allowed?", "check"),
            F("closed", "Closed", "check"),
            F("notes", "Notes"),
        ),
    ),
    "process_issue": Spec(
        "process_issue",
        (
            F("date", "Date", "date"),
            F("process_type_id", "Process", "ref", "process_types"),
            F("party_id", "Processor", "ref", "processors"),
            F("design_id", "Design", "ref", "designs"),
            F("colour_way", "Colour Way"),
            F("packing_spec_id", "Output Spec (packing)", "ref", "packing_specs"),
            F("rate", "Rate", "number"),
            F("rate_basis", "Charge Basis", "choice", options=tuple((x, x) for x in CHARGE_BASES)),
            F("expected_back", "Expected Back", "optional_date"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
            F("notes", "Notes"),
        ),
        summary=(
            ("than_count", "Thans"),
            ("lot_count", "Printed Lots"),
            ("meters", "Meters Sent"),
            ("cost_sent", "Cost Sent (Rs)"),
            ("expected_low", "Expected charge, from"),
            ("expected_bill", "Expected charge, to"),
        ),
        lines_key="lines",
        columns=(
            Column("item_id", "Than / Lot", "dropdown"),
            Column("meters", "Meters (blank = all)", "number", total=True),
            Column("stage", "Stage", "linked_text"),
            Column("grade", "Grade", "linked_text"),
        ),
        live_columns=("stage", "grade"),
    ),
    "process_receipt": Spec(
        "process_receipt",
        (
            F("date", "Date", "date"),
            F("issue_id", "Against Issue", "ref", "open_issues"),
            F("quality_id", "Quality", "ref", "issue_qualities"),
            F("good", "Good Output (m or pieces)", "number"),
            F("rejected", "Rejected Output (m or pieces)", "number"),
            F("returned", "Returned Unprocessed (m)", "number"),
            F("fents", "Fents / Cut Pieces (m)", "number"),
            F("packing_spec_id", "Packing Spec (pieces)", "ref", "packing_specs"),
            F("close", "Close this issue", "check"),
            F("claim_loss", "Claim from processor", "check"),
            F("claim_amount", "Claim Amount", "number"),
            F("bill", "Processor Bill (blank = from rate)", "number"),
            F("bill_no", "Bill No"),
            F("due_date", "Due Date", "optional_date"),
            F("notes", "Notes"),
        ),
        summary=(
            ("meters_sent", "Meters Sent"),
            ("received_before", "Received Before"),
            ("still_before", "Still at Processor"),
            ("received_total", "Received Now (m)"),
            ("meters_used", "Meters Used"),
            ("loss", "Length Loss (m)"),
            ("loss_pct", "Loss %"),
            ("expected_bill", "Bill from Rate"),
            ("bill", "Processor Bill"),
            ("claim_amount", "Claim"),
            ("debit_note_no", "Debit Note"),
            ("cost_per_meter", "Lot Cost per Meter"),
            ("cost_per_unit", "Lot Cost per Unit"),
        ),
        photo=True,
    ),
    "inhouse_packing": Spec(
        "inhouse_packing",
        (
            F("date", "Date", "date"),
            F("packing_spec_id", "Packing Spec", "ref", "packing_specs"),
            F("piece_length_m", "Piece Length (m)", "number"),
            F("pieces_per_pack", "Pieces per Pack", "number"),
            F("pieces", "Pieces Packed", "number"),
            F("output_unit", "Count the Lot in", "choice", options=_UNITS, default="pcs"),
            F("fents", "Fents (m)", "number"),
            F("material_cost", "Packing Material Cost", "number"),
            F("carton_nos", "Carton / Bale Nos"),
            F("notes", "Notes"),
        ),
        summary=(
            ("meters", "Meters Taken"),
            ("meters_used", "Meters Used"),
            ("loss", "Loss (m)"),
            ("cloth_cost", "Cloth Cost (Rs)"),
            ("cost_per_meter", "Lot Cost per Meter"),
            ("cost_per_unit", "Lot Cost per Piece"),
        ),
        lines_key="lines",
        columns=(
            Column("item_id", "Than / Lot", "dropdown"),
            Column("meters", "Meters (blank = all)", "number", total=True),
            Column("stage", "Stage", "linked_text"),
            Column("grade", "Grade", "linked_text"),
        ),
        live_columns=("stage", "grade"),
    ),
    "unpack": Spec(
        "unpack",
        (
            F("date", "Date", "date"),
            F("lot_id", "Packed Lot", "ref", "packed_lots"),
            F("units", "Pieces / Packs to Open", "number"),
            F("unpack_reason", "Reason"),
            F("repack", "Pack again now", "check"),
            F("piece_length_m", "New Piece Length (m)", "number"),
            F("pieces", "New Pieces Packed", "number"),
            F("fents", "Fents (m)", "number"),
            F("material_cost", "Packing Material Cost", "number"),
            F("notes", "Notes"),
        ),
        summary=(
            ("meters", "Meters Opened"),
            ("loss", "Loss (m)"),
            ("cost_per_meter", "Lot Cost per Meter"),
            ("cost_per_unit", "Lot Cost per Piece"),
        ),
        lines_key="packers",
        columns=(
            Column("employee_id", "Packer (repack only)", "dropdown"),
            Column("pieces", "Pieces", "number", total=True),
        ),
    ),
    "waste_disposal": Spec(
        "waste_disposal",
        (
            F("date", "Date", "date"),
            F("waste_source", "Waste Type", "choice", options=tuple((k, v) for k, v in stock.WASTE_SOURCES)),
            F("owner", "Owner", "ref", "waste_owners"),
            F("lbs", "Quantity (Pounds)", "number"),
            F("action", "Action", "choice", options=_ACTIONS, default="write_off"),
            F("party_id", "Receiver or Buyer", "ref", "parties"),
            F("rate", "Rate per Pound (Sell)", "number"),
            F("reuse_lot_id", "Reuse into Lot", "ref", "own_bana_lots"),
            F("disposal_reason", "Reason"),
            F("notes", "Notes"),
        ),
    ),
    "opening_yarn": Spec(
        "opening_yarn",
        (
            F("date", "Date", "date"),
            F("owner", "Owner", "choice", options=_OWNERS, default="own"),
            F("party_id", "Client", "ref", "parties"),
        ),
        lines_key="lines",
        columns=(
            Column("lot_no", "Lot No", "text"),
            Column("yarn_type", "Yarn Type", "text"),
            Column("count", "Count", "number"),
            Column("use", "Tana / Bana", "text"),
            Column("total_lbs", "Pounds", "number", total=True),
            Column("cost_per_lb", "Cost / Pound", "number"),
        ),
    ),
    "opening_beams": Spec(
        "opening_beams",
        (
            F("date", "Date", "date"),
            F("owner", "Owner", "choice", options=_OWNERS, default="own"),
            F("party_id", "Client", "ref", "parties"),
            F("quality_id", "Quality", "ref", "qualities"),
        ),
        lines_key="beams_in",
        columns=(
            Column("beam_no", "Beam No", "text"),
            Column("ends", "Ends", "number"),
            Column("length", "Meters Left", "number"),
            Column("weight", "Weight", "number"),
            Column("count", "Count", "number"),
        ),
    ),
    "opening_than": Spec(
        "opening_than",
        (
            F("date", "Date", "date"),
            F("owner", "Owner", "choice", options=_OWNERS, default="own"),
            F("party_id", "Client", "ref", "parties"),
            F("quality_id", "Quality", "ref", "qualities"),
        ),
        lines_key="pieces",
        columns=(
            Column("than_no", "Than No", "text"),
            Column("meters", "Meters", "number", total=True),
            Column("grade", "Grade", "text"),
            Column("cost_per_m", "Cost / m", "number"),
        ),
    ),
    "opening_lot": Spec(
        "opening_lot",
        (
            F("date", "Date", "date"),
            F("owner", "Owner", "choice", options=_OWNERS, default="own"),
            F("party_id", "Client", "ref", "parties"),
            F("quality_id", "Quality", "ref", "qualities"),
            F("kind", "Kind", "choice", options=(("printed", "Printed"), ("packed", "Packed"), ("fent", "Fents"))),
            F("piece_length_m", "Piece Length (m), packed", "number"),
        ),
        lines_key="lots",
        columns=(
            Column("lot_no", "Lot No", "text"),
            Column("quantity", "Quantity", "number", total=True),
            Column("colour_way", "Colour Way", "text"),
            Column("grade", "Grade", "text"),
            Column("cost_per_unit", "Cost / Unit", "number"),
        ),
    ),
    "opening_waste": Spec(
        "opening_waste",
        (
            F("date", "Date", "date"),
            F("owner", "Owner", "choice", options=_OWNERS, default="own"),
            F("party_id", "Client", "ref", "parties"),
            F("waste_source", "Waste Source", "choice", options=_WASTE),
            F("lbs", "Quantity (Pounds)", "number"),
        ),
    ),
    "sales_invoice": _sale_spec("sales_invoice"),
    "other_sale": _sale_spec("other_sale"),
    "dispatch_gatepass": Spec(
        "dispatch_gatepass",
        (
            F("date", "Date", "date"),
            F("vehicle_no", "Vehicle No"),
            F("driver_name", "Driver"),
            F("driver_phone", "Driver Phone"),
            F("driver_cnic", "Driver CNIC"),
            F("transporter", "Transporter"),
            F("bilty_no", "Bilty / LR No"),
            F("packages", "Packages"),
            F("loaded_by", "Loaded By"),
            F("checked_by", "Checked By"),
            F("notes", "Notes"),
        ),
        lines_key="lines",
        columns=(Column("item", "Item Waiting", "dropdown"), Column("quantity", "Quantity (empty = all)", "number")),
        photo=True,
    ),
    "gate_left": Spec(
        "gate_left",
        (
            F("date", "Date", "date"),
            F("gatepass_id", "Gatepass", "ref", "open_gatepasses"),
            F("left_time", "Left at (HH:MM)"),
        ),
    ),
    "sales_return": Spec(
        "sales_return",
        (
            F("date", "Date", "date"),
            F("return_reason", "Reason", "choice", options=_same(*REASONS), default="Other"),
            F("settle", "If already paid", "choice", default="advance",
              options=(("advance", "Keep as advance"), ("refund", "Refund"))),  # fmt: skip
            F("account_id", "Refund From", "ref", "accounts"),
            F("notes", "Notes"),
        ),
        summary=(("total", "Return Amount"), ("refund", "Refund")),
        lines_key="lines",
        columns=(
            Column("item", "Invoice Item", "dropdown"),
            Column("quantity", "Quantity (empty = all)", "number"),
            Column("return_grade", "Return Grade"),
        ),
        live_columns=(),
    ),
    "job_work_delivery": Spec(
        "job_work_delivery",
        (
            F("date", "Date", "date"),
            F("order_id", "Job Work Order", "ref", "open_job_orders"),
            F("processing_charges", "Processing Charges", "number"),
            F("credit_days", "Credit Days", "number"),
            F("vehicle_no", "Vehicle No"),
            F("notes", "Notes"),
        ),
        summary=(("meters", "Meters"), ("picks", "Picks"), ("rate", "Rate"), ("tax", "Sales Tax"),
                 ("amount", "Amount"), ("due_date", "Due")),
        lines_key="lines",
        columns=(Column("than_id", "Than or Lot", "dropdown"), Column("meters", "Meters", "linked", total=True)),
        live_columns=("meters",),
    ),
    "than_tool": Spec(
        "than_tool",
        (
            F("date", "Date", "date"),
            F("tool", "Tool", "choice", options=_TOOLS, default="regrade"),
            F("than_id", "Than", "ref", "stock_thans"),
            F("new_grade", "New Grade (regrade)", "ref", "list:grade"),
            F("cut_loss", "Cut Loss (split)", "number"),
            F("tool_reason", "Reason"),
        ),
        summary=(("meters", "Meters"), ("old_grade", "Grade Before")),
        lines_key="pieces",
        columns=(Column("meters", "Piece Meters (split)", "number", total=True),),
    ),
    "use_change": Spec(
        "use_change",
        (
            F("date", "Date", "date"),
            F("lot_id", "Lot", "ref", "all_lots"),
            F("to_use", "Move to", "choice", options=(("Tana", "Tana store"), ("Bana", "Bana store")), default="Tana"),
            F("lbs", "Quantity (Pounds)", "number"),
            F("change_reason", "Reason"),
        ),
    ),
    "client_yarn_return": Spec(
        "client_yarn_return",
        (
            F("date", "Date", "date"),
            F("order_id", "Job Work Order", "ref", "job_orders"),
            F("lot_id", "Lot", "ref", "client_lots"),
            F("lbs", "Pounds Returned", "number"),
            F("return_reason", "Reason"),
            F("vehicle_no", "Vehicle No"),
        ),
    ),
    "waste_sale": Spec(
        "waste_sale",
        (
            F("date", "Date", "date"),
            F("party_id", "Buyer", "ref", "parties"),
            F("weight", "Weight (Pounds)", "number"),
            F("rate", "Rate per Pound", "number"),
            F("credit_days", "Credit Days", "number"),
            F("received_now", "Received Now", "number"),
            F("received_into", "Received Into", "ref", "accounts"),
            F("vehicle_no", "Vehicle No"),
            F("notes", "Notes"),
        ),
        summary=(("amount", "Amount"), ("due_date", "Due Date")),
    ),
    "stock_adjustment": Spec(
        "stock_adjustment",
        (
            F("date", "Date", "date"),
            F(
                "place", "Stock Place", "choice", default="tana_store",
                options=(("tana_store", "Tana store"), ("bana_store", "Bana store"),
                         ("grey_cloth", "Grey cloth"), ("waste", "Waste"), ("printed", "Printed"),
                         ("packed", "Packed"), ("fents", "Fents"), ("at_processor", "At processor")),
            ),
            F("lot_id", "Lot", "ref", "all_lots"),
            F("than_id", "Than", "ref", "all_thans"),
            F("waste_source", "Waste Source", "choice",
              options=(("sizing", "Sizing"), ("bana", "Bana"), ("beam_ends", "Beam ends"))),
            F("processed_lot_id", "Printed / Packed / Fent Lot", "ref", "processed_lots"),
            F("issue_id", "Processing Issue", "ref", "open_issues"),
            F("item_id", "Than / Lot Sent", "ref", "issue_items"),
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
        assert self.grid is not None
        self.grid.model.needed["lot_no"] = lambda row: lot_no_required(self.conn, row.get("yarn_type"))
        self.share_btn = QPushButton()
        self.share_btn.clicked.connect(lambda: self.send_whatsapp())
        self.buttons.addWidget(self.share_btn)
        self._offer_share()
        if read(conn, "paid_now_needs_payment_permission") and not session.permissions.can(
            "finance.make_payment", "add"
        ):  # PD-07
            for name in ("paid_now", "paid_from"):
                self.form.set_visible(name, False)

    def _offer_share(self) -> None:
        """The open entry, or else the one just saved, can be sent once it exists."""
        if not hasattr(self, "share_btn"):  # the base class sets the mode while the page is still being built
            return
        target = self.doc_id or self.last_saved
        shown = bool(target) and share_service.offered(self.conn, self.session, target)
        self.share_btn.setVisible(shown)
        if shown:
            number = self.conn.execute("SELECT doc_no FROM document WHERE id=?", (target,)).fetchone()[0]
            self.share_btn.setText(f"Send {number} via WhatsApp")

    def send_whatsapp(self) -> None:
        gateway = getattr(self.window(), "gateway", None)
        ShareDialog(self.conn, self.session, gateway, self.doc_id or self.last_saved, self).exec()

    def _set_mode(self) -> None:
        super()._set_mode()
        self._offer_share()
        # Rate per Bag is only another way to type the price: it follows the price's own field rules
        rule = self.levels.get("rate_per_10") or self.levels.get("amount")
        if rule and self.grid:
            self.grid.lock(self.levels | {"rate_per_bag": rule})

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        """Yarn Types as the Lists master holds them now (added here or downloaded since the page was opened)."""
        super().refresh_options(data)
        assert self.grid is not None
        options = list_options(self.conn, "yarn_type")
        lines = (data or {}).get("lines") or []
        for line in [*lines, *self.grid.model.rows]:  # one switched off since stays on the line that has it
            code = line.get("yarn_type")
            if code and code not in dict(options):
                options += [(c, n) for c, n in list_options(self.conn, "yarn_type", code) if c == code]
        column = next(c for c in self.grid.model.columns if c.name == "yarn_type")
        column.options[:] = options

    def data(self) -> dict[str, Any]:
        """In another unit than Pounds the two weight cells are sent as the typed values, never as Pounds."""
        values = super().data()
        for line in values.get("lines") or []:
            for typed in TYPED.values():
                line.pop(typed, None)  # left on the row by the entry being edited
            if line.get("weight_unit") not in (None, POUND):
                for pounds, typed in TYPED.items():
                    if (value := line.pop(pounds, None)) is not None:
                        line[typed] = value
        return values

    def show_values(self, data: dict[str, Any]) -> None:
        super().show_values(data)
        assert self.grid is not None
        for number, line in enumerate((data.get("lines") or [])[: self.grid.model.rowCount()]):
            rate, per_bag = line.get("rate_per_10"), line.get("lbs_per_bag")
            if rate is not None and per_bag is not None:
                self.grid.model.set_linked(number, "rate_per_bag", Decimal(rate) * Decimal(per_bag) / 10)
        self.grid.refresh_totals()

    def lines_of(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        lines = super().lines_of(data)
        for line in lines:  # a weight that is just the billed one stays blank, so changing bags changes it
            line["weight_unit"] = line.get("weight_unit") or POUND  # a line saved before units existed
            if line["weight_unit"] != POUND:  # show what was typed, not the Pounds worked out from it
                for pounds, typed in TYPED.items():
                    value = line.get(typed)
                    line[pounds] = None if value is None else Decimal(value)
                continue
            total = line.get("total_lbs")  # a version 2 line has this weight only; a field rule may hide it
            total = None if total is None else Decimal(total)
            weighed = line.get("weighed_lbs") or total
            line["weighed_lbs"] = None if weighed == (line.get("bill_lbs") or total) else weighed
        return lines


class YarnReturnPage(DocumentPage):
    """Supplier, then their Bora Entry, then a lot of it with a balance; prints a challan (§2.2)."""

    _saved: dict[str, Any] | None = None

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["yarn_return"], **kw)
        self.print_btn = QPushButton("Print challan")
        self.print_btn.clicked.connect(lambda: self.print_challan())
        self.buttons.addWidget(self.print_btn)
        self._set_mode()

    def _offer(self) -> None:
        saved = self._saved or {}
        for name, above, query in (
            ("entry_id", "party_id", queries.return_entries),
            ("lot_id", "entry_id", queries.return_lots),
        ):
            _offer_beams(self, self.form.field(above).value(), saved.get(name), name, query)

    def _preview(self) -> None:
        if not self._busy:
            self._offer()
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        self._saved = data
        if data:  # the lists must hold the saved values before the fields are filled
            was, self._busy = self._busy, True
            for name, query, above in (
                ("entry_id", queries.return_entries, "party_id"),
                ("lot_id", queries.return_lots, "entry_id"),
            ):
                widget: Any = self.form.field(name)
                widget.set_options(query(self.conn, data.get(above), keep=data.get(name)))
            self._busy = was
        else:
            self._offer()

    def _set_mode(self) -> None:
        super()._set_mode()
        gone = hidden(self.conn, self.session, "yarn_return")  # cost stays off the form without the right (PD-39)
        for key in ("rate_per_lb", "amount"):
            self.show_summary(key, key not in gone)
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)

    def print_challan(self, to_pdf: Path | None = None) -> None:
        data = queries.return_challan(self.conn, self.session, self.doc_id) if self.doc_id else None
        if data is None:
            self.message.setText("This entry is cancelled")
            return
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, challan.return_html)
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")


class ProcessIssuePage(DocumentPage):
    """Cloth to a printer or packer (Part 7 §3.1); prints the Processing Challan, never a gatepass (OQ-10)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["process_issue"], **kw)
        self.pick_btn = QPushButton("Pick cloth...")
        self.pick_btn.clicked.connect(lambda: self.pick_cloth())
        self.print_btn = QPushButton("Print challan")
        self.print_btn.clicked.connect(lambda: self.print_challan())
        for button in (self.pick_btn, self.print_btn):
            self.buttons.addWidget(button)
        self._set_mode()

    def _options(self, keep: list[str]) -> list[tuple[str, str]]:
        kind = self.form.field("process_type_id").value()
        row = self.conn.execute("SELECT input_stages FROM process_type WHERE id=?", (kind,)).fetchone()
        return queries.cloth_to_send(self.conn, json.loads(row[0]) if row else None, keep)

    def _offer(self, keep: list[str] | None = None) -> None:
        assert self.grid
        chosen = [x["item_id"] for x in self.grid.lines() if x.get("item_id")]
        self.grid.model.columns[0].options[:] = self._options(chosen + (keep or []))

    def _preview(self) -> None:
        if not self._busy and self.grid:
            self._offer()
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if self.grid:
            self._offer([x["item_id"] for x in (data or {}).get("lines") or []])

    def pick(self, item_ids: list[str]) -> None:
        """Add one line for each item that is not on the list yet."""
        assert self.grid
        there = {x.get("item_id") for x in self.grid.lines()}
        for item_id in item_ids:
            if item_id not in there:
                self.grid.add_line({"item_id": item_id})

    def pick_cloth(self) -> None:
        """Tick the thans and printed lots to send."""
        dialog = QDialog(self)
        dialog.setWindowTitle("Pick cloth to send")
        layout = QVBoxLayout(dialog)
        listing = QListWidget()
        for item_id, words in self._options([]):
            entry = QListWidgetItem(words, listing)
            entry.setData(Qt.ItemDataRole.UserRole, item_id)
            entry.setCheckState(Qt.CheckState.Unchecked)
        layout.addWidget(listing)
        kinds = QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel
        buttons = QDialogButtonBox(kinds)
        buttons.accepted.connect(dialog.accept)
        buttons.rejected.connect(dialog.reject)
        layout.addWidget(buttons)
        dialog.resize(480, 520)
        if dialog.exec():
            entries = [listing.item(n) for n in range(listing.count())]
            self.pick([x.data(Qt.ItemDataRole.UserRole) for x in entries if x.checkState() == Qt.CheckState.Checked])

    def show_values(self, data: dict[str, Any]) -> None:
        super().show_values(data)
        sent = data.get("than_count") or 0
        here = queries.grey_thans_in_stock(self.conn)
        before, after = (here + sent, here) if self.doc_id else (here, here - sent)
        self.extra_info.setText(f"Grey stock before: {before} thans · after: {after} thans")

    def _set_mode(self) -> None:
        super()._set_mode()
        gone = hidden(self.conn, self.session, "process_issue")  # cost stays off the form without the right
        for key in ("cost_sent", "expected_low", "expected_bill"):
            self.show_summary(key, key not in gone)
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)

    def print_challan(self, to_pdf: Path | None = None) -> None:
        data = queries.processing_challan(self.conn, self.session, self.doc_id) if self.doc_id else None
        if data is None:
            self.message.setText("This entry is cancelled")
            return
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, challan.processing_html)
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")


class ProcessReceiptPage(DocumentPage):
    """Cloth back from a printer or packer (Part 7 §3.2), with what is still there shown as it is typed."""

    _saved: dict[str, Any] | None = None

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["process_receipt"], **kw)

    def _offer(self) -> None:
        keep = (self._saved or {}).get("quality_id")
        widget: Any = self.form.field("quality_id")
        chosen = widget.value()
        widget.set_options(queries.issue_qualities(self.conn, self.form.field("issue_id").value(), keep=keep))
        widget.set_value(chosen)

    def _preview(self) -> None:
        if not self._busy:
            was, self._busy = self._busy, True
            self._offer()
            self._busy = was
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        self._saved = data
        was, self._busy = self._busy, True
        widget: Any = self.form.field("quality_id")
        issue_id = (data or {}).get("issue_id") or self.form.field("issue_id").value()
        keep = (data or {}).get("quality_id")
        widget.set_options(queries.issue_qualities(self.conn, issue_id, keep=keep))
        if keep:
            widget.set_value(keep)
        self._busy = was

    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        data = self.service.get(doc_id)["data"]
        self._busy = True
        # left blank where it only follows the rate, so it keeps following what is received
        if data.get("bill") in (data.get("expected_bill"), None) or (data.get("bill") == "0" and not data["close"]):
            self.form.field("bill").set_value(None)
        if not data.get("claim_loss"):
            self.form.field("claim_amount").set_value(None)
        self._busy = False
        self._preview()

    def _set_mode(self) -> None:
        super()._set_mode()
        gone = hidden(self.conn, self.session, "process_receipt")  # cost stays off the form without the right
        for key in ("expected_bill", "bill", "claim_amount", "cost_per_meter", "cost_per_unit"):
            self.show_summary(key, key not in gone)


class InhousePackingPage(DocumentPage):
    """Packing inside the factory (Part 7 §3.3): the cloth taken in one grid, the packers in a second."""

    packers: LineGrid | None = None  # not there while the base class builds the form

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["inhouse_packing"], **kw)
        columns = [
            Column("employee_id", "Packer", "dropdown", options=queries.choices(conn, "employees")),
            Column("pieces", "Pieces", "number", total=True),
        ]
        self.packers = LineGrid(columns)
        self.packers.set_help(ScreenHelp(conn, session, "inhouse_packing"))
        self.packers.setMinimumHeight(140)
        layout: Any = self.box.layout()
        assert self.grid
        layout.insertWidget(layout.indexOf(self.grid) + 1, self.packers)
        self.packers.model.totals_changed.connect(self._preview)
        if not is_on(conn, "multi_unit_packed"):  # pieces only: nothing to choose
            self.form.field("output_unit").setEnabled(False)
        self._set_mode()

    def _options(self, keep: list[str]) -> list[tuple[str, str]]:
        return queries.cloth_to_send(self.conn, None, keep)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if self.grid:
            chosen = [x["item_id"] for x in self.grid.lines() if x.get("item_id")]
            chosen += [x["item_id"] for x in (data or {}).get("lines") or []]
            self.grid.model.columns[0].options[:] = self._options(chosen)

    def data(self) -> dict[str, Any]:
        values = super().data()
        if self.packers:
            values["packers"] = self.packers.lines()
        return values

    def new(self) -> None:
        if self.packers:
            self.packers.model.clear()
        super().new()

    def load(self, doc_id: str) -> None:
        if self.packers:
            self.packers.model.clear()
        super().load(doc_id)
        if self.packers:
            self._busy = True
            for row in self.service.get(doc_id)["data"].get("packers") or []:
                self.packers.add_line({"employee_id": row["employee_id"], "pieces": Decimal(row["pieces"])})
            self._busy = False
            self._preview()

    def _set_mode(self) -> None:
        super()._set_mode()
        gone = hidden(self.conn, self.session, "inhouse_packing")  # cost stays off the form without the right
        for key in ("cloth_cost", "cost_per_meter", "cost_per_unit"):
            self.show_summary(key, key not in gone)
        if self.packers:
            self.packers.setVisible("employee_id" not in gone)


class UnpackPage(DocumentPage):
    """Packed goods opened or packed again (Part 7 §3.4)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["unpack"], **kw)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if self.grid:
            self.grid.model.columns[0].options[:] = queries.choices(self.conn, "employees")

    def _set_mode(self) -> None:
        super()._set_mode()
        gone = hidden(self.conn, self.session, "unpack")  # cost stays off the form without the right
        for key in ("cost_per_meter", "cost_per_unit"):
            self.show_summary(key, key not in gone)


class WasteDisposalPage(DocumentPage):
    """What happens to waste (Part 8 §4.5)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["waste_disposal"], **kw)


class OpeningStockPage(QTabWidget):
    """Opening Stock, Owner only (Part 8 §4.9). Parties, accounts and workers carry their openings on the master."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__()
        if session.role != "owner":
            self.addTab(QLabel("Only the Owner enters opening stock."), "Opening Stock")
            return
        for name, title in (
            ("opening_yarn", "1. Yarn"),
            ("opening_beams", "2. Beams"),
            ("opening_than", "3a. Grey Cloth"),
            ("opening_lot", "3b. Printed, Packed, Fents"),
            ("opening_waste", "4. Waste"),
        ):
            self.addTab(DocumentPage(conn, session, SPECS[name], **kw), title)
        # the remaining steps of Part 8 §4.9 are fields of the masters (FIN-17, BR-81)
        for title, where in (
            ("5. Parties and Bills", "Type each opening balance on the party in Masters > Parties. Enter open bills "
             "and invoices with their own dates in Finance > Manual Ledger and Purchase Bill."),
            ("6. Cash and Bank", "Type each opening balance on the account in Masters > Cash and Bank Accounts."),
            ("7. Workers", "Type each advance or unpaid wage on the worker in Masters > Employees. Beams already on a "
             "loom: enter them in step 2, then load them. Cloth at a processor: enter it in step 3, then send it."),
        ):  # fmt: skip
            label = QLabel(where)
            label.setWordWrap(True)
            self.addTab(label, title)


class _ItemPage(DocumentPage):
    """A page whose lines pick from the books."""

    source = ""

    def __init__(self, conn: sqlite3.Connection, session: Session, doc_type: str, **kw: Any) -> None:
        super().__init__(conn, session, SPECS[doc_type], **kw)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if not self.grid:
            return
        options = sales.choices(self.conn, self.source)
        known = {key for key, _ in options}
        saved = [x.get("item") for x in [*self.grid.lines(), *((data or {}).get("lines") or [])]]
        options += [(v, sales.saved_choice(self.conn, v)) for v in saved if v and v not in known]
        self.grid.model.columns[0].options[:] = options


class _PrintedPage(_ItemPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, doc_type: str, **kw: Any) -> None:
        super().__init__(conn, session, doc_type, **kw)
        self.print_btn = QPushButton("Print")
        self.print_btn.clicked.connect(lambda: self.print_document())
        self.buttons.addWidget(self.print_btn)
        self.print_btn.setVisible(False)

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)

    def print_document(self, to_pdf: Path | None = None) -> None:
        data = sales.printable(self.conn, self.doc_id) if self.doc_id else None
        if data is None:
            self.message.setText("This entry is cancelled")
            return
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, challan.sale_html)


class SalesInvoicePage(_PrintedPage):
    source = "sale_items"

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, "sales_invoice", **kw)
        self.collect_btn = QPushButton("Save, buyer collects now")  # CC-44: the gatepass opens straight after
        self.collect_btn.clicked.connect(self.collect_now)
        self.buttons.addWidget(self.collect_btn)
        if self.grid:
            self.grid.model.totals_changed.connect(self._quality_panel)

    def _quality_panel(self) -> None:
        """The quality of the first cloth line (MS-04, BR-83)."""
        grid = getattr(self, "grid", None)  # the form can change before the grid exists
        for line in grid.lines() if grid else []:
            kind, _, item = str(line.get("item") or "").partition("|")
            if kind in sales.CLOTH and item:
                try:
                    self.quality_info.show_quality(sales.item_info(self.conn, kind, item)["quality_id"])
                except DomainError:
                    break
                return
        self.quality_info.show_quality(None)

    def collect_now(self) -> None:
        self.last_saved = ""
        self.save()
        open_gatepass = getattr(self.window(), "collect_now", None)
        if self.last_saved and open_gatepass:
            open_gatepass(self.last_saved)

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "collect_btn"):
            self.collect_btn.setVisible(self.doc_id is None and is_on(self.conn, "dispatch_gatepass"))


class OtherSalePage(_PrintedPage):
    source = "other_items"

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, "other_sale", **kw)


class _GatepassEntry(_PrintedPage):
    source = "dispatch_items"


class DispatchPage(QTabWidget):
    """The gatepass, and the guard's Left Gate tick (Part 9 §5.2)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__()
        pages = (
            (_GatepassEntry(conn, session, "dispatch_gatepass", **kw), "Gatepass"),
            (DocumentPage(conn, session, SPECS["gate_left"], **kw), "Left Gate"),
        )
        for page, title in pages:
            self.addTab(page, title)
        self.currentChanged.connect(lambda i: pages[i][0].reload())


class SalesReturnPage(_ItemPage):
    source = "return_items"

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, "sales_return", **kw)


class JobDeliveryPage(DocumentPage):
    """The client's cloth back with its conversion bill (Part 9 §5.5)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["job_work_delivery"], **kw)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if self.grid:
            saved = [x["than_id"] for x in (data or {}).get("lines") or []]
            options = dict(queries.choices(self.conn, "client_thans"))
            for than_id in saved:
                options |= dict(queries.choices(self.conn, "client_thans", keep=than_id))
            self.grid.model.columns[0].options[:] = options.items()


class ThanToolPage(DocumentPage):
    """Regrade, split or fent a than (Part 8 §4.6)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["than_tool"], **kw)


class UseChangePage(DocumentPage):
    """Yarn between the Tana and Bana stores (Part 8 §4.7)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["use_change"], **kw)


class DirectBeamPage(DocumentPage):
    """Beams from a job work client, or bought ready (§2.5)."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["direct_beam"], **kw)

    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        data = self.service.get(doc_id)["data"]
        rate, amount = data.get("rate"), data.get("amount")
        if rate and amount and Decimal(rate) * len(data["beams_in"]) == Decimal(amount):
            self.form.field("amount").set_value(None)  # left blank, so it follows the rate and the beams

    def _set_mode(self) -> None:
        super()._set_mode()
        gone = hidden(self.conn, self.session, "direct_beam")  # cost stays off the form without the right (PD-39)
        self.show_summary("amount", "amount" not in gone)


class ClientBeamsPage(DocumentPage):
    """Legacy (ADR-0004): client beams are now a Direct Beam Receipt. A saved entry is still read and cancelled."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["client_beams"], **kw)

    def _set_mode(self) -> None:
        super()._set_mode()
        if not (is_on(self.conn, "legacy_client_beams") and is_on(self.conn, "direct_beam_receipt")):
            self.save_btn.hide()
            self.new_btn.hide()


class SizingInputPage(DocumentPage):
    """Several lots on one order, and the Sizing Challan of the saved entry."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        spec = SPECS["sizing_input"]
        # the lot list is this page's own: it is refilled from the books
        columns = (replace(spec.columns[0], options=[]), *spec.columns[1:])
        super().__init__(conn, session, replace(spec, columns=columns), **kw)
        self.print_btn = QPushButton("Print challan")
        self.print_btn.clicked.connect(lambda: self.print_challan())
        self.buttons.addWidget(self.print_btn)
        self._set_mode()

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        saved = [x["lot_id"] for x in self.lines_of(data)] if data else []
        options = {k: v for keep in saved or [None] for k, v in queries.choices(self.conn, "tana_lots", keep=keep)}
        self.spec.columns[0].options[:] = options.items()

    def lines_of(self, data: dict[str, Any]) -> list[dict[str, Any]]:
        out = []
        for line in data.get("lines") or [data]:  # a version 2 entry has its one lot in the header
            bags = Decimal(line.get("bags") or 0)
            weight = None if line.get("weight") is None else Decimal(line["weight"])  # a field rule may hide it
            lot = self.conn.execute("SELECT lbs_per_bag FROM yarn_lot WHERE id=?", (line["lot_id"],)).fetchone()
            whole = lot is not None and weight == bags * Decimal(lot[0])  # stays blank, so it follows the bags
            out.append({"lot_id": line["lot_id"], "bags": bags or None, "weight": None if whole else weight})
        return out

    def show_values(self, data: dict[str, Any]) -> None:
        super().show_values(data)
        self._summary["count"].setText(str(data.get("count") or ""))

    def challan_data(self) -> dict[str, Any] | None:
        return queries.sizing_challan(self.conn, self.session, self.doc_id) if self.doc_id else None

    def print_challan(self, to_pdf: Path | None = None) -> None:
        if not self.doc_id:
            return
        data = self.challan_data()
        if data is None:
            self.message.setText("This entry is cancelled")
            return
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data)
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")


class WasteSalePage(DocumentPage):
    """Legacy (ADR-0004): while its switch is off a saved sale can only be read, printed and cancelled."""

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["waste_sale"], **kw)
        self.print_btn = QPushButton("Print")
        self.print_btn.clicked.connect(lambda: self.print_slip())
        self.buttons.addWidget(self.print_btn)
        self._set_mode()

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)
        if not is_on(self.conn, "legacy_waste_sale"):
            self.save_btn.hide()
            self.new_btn.hide()

    def print_slip(self, to_pdf: Path | None = None) -> None:
        if not self.doc_id:
            return
        data = queries.waste_slip(self.conn, self.session, self.doc_id)
        if data is None:
            self.message.setText("This entry is cancelled")
            return
        printer = challan.printer_for(to_pdf)
        if to_pdf is None and not QPrintDialog(printer, self).exec():
            return
        challan.draw(printer, data, challan.waste_html)
        if to_pdf is None and printer.printerState() == QPrinter.PrinterState.Error:
            self.message.setText("The printer could not be used")


def _sizing_alert_text(conn: sqlite3.Connection) -> str:
    late = queries.sizing_alerts(conn, date.today())
    orders = ", ".join(f"{a['doc_no']} {a['party_name']} ({a['days']} days)" for a in late)
    return f"Sizing orders open too long: {orders}" if late else ""


class SizingOutputPage(DocumentPage):
    """The close box follows the beams received until the person ticks it (BR-24). Old orders are listed (CC-06)."""

    _close_chosen = False

    def __init__(self, conn: sqlite3.Connection, session: Session, spec: Spec, **kw: Any) -> None:
        super().__init__(conn, session, spec, **kw)
        box: Any = self.form.field("close")
        box.editor.pressed.connect(self._chose_close)  # before the toggle; not fired by values the page sets
        self._show_alerts()

    def _chose_close(self) -> None:
        self._close_chosen = True

    def new(self) -> None:
        self._close_chosen = False
        super().new()
        self._show_alerts()

    def reload(self) -> None:
        super().reload()
        self._show_alerts()

    def data(self) -> dict[str, Any]:
        values = super().data()
        if self.doc_id is None and not self._close_chosen:
            values["close"] = None  # the service decides
        return values

    def show_values(self, data: dict[str, Any]) -> None:
        super().show_values(data)
        self.form.field("close").set_value(data.get("close"))  # show_values runs with previews held off

    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        data = self.service.get(doc_id)["data"]
        if data.get("bill") == data.get("expected_bill"):
            self.form.field("bill").set_value("")
        if data.get("claim_amount") in ("0", data.get("claim_expected")):
            self.form.field("claim_amount").set_value("")

    def _show_alerts(self) -> None:
        self.extra_info.setText(_sizing_alert_text(self.conn))


class BeamLoadingPage(DocumentPage):
    _weavers_of: str | None = None  # the loom whose weavers fill the form

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["beam_loading"], **kw)
        self.finish_btn = QPushButton("Beam Finished")
        self.finish_btn.clicked.connect(self.finish_beam)
        self.buttons.addWidget(self.finish_btn)
        self.entry_buttons: dict[str, QPushButton] = {}
        for doc_type in ("beam_transfer", "bana_issue"):
            button = QPushButton(TYPES[doc_type].title)
            button.clicked.connect(lambda _=False, doc_type=doc_type: self.open_entry(doc_type))
            self.buttons.addWidget(button)
            self.entry_buttons[doc_type] = button
        self._set_mode()

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "finish_btn"):
            self.finish_btn.setVisible(self.doc_id is not None and self.can_add)  # PD-16
        if hasattr(self, "entry_buttons"):
            self.entry_buttons["bana_issue"].setVisible(not is_on(self.conn, "daily_production"))  # BR-34

    def load(self, doc_id: str) -> None:
        """A transfer or bana issue opened from elsewhere (Movement History) has its own form."""
        doc_type = self.service.get(doc_id)["doc_type"]
        if doc_type in self.entry_buttons:
            self.open_entry(doc_type, doc_id=doc_id)
        else:
            super().load(doc_id)

    def open_entry(self, doc_type: str, *, doc_id: str | None = None) -> None:
        dialog = loom_entry(self, self.conn, self.session, doc_type, doc_id=doc_id, changed=self.changed)
        dialog.exec()
        self.reload()

    def _preview(self) -> None:
        if not self._busy:
            self._offer_weavers()
        super()._preview()

    def _offer_weavers(self) -> None:
        """A new load starts with the loom's weavers (Part 6 §2.6); what is then ticked is kept."""
        loom_id = self.form.field("loom_id").value()
        if self.doc_id is not None or loom_id == self._weavers_of:
            return
        self._weavers_of = loom_id
        row = self.conn.execute("SELECT * FROM loom WHERE id=?", (loom_id,)).fetchone()
        was, self._busy = self._busy, True
        self.form.field("weavers").set_value(masters.loom_weavers(self.conn, dict(row)) if row else {})
        self._busy = was

    def new(self) -> None:
        self._weavers_of = None
        super().new()

    def finish_beam(self) -> None:
        load_id = self.doc_id
        if not load_id:
            return
        on = max(date.today(), date.fromisoformat(self.service.get(load_id)["doc_date"]))
        asked = self.ask_beam_end()
        if asked is None:
            return
        data = {"date": on, "load_id": load_id, "beam_end": asked[0], "last_than_crosses": asked[1]}
        data = {k: v for k, v in data.items() if k not in self._finish_levels()}

        def action() -> str:
            try:
                self.service.save("beam_finish", data)
            except NeedsConfirmation as warned:
                if not self.confirm(warned.warnings):
                    return ""
                self.service.save("beam_finish", data, accept_warnings=True)
            return "Beam finished"

        self.run(action)

    def _finish_levels(self) -> dict[str, str]:
        return Locks(self.conn, self.session, "beam_finish", None).levels

    def ask_beam_end(self) -> tuple[str, bool] | None:
        help = ScreenHelp(self.conn, self.session, "beam_finish")
        dialog = BeamEndDialog(self, levels=self._finish_levels(), help=help)
        return dialog.values() if dialog.exec() == QDialog.DialogCode.Accepted else None


class BeamEndDialog(QDialog):
    """Before Beam Finished: the last than, and where the unwoven yarn goes (PRD Part 6 §2.6, CC-10)."""

    def __init__(
        self,
        parent: QWidget | None = None,
        *,
        levels: Mapping[str, str] | None = None,
        help: ScreenHelp | None = None,
    ) -> None:
        super().__init__(parent)
        self.setWindowTitle("Beam Finished")
        layout = QVBoxLayout(self)
        layout.addWidget(QLabel("Doff the last than first (Operations > Doffing)."))
        yarn_label = QLabel("Yarn left on the beam:")
        layout.addWidget(yarn_label)
        self.beam_end = QComboBox()
        self.beam_end.addItem("Waste", "waste")
        self.beam_end.addItem("Reusable beam-end yarn (Tana store)", "reuse")
        layout.addWidget(self.beam_end)
        self.crosses = QCheckBox("The last than runs onto the next beam")
        layout.addWidget(self.crosses)
        self.help_buttons: dict[str, QToolButton] = {}
        if help:
            spots: tuple[tuple[str, str, QWidget, QWidget], ...] = (
                ("beam_end", "Yarn left on the beam", self.beam_end, yarn_label),
                ("last_than_crosses", "Last than crosses", self.crosses, self.crosses),
            )
            for name, text, widget, after in spots:
                button = help.button(name, text)
                if button:
                    layout.insertWidget(layout.indexOf(after) + 1, button)
                    help.attach(widget, name, text)
                    help.refresh(name, button, widget)
                    self.help_buttons[name] = button
        rules = levels or {}
        for name, widgets in (("beam_end", (yarn_label, self.beam_end)), ("last_than_crosses", (self.crosses,))):
            for widget in widgets:
                widget.setHidden(rules.get(name) == "hidden")
                widget.setEnabled(rules.get(name) != "view")
        buttons = QDialogButtonBox(QDialogButtonBox.StandardButton.Ok | QDialogButtonBox.StandardButton.Cancel)
        buttons.accepted.connect(self.accept)
        buttons.rejected.connect(self.reject)
        layout.addWidget(buttons)

    def values(self) -> tuple[str, bool]:
        return str(self.beam_end.currentData()), self.crosses.isChecked()


def _offer_beams(
    page: DocumentPage, loom_id: str | None, keep: str | None = None, name: str = "beam_id",
    query: Callable[..., list[tuple[str, str]]] = queries.beams_on,
) -> None:  # fmt: skip
    """Only the beams on this loom (or, for `previous_beams`, the ones just before them)."""
    widget: Any = page.form.field(name)
    options = query(page.conn, loom_id, keep=keep)
    if [widget.editor.itemData(i) for i in range(widget.editor.count())] != [k for k, _ in options]:
        was, page._busy = page._busy, True
        chosen = widget.value()
        widget.set_options(options)
        widget.set_value(chosen)
        page._busy = was


class ProductionEntryPage(DocumentPage):
    _saved_lot: str | None = None
    _saved_beam: str | None = None
    doc_type = "production"

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS[self.doc_type], **kw)

    def _offer_lots(self, loom_id: str | None) -> None:
        """Only lots the beam on this loom can take (CC-12)."""
        widget: Any = self.form.field("bana_lot_id")
        beam_id = self.form.field("beam_id").value()
        options = queries.bana_lots_for(self.conn, loom_id, keep=self._saved_lot, beam_id=beam_id)
        if [widget.editor.itemData(i) for i in range(widget.editor.count())] != [k for k, _ in options]:
            was, self._busy = self._busy, True
            chosen = widget.value()
            widget.set_options(options)
            widget.set_value(chosen)
            self._busy = was

    def _preview(self) -> None:
        if not self._busy:
            loom_id = self.form.field("loom_id").value()
            _offer_beams(self, loom_id, self._saved_beam)
            self._offer_lots(loom_id)
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if any(f.name == "shift" for f in self.spec.fields):
            self._offer_shifts(data)
        self._saved_lot = data.get("bana_lot_id") if data else None
        self._saved_beam = data.get("beam_id") if data else None
        _offer_beams(self, data.get("loom_id") if data else None, self._saved_beam)
        if data:
            self.form.field("beam_id").set_value(self._saved_beam)
        self._offer_lots(data.get("loom_id") if data else None)

    def _offer_shifts(self, data: dict[str, Any] | None) -> None:
        widget: Any = self.form.field("shift")
        was, self._busy = self._busy, True
        chosen = data.get("shift") if data else widget.value()
        names = dict(masters.list_options(self.conn, "shift", chosen))
        hours = masters.shift_hours(self.conn, chosen)
        widget.set_options([(code, f"{names[code]} ({h} h)") for code, h in hours.items()])
        widget.set_value(chosen)
        self._busy = was

    def default_of(self, f: F) -> Any:
        if f.name == "date":
            return queries.work_date(self.conn, datetime.now())
        return super().default_of(f)


class BanaIssuePage(ProductionEntryPage):
    """The simple form used while Daily Production is off (BR-34). Lots and beams are offered as there."""

    doc_type = "bana_issue"


class BeamTransferPage(DocumentPage):
    _saved_beam: str | None = None

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["beam_transfer"], **kw)

    def _preview(self) -> None:
        if not self._busy:
            _offer_beams(self, self.form.field("loom_id").value(), self._saved_beam)
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        self._saved_beam = data.get("beam_id") if data else None
        _offer_beams(self, data.get("loom_id") if data else None, self._saved_beam)
        if data:
            self.form.field("beam_id").set_value(self._saved_beam)

    def default_of(self, f: F) -> Any:
        if f.name == "date":
            return queries.work_date(self.conn, datetime.now())
        return super().default_of(f)


def loom_entry(
    parent: QWidget,
    conn: sqlite3.Connection,
    session: Session,
    doc_type: str,
    *,
    loom_id: str | None = None,
    doc_id: str | None = None,
    changed: Callable[[], None] | None = None,
) -> QDialog:
    """Beam Transfer or Bana Issue to Loom, with its saved entries, from Beam Loading or a loom tile."""
    page_type = {"beam_transfer": BeamTransferPage, "bana_issue": BanaIssuePage}[doc_type]
    dialog = QDialog(parent)
    dialog.setWindowTitle(TYPES[doc_type].title)
    page = page_type(conn, session, changed=changed)
    QVBoxLayout(dialog).addWidget(page)
    dialog.page = page  # type: ignore[attr-defined]
    dialog.resize(1200, 650)
    if doc_id:
        page.load(doc_id)
    elif loom_id:
        page.form.field("loom_id").set_value(loom_id)
    return dialog


class DoffingPage(DocumentPage):
    _saved_beam: str | None = None
    _saved_prev: str | None = None

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["doffing"], **kw)
        self.print_btn = QPushButton("Print label")
        self.print_btn.clicked.connect(lambda: self.print_label())
        self.buttons.addWidget(self.print_btn)
        self._set_mode()
        self.form.changed.connect(self._show_grid)

    def default_of(self, f: F) -> Any:
        if f.name == "split_method":
            return read(self.conn, "earning_split_method")
        return super().default_of(f)

    def _show_grid(self) -> None:
        """The split is typed only for Manual %; otherwise the Shares row says what it is."""
        manual = self.form.field("split_method").value() == "manual"
        if self.grid:
            self.grid.setVisible(manual)
        self.form.set_visible("split_reason", manual)

    def show_values(self, data: dict[str, Any]) -> None:
        super().show_values(data)
        shares = data.get("shares") or []
        if self.grid and data.get("split_method") != "manual":  # what a switch to Manual % starts from
            self.grid.model.clear()
            for line in shares:
                self.grid.add_line({"employee_id": line["employee_id"], "pct": Decimal(line["pct"])})
        self.extra_info.setText(self._earnings_text(data, shares))

    def _earnings_text(self, data: dict[str, Any], shares: list[dict[str, Any]]) -> str:
        """One row per contract worker (§2.8), on a PC that may see pay."""
        if not (shares and is_on(self.conn, "contract_pay") and earnings.sees_pay(self.conn, self.session)):
            return ""
        loom = self.conn.execute("SELECT loom_type FROM loom WHERE id=?", (data.get("loom_id"),)).fetchone()
        ctx = Context(self.conn, self.session, "", "", date.fromisoformat(data["date"]), "", None)
        try:
            rows = earnings.doffing_earnings(
                ctx,
                {x["employee_id"]: Decimal(x["pct"]) for x in shares},
                Decimal(100),
                Decimal(data["meters"]),
                quality_id=data["quality_id"],
                grade=data["grade"],
                loom_type=loom[0] if loom else None,
            )
        except ValidationError, KeyError:
            return ""
        names = dict(self.conn.execute("SELECT id, name FROM employee").fetchall())
        return "\n".join(
            f"{names.get(x.employee_id, '?')}: {display(x.quantity)} m × {display(x.rate)} = {display(x.amount)}"
            for x in rows
        )

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "print_btn"):
            self.print_btn.setVisible(self.doc_id is not None)
        check = is_on(self.conn, "than_weight_check")
        self.form.set_visible("weight_kg", check)
        self.show_summary("measured_gsm", check)

    def _offer_all(self, loom_id: str | None) -> None:
        _offer_beams(self, loom_id, self._saved_beam)
        _offer_beams(self, loom_id, self._saved_prev, "prev_beam_id", queries.beams_before)

    def _preview(self) -> None:
        if not self._busy:
            self._offer_all(self.form.field("loom_id").value())
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        if self.grid:  # one list, shared with the cell editor
            self.grid.model.columns[0].options[:] = queries.choices(self.conn, "employees")
        self._show_grid()
        self._saved_beam = data.get("beam_id") if data else None
        self._saved_prev = data.get("prev_beam_id") if data else None
        self._offer_all(data.get("loom_id") if data else None)
        if data:
            self.form.field("beam_id").set_value(self._saved_beam)
            self.form.field("prev_beam_id").set_value(self._saved_prev)

    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        self._show_grid()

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


class ClientReturnPage(DocumentPage):
    """The client's yarn goes back (§2.10); opened from its Job Work Order."""

    _saved: dict[str, Any] | None = None

    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["client_yarn_return"], **kw)

    def open_for(self, order_id: str) -> None:
        self.new()
        self.form.field("order_id").set_value(order_id)

    def _offer(self) -> None:
        order_id = self.form.field("order_id").value()
        _offer_beams(self, order_id, (self._saved or {}).get("lot_id"), "lot_id", queries.client_lots)

    def _preview(self) -> None:
        if not self._busy:
            self._offer()
        super()._preview()

    def refresh_options(self, data: dict[str, Any] | None = None) -> None:
        super().refresh_options(data)
        self._saved = data
        if data:  # the list must hold the saved lot before the field is filled
            was, self._busy = self._busy, True
            widget: Any = self.form.field("lot_id")
            widget.set_options(queries.client_lots(self.conn, data.get("order_id"), keep=data.get("lot_id")))
            self._busy = was
        else:
            self._offer()


class JobOrderPage(DocumentPage):
    def __init__(self, conn: sqlite3.Connection, session: Session, **kw: Any) -> None:
        super().__init__(conn, session, SPECS["job_order"], **kw)
        self.return_btn = QPushButton("Return yarn to client")
        self.return_btn.clicked.connect(lambda: self.return_yarn())
        self.buttons.addWidget(self.return_btn)
        self._set_mode()

    def _set_mode(self) -> None:
        super()._set_mode()
        if hasattr(self, "return_btn"):
            self.return_btn.setVisible(self.doc_id is not None)

    def return_page(self, order_id: str) -> ClientReturnPage:
        page = ClientReturnPage(self.conn, self.session, changed=self.changed)
        page.open_for(order_id)
        return page

    def return_yarn(self) -> None:
        order_id = self.doc_id
        if order_id is None:
            return
        dialog = QDialog(self)
        dialog.setWindowTitle("Client Yarn Return")
        QVBoxLayout(dialog).addWidget(self.return_page(order_id))
        dialog.resize(1100, 600)
        dialog.exec()
        self.load(order_id)  # the reconciliation moved

    def default_of(self, f: F) -> Any:
        if f.name == "rate_basis":
            return f"pick_{read(self.conn, 'pick_rate_unit')}"
        return super().default_of(f)

    def load(self, doc_id: str) -> None:
        super().load(doc_id)
        basis = self.form.field("rate_basis")
        if basis.value() is None:  # an order saved before v3
            basis.set_value(f"pick_{read(self.conn, 'pick_rate_unit')}")
        report = queries.job_reconciliation(self.conn, doc_id) if self.service.get(doc_id)["status"] == "active" else {}
        if report:
            flag = "  OVER the allowed wastage" if report["over_allowed"] else ""
            self.extra_info.setText(
                f"Received {display(report['received'])} Pounds = in cloth {display(report['in_cloth'])} "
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
                             ("waste_source", ("waste",)), ("processed_lot_id", ("printed", "packed", "fents")),
                             ("issue_id", ("at_processor",)), ("item_id", ("at_processor",))):  # fmt: skip
            self.form.set_visible(name, place in places)

    def _preview(self) -> None:
        self._show_item()
        super()._preview()


class PaymentPage(DocumentPage):
    """Bills are listed with the amount suggested oldest first (FIN-06); the person may change it."""

    direction = "payable"  # Receive Payment is the same screen the other way round
    book = "payables"
    owed_text = "Payable to this party"
    sign = -1

    def __init__(self, conn: sqlite3.Connection, session: Session, *, spec: Spec | None = None, **kw: Any) -> None:
        self._filled: tuple[Any, ...] = ()
        self._ticked: str | None = None
        super().__init__(conn, session, spec or SPECS["payment"], **kw)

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
            bills = queries.open_bills(self.conn, party, date.today(), self.session, direction=self.direction)
            bills.sort(key=lambda b: b["id"] != self._ticked)
            for bill in bills:
                take = min(left, bill.get("balance", Decimal(0)))  # a hidden balance suggests nothing
                left -= take
                self.grid.add_line(
                    {"bill_id": bill["id"], "bill_no": bill["bill_no"], "bill_date": _day(bill["bill_date"]),
                     "balance": bill.get("balance"), "amount": take}
                )  # fmt: skip
        secret = "balance" in hidden(self.conn, self.session, self.book)
        owed = self.sign * queries.books.party_balance(self.conn, party) if party and not secret else None
        said = "" if owed is None else f"{self.owed_text}: {display(owed)}"
        self.extra_info.setText(f"{books_warning(self.conn, self.session)}\n{said}".strip())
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
            secret = {"total", "balance"} & hidden(self.conn, self.session, self.book)
            amount = Decimal(line["amount"]) if line.get("amount") else None
            out.append(
                {"bill_id": line["bill_id"], "amount": amount, "bill_no": bill["bill_no"],
                 "bill_date": _day(bill["bill_date"]), "balance": None if secret else bill["total"]}
            )  # fmt: skip
        return out


PAGES: dict[str, Callable[..., Any]] = {
    "operations.bora_entry": BoraPage,
    "operations.purchase_return": YarnReturnPage,
    "operations.direct_beam_receipt": DirectBeamPage,
    "operations.sizing_input": SizingInputPage,
    "operations.beam_loading": BeamLoadingPage,
    "operations.doffing": DoffingPage,
    "operations.job_work_orders": JobOrderPage,
    "processing.process_issue": ProcessIssuePage,
    "processing.process_receipt": ProcessReceiptPage,
    "processing.inhouse_packing": InhousePackingPage,
    "processing.unpack": UnpackPage,
    "inventory.opening_stock": OpeningStockPage,
    "sales.invoice": SalesInvoicePage,
    "sales.other_sales": OtherSalePage,
    "sales.dispatch_gatepass": DispatchPage,
    "sales.return": SalesReturnPage,
    "sales.job_work_delivery": JobDeliveryPage,
    "inventory.than_tools": ThanToolPage,
    "inventory.yarn_use_change": UseChangePage,
    "finance.make_payment": PaymentPage,
    "inventory.stock_adjustment": StockAdjustmentPage,
}
