"""How each document form is laid out. Presentation only: what is required or filled in is decided by the service.

`required` is marked with a red *, `auto` with "Auto" (filled in when left blank) and `when` with the case that
needs the field. A field not named in `sections` or `advanced` goes to the end of the last section, so a new field
is never lost from a form.
"""

from __future__ import annotations

from collections.abc import Mapping
from dataclasses import dataclass, field

_LB = "lbs"  # the field named after the stored unit code; people read "Pounds"


@dataclass(frozen=True)
class DocLayout:
    sections: tuple[tuple[str, tuple[str, ...]], ...]  # (title, field names), always open
    required: tuple[str, ...] = ()
    auto: tuple[str, ...] = ("date",)
    when: Mapping[str, str] = field(default_factory=dict)  # field -> "for cheques"
    advanced: tuple[str, ...] = ()  # optional and rare: closed until asked for
    advanced_title: str = "Advanced specifications"
    lines_note: str = ""  # what each line of the grid needs


def _doc(
    sections: tuple[tuple[str, str], ...],
    required: str = "",
    *,
    auto: str = "date",
    when: Mapping[str, str] | None = None,
    advanced: str = "",
    title: str = "Advanced specifications",
    lines: str = "",
) -> DocLayout:
    return DocLayout(
        tuple((heading, tuple(names.split())) for heading, names in sections),
        tuple(required.split()),
        tuple(auto.split()),
        when or {},
        tuple(advanced.split()),
        title,
        lines,
    )


_SALE = _doc(
    (
        ("Sale", "date party_id delivery_address"),
        ("Money", "discount freight other_charges received_now received_into"),
        ("Transport and notes", "vehicle_no driver_name notes"),
    ),
    "party_id",
    when={"received_into": "if received"},
    advanced="override_reason",
    title="Credit limit override",
    lines="Add at least one line. Choose the Item. An empty quantity takes all of it.",
)

_CHEQUE = {"cheque_no": "for cheques", "cheque_date": "for cheques"}

LAYOUTS: dict[str, DocLayout] = {
    "bora_entry": _doc(
        (
            ("Purchase", "date party_id owner order_id invoice_no"),
            ("Payment and transport", "paid_now paid_from vehicle_no driver_name claim_supplier notes"),
        ),
        "party_id",
        when={"paid_from": "if paid now"},
        advanced="driver_phone credit_days",
        title="Driver phone and credit days",
        lines="Add at least one yarn line: Yarn Type, Count, Use, Bags, Pounds/Bag and a rate.",
    ),
    "yarn_return": _doc(
        (
            ("Return", f"date party_id entry_id lot_id bags {_LB} return_reason"),
            ("Transport", "vehicle_no driver_name"),
        ),
        "entry_id lot_id return_reason",
        auto=f"date {_LB}",
    ),
    "sizing_input": _doc(
        (
            ("Order", "date party_id quality_id order_id"),
            ("Beams and rate", "ends beam_length beams rate rate_basis"),
            ("Transport", "vehicle_no driver_name"),
        ),
        "party_id quality_id beam_length beams",
        auto="date ends rate rate_basis",
        lines="Add the Tana yarn lots sent, with the bags of each.",
    ),
    "sizing_output": _doc(
        (
            ("Receipt", "date input_id returned close"),
            ("Bill", "bill due_date"),
            ("Shortage and transport", "claim_unreturned claim_amount vehicle_no"),
        ),
        "input_id",
        auto="date close bill due_date claim_amount",
        lines="One line per beam received: Beam No, Length and Weight.",
    ),
    "direct_beam": _doc(
        (
            ("Receipt", "date party_id owner order_id quality_id"),
            ("Price and transport", "rate amount vehicle_no driver_name"),
        ),
        "party_id quality_id",
        auto="date owner amount",
        lines="One line per beam: Beam No and Length.",
    ),
    "client_beams": _doc(
        (("Receipt", "date party_id quality_id order_id vehicle_no"),),
        "party_id quality_id",
        lines="One line per beam: Beam No and Length.",
    ),
    "beam_loading": _doc(
        (("Loading", "date loom_id beam_id fitter_id"), ("Weavers", "weavers")),
        "loom_id beam_id",
        auto="date weavers",
    ),
    "beam_transfer": _doc(
        (("Move", "date loom_id beam_id to_loom_id move_reason"),),
        "loom_id to_loom_id move_reason",
    ),
    "bana_issue": _doc(
        (("Bana issue", "date loom_id beam_id bana_lot_id bana_lbs"),),
        "loom_id bana_lot_id bana_lbs",
    ),
    "production": _doc(
        (
            ("Loom and shift", "date shift loom_id beam_id weaver_id"),
            ("Output", "pick_counter meters"),
            ("Bana and stoppage", "bana_lot_id bana_lbs stop_min stop_reason"),
        ),
        "shift loom_id",
        auto="date weaver_id meters",
        when={"bana_lot_id": "with Bana", "pick_counter": "or Meters"},
    ),
    "doffing": _doc(
        (
            ("Than", "date loom_id beam_id meters grade weight_kg fault_notes"),
            ("Weaver shares", "split_method split_reason"),
        ),
        "loom_id meters",
        auto="date grade split_method",
        when={"split_reason": "for a 0 share"},
        advanced="prev_beam_id prev_meters",
        title="Than that crosses a beam change",
    ),
    "earning_adjustment": _doc(
        (("Adjustment", "date employee_id amount adjust_reason linked_id notes"),),
        "employee_id amount adjust_reason",
    ),
    "attendance": _doc((("Day", "date"),), lines="One line per worker: Status, times and overtime."),
    "salary_sheet": _doc((("Sheet", "month"),), "month", auto=""),
    "contract_sheet": _doc(
        (("Sheet", "date period_from period_to"),), "period_from period_to", auto="date period_from period_to"
    ),
    "advance": _doc(
        (("Advance", "date employee_id advance_type amount paid_from"), ("Recovery", "recovery_plan instalment notes")),
        "employee_id amount paid_from",
        auto="date recovery_plan",
        when={"instalment": "for instalments"},
    ),
    "advance_write_off": _doc((("Write-off", "date advance_id write_off_reason"),), "advance_id write_off_reason"),
    "final_settlement": _doc(
        (
            ("Leaving worker", "date employee_id days_present ot_hours bonus"),
            ("Deductions and payment", "other_deduction deduction_reason received paid_from notes"),
        ),
        "date employee_id",
        auto="days_present",
        when={"deduction_reason": "if deducted", "paid_from": "if money moves", "write_off_reason": "if written off"},
        advanced="write_off write_off_reason",
        title="Write off a balance",
    ),
    "pay_worker": _doc(
        (("Payment", "date employee_id paid_from amount"), ("Deduction", "other_deduction deduction_reason notes")),
        "employee_id paid_from",
        auto="date amount",
        when={"deduction_reason": "if deducted"},
    ),
    "loom_state": _doc(
        (("Loom status", "date time loom_id state stop_reason notes"),),
        "time loom_id state",
        auto="date time",
        when={"stop_reason": "if not Running"},
    ),
    "job_order": _doc(
        (
            ("Order", "date party_id quality_id meters"),
            ("Terms", "rate rate_basis wastage_pct processing_allowed closed notes"),
        ),
        "party_id quality_id meters rate",
        auto="date rate_basis wastage_pct",
    ),
    "process_issue": _doc(
        (
            ("Issue", "date process_type_id party_id expected_back"),
            ("What to make", "design_id colour_way packing_spec_id"),
            ("Charge and transport", "rate rate_basis vehicle_no driver_name notes"),
        ),
        "process_type_id party_id",
        auto="date rate rate_basis",
        lines="Choose the thans or lots sent. Empty meters sends all of it.",
    ),
    "process_receipt": _doc(
        (
            ("Receipt", "date issue_id quality_id"),
            ("Output", "good rejected returned fents packing_spec_id close"),
            ("Bill", "bill bill_no due_date"),
            ("Claim and notes", "claim_loss claim_amount notes"),
        ),
        "issue_id",
        auto="date quality_id bill due_date claim_amount",
    ),
    "inhouse_packing": _doc(
        (
            ("Packing", "date packing_spec_id piece_length_m pieces_per_pack pieces output_unit"),
            ("Offcuts, material and notes", "fents material_cost carton_nos notes"),
        ),
        "piece_length_m pieces",
        auto="date piece_length_m pieces_per_pack output_unit",
        lines="Choose the thans or lots to pack. Empty meters takes all of it.",
    ),
    "unpack": _doc(
        (
            ("Unpack", "date lot_id units unpack_reason repack"),
            ("Repacking", "piece_length_m pieces fents material_cost notes"),
        ),
        "lot_id units unpack_reason",
        when={"piece_length_m": "if repacking", "pieces": "if repacking"},
    ),
    "waste_disposal": _doc(
        (
            ("Waste", f"date waste_source owner {_LB} action"),
            ("Details", "party_id rate reuse_lot_id disposal_reason notes"),
        ),
        f"waste_source {_LB} action",
        when={
            "party_id": "sell, give or return",
            "rate": "for Sell",
            "reuse_lot_id": "for Reuse",
            "disposal_reason": "give away, write off",
        },
    ),
    "opening_yarn": _doc(
        (("Opening yarn", "date owner party_id"),),
        when={"party_id": "for client yarn"},
        lines="One line per lot: Lot No, Count and Pounds.",
    ),
    "opening_beams": _doc(
        (("Opening beams", "date owner party_id quality_id"),),
        "quality_id",
        when={"party_id": "for client beams"},
        lines="One line per beam on hand.",
    ),
    "opening_than": _doc(
        (("Opening grey cloth", "date owner party_id quality_id"),),
        "quality_id",
        when={"party_id": "for client cloth"},
        lines="One line per than: Than No, Meters and Grade.",
    ),
    "opening_lot": _doc(
        (("Opening processed goods", "date owner party_id quality_id kind piece_length_m"),),
        "quality_id kind",
        when={"party_id": "for client goods", "piece_length_m": "packed only"},
        lines="One line per lot: Lot No, Quantity and Grade.",
    ),
    "opening_waste": _doc(
        (("Opening waste", f"date owner party_id waste_source {_LB}"),),
        f"waste_source {_LB}",
        when={"party_id": "for client waste"},
    ),
    "sales_invoice": _SALE,
    "other_sale": _SALE,
    "dispatch_gatepass": _doc(
        (("Vehicle", "date vehicle_no driver_name driver_phone notes"),),
        "vehicle_no",
        advanced="driver_cnic transporter bilty_no packages loaded_by checked_by",
        title="Transporter and loading details",
        lines="Choose the items leaving. An empty quantity takes all of it.",
    ),
    "gate_left": _doc((("Gate", "date gatepass_id left_time"),), "gatepass_id left_time"),
    "sales_return": _doc(
        (("Return", "date return_reason settle account_id notes"),),
        "return_reason",
        when={"account_id": "for a refund"},
        lines="Choose the invoice items coming back. An empty quantity takes all of it.",
    ),
    "job_work_delivery": _doc(
        (("Delivery", "date order_id processing_charges credit_days vehicle_no notes"),),
        "order_id",
        auto="date processing_charges credit_days",
        lines="Choose the thans or lots delivered.",
    ),
    "than_tool": _doc(
        (("Than", "date tool than_id new_grade cut_loss tool_reason"),),
        "tool than_id tool_reason",
    ),
    "use_change": _doc(
        (("Change of use", f"date lot_id to_use {_LB} change_reason"),), f"lot_id to_use {_LB} change_reason"
    ),
    "client_yarn_return": _doc(
        (("Return to client", f"date order_id lot_id {_LB} return_reason vehicle_no"),), f"order_id lot_id {_LB}"
    ),
    "waste_sale": _doc(
        (
            ("Sale", "date party_id weight rate credit_days"),
            ("Payment and notes", "received_now received_into vehicle_no notes"),
        ),
        "party_id weight rate",
        auto="date credit_days",
        when={"received_into": "if received"},
    ),
    "stock_adjustment": _doc(
        (("Count", "date place lot_id than_id waste_source processed_lot_id issue_id item_id counted adjust_reason"),),
        "place counted adjust_reason",
    ),
    "payment": _doc(
        (
            ("Payment", "date party_id amount account_id"),
            ("How it was paid", "mode cheque_no cheque_date reference notes"),
        ),
        "party_id amount account_id",
        auto="date mode",
        when=_CHEQUE,
    ),
    "receipt": _doc(
        (
            ("Receipt", "date party_id amount account_id"),
            ("How it was received", "mode cheque_no cheque_date cheque_bank reference notes"),
        ),
        "party_id amount account_id",
        auto="date mode",
        when=_CHEQUE,
    ),
    "purchase_bill": _doc(
        (("Bill", "date party_id supplier_invoice_no head_id description amount"),),
        "party_id head_id amount",
        auto="date",
        advanced="for_month credit_days",
        title="Cost month and credit days",
    ),
    "cheque_status": _doc(
        (("Cheque", "date cheque_id status account_id bounce_charge notes"),),
        "cheque_id status",
        when={"account_id": "if deposited", "bounce_charge": "if bounced"},
    ),
    "ledger_entry": _doc((("Entry", "date party_id side amount entry_reason"),), "party_id side amount entry_reason"),
    "account_transfer": _doc(
        (("Transfer", "date account_id to_account_id amount notes"),), "account_id to_account_id amount"
    ),
    "cash_closing": _doc((("Closing", "date account_id counted notes"),), "account_id counted"),
    "expense": _doc(
        (("Expense", "date head_id amount paid_from description paid_to"), ("On credit", "party_id credit_days")),
        "head_id amount",
        when={"party_id": "if on credit"},
        advanced="for_month loom_id",
        title="Cost month and loom",
    ),
}
