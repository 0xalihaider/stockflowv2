"""Field Visibility registry (PRD Part 4 §4.2, Part 14 §10.3; ADR-0004 §2). Pure data and the rule order.

A field key is `<screen>.<field>`: the document type, master entity or list, then the data key. Every new screen
adds its keys here and in a new server migration (tests keep them complete and identical). The same keys serve
Field Help. Reading the effective state of a field: `services.field_service.effective`.
"""

from __future__ import annotations

from collections.abc import Collection, Mapping
from dataclasses import dataclass, field

LEVELS = ("editable", "view", "hidden")


@dataclass(frozen=True)
class FieldDef:
    key: str
    required: bool = False  # an entry cannot be saved without a value
    default: str = ""  # the safe default a required field takes when hidden; "" = there is none
    reveals: tuple[str, ...] = ()  # keys that would give this value away: hidden with it (§4.2 rule 4)
    flag: str = ""  # hidden by default without this permission flag (salary and pay fields)
    system: bool = False  # never hidden from anyone who can open the screen (§4.2 rule 3)


@dataclass(frozen=True)
class State:
    level: str  # editable, view or hidden
    source: str = "default"  # which decided: user, role, reveal or default
    ruled: bool = field(default=False, compare=False)  # the Owner's rule decided, not a shipped default

    @property
    def visible(self) -> bool:
        return self.level != "hidden"

    @property
    def editable(self) -> bool:
        return self.level == "editable"


@dataclass(frozen=True)
class _F:
    name: str
    required: bool = False
    default: str = ""
    reveals: tuple[str, ...] = ()
    flag: str = ""


def _req(name: str, default: str = "", reveals: tuple[str, ...] = ()) -> _F:
    return _F(name, True, default, reveals)


def _screen(screen: str, *fields: _F | str) -> list[FieldDef]:
    """A plain string is an optional or calculated field. Names in `reveals` without a dot are of this screen."""
    out = []
    for item in fields:
        f = _F(item) if isinstance(item, str) else item
        reveals = tuple(r if "." in r else f"{screen}.{r}" for r in f.reveals)
        out.append(FieldDef(f"{screen}.{f.name}", f.required, f.default, reveals, f.flag))
    return out


def _document(screen: str, *fields: _F | str) -> list[FieldDef]:
    """An entry screen: the system fields come with it."""
    system = [FieldDef(f"{screen}.{n}", system=True) for n in ("doc_no", "date", "status", "created_by")]
    return system + _screen(screen, *fields)


_BEAMS = (
    _req("beam_no"), _req("ends", "ordered_ends"), _req("length"), "weight", "yarn_lbs", "pickup_pct",
)  # fmt: skip

_ALL: list[FieldDef] = [
    FieldDef("bora_entry.weight_unit", system=True),  # without it a weight cannot be read
    *_document(
        "bora_entry",
        _req("party_id"), _req("owner", "own"), "order_id", "invoice_no", "vehicle_no", "driver_name", "driver_phone",
        _req("credit_days", "party_credit_days"), _req("paid_now", "zero"), "paid_from", "claim_supplier", "notes",
        "total_bags", "total_lbs", "short_excess_lbs", _F("bill_total", reveals=("yarn_stock.value",)),
        "claim_amount", "debit_note_no", "due_date", "gatepass_no",
        _req("yarn_type"), _req("count"), _req("use"), _req("lot_no", "next_lot_no"), _req("bags"),
        _req("lbs_per_bag", "setting_weight_per_bag"), "bill_lbs", "weighed_lbs",
        _req("rate_per_10", reveals=("rate_per_bag", "rate_per_lb", "cost_per_lb", "amount", "bill_total",
                                     "claim_amount",
                                     "yarn_stock.rate_per_lb", "yarn_stock.value", "yarn_return.rate_per_lb",
                                     "yarn_return.amount")),
        "rate_per_lb", _F("cost_per_lb", reveals=("yarn_stock.rate_per_lb", "yarn_stock.value")),
        _F("amount", reveals=("rate_per_bag", "bill_total", "cost_per_lb")),
        "rate_per_bag",
    ),
    *_document(
        "yarn_return",
        _req("party_id"), _req("entry_id"), _req("lot_id"), "bags", _req("lbs", "bags_weight"),
        _F("rate_per_lb", reveals=("amount",)), _F("amount", reveals=("rate_per_lb",)), _req("return_reason"),
        "vehicle_no", "driver_name",
    ),
    *_document(
        "client_yarn_return",
        _req("order_id"), "party_id", _req("lot_id"), _req("lbs"), _req("return_reason"), "vehicle_no",
    ),
    *_document(
        "process_issue",
        _req("process_type_id"), _req("party_id"), "design_id", "colour_way", "packing_spec_id", _req("item_id"),
        _req("meters", "all_in_stock"), "owner", "item_no", "stage", "quality_id", "grade",
        _F("cost", reveals=("cost_sent",)), "than_count", "lot_count", _F("cost_sent", reveals=("cost",)),
        _F("rate", reveals=("expected_low", "expected_bill")), _req("rate_basis", "process_basis"), "expected_low",
        "expected_bill", "expected_back", "vehicle_no", "driver_name", "notes",
    ),
    *_document(
        "process_receipt",
        _req("issue_id"), _req("quality_id", "from_issue"), "packing_spec_id", "good", "rejected",
        _req("returned", "zero"), _req("fents", "zero"), "close", "claim_loss",
        _F("claim_amount", reveals=("debit_note.amount",)), _F("bill", reveals=("expected_bill", "charge")),
        "bill_no", "due_date", "notes", "party_id", "process_type_id", "design_id", "colour_way", "owner",
        "output_unit", "meters_sent", "received_before", "still_before", "good_m", "rejected_m", "meters_used",
        "received_total", "loss", "loss_pct", "debit_note_no",
        _F("expected_bill", reveals=("bill",)), _F("charge", reveals=("bill",)),
        _F("cloth_cost", reveals=("cost_per_unit", "cost_per_meter")),
        _F("cost_per_unit", reveals=("cloth_cost", "cost_per_meter")),
        _F("cost_per_meter", reveals=("cloth_cost", "cost_per_unit")),
        _F("issue_cost_per_unit", reveals=("issue_cost_per_meter",)),
        _F("issue_cost_per_meter", reveals=("issue_cost_per_unit",)),
    ),
    *_document(
        "inhouse_packing",
        _req("item_id"), _req("meters", "all_in_stock"), "packing_spec_id", _req("piece_length_m", "packing_spec"),
        _req("pieces_per_pack", "one"), "pieces", "output_unit", "pieces_per_unit", _req("fents", "zero"),
        "material_cost",
        "employee_id", "carton_nos",
        "notes", "item_no", "stage", "quality_id", "grade", "owner", "meters_used", "loss",
        _F("cost", reveals=("cloth_cost",)), _F("cloth_cost", reveals=("cost_per_unit", "cost_per_meter")),
        _F("cost_per_unit", reveals=("cloth_cost", "cost_per_meter")),
        _F("cost_per_meter", reveals=("cloth_cost", "cost_per_unit")),
    ),
    *_document(
        "unpack",
        _req("lot_id"), _req("units"), _req("unpack_reason"), "repack", "piece_length_m", "pieces", "fents",
        "material_cost", "employee_id", "notes", "lot_no", "unit", "meters", "quality_id", "owner", "loss",
        _F("cost_per_unit", reveals=("cost_per_meter",)), _F("cost_per_meter", reveals=("cost_per_unit",)),
    ),
    *_document(
        "sizing_input",
        _req("party_id"), _req("quality_id"), _req("ends", "quality_ends"), _req("beam_length"), _req("beams"),
        _req("rate", "party_default_rate",
             ("expected_bill", "sizing_output.expected_bill", "sizing_output.bill")),
        _req("rate_basis", "per_beam"), "order_id", "vehicle_no", "driver_name", "count", "yarn_type", "owner",
        "bags", _req("weight", "bags_weight"), "yarn_needed", "spare", "expected_cloth", "expected_bill",
        "gatepass_no", _req("lot_id"),
    ),
    *_document(
        "sizing_output",
        _req("input_id"), _req("returned", "zero"), "close", "claim_unreturned",
        _F("claim_amount", reveals=("debit_note.amount",)), _F("claim_expected", reveals=("claim_amount",)),
        _F("bill", reveals=("expected_bill",)), "due_date", "vehicle_no", "wastage", "wastage_pct",
        _F("expected_bill", reveals=("bill",)), "debit_note_no", "gatepass_no", *_BEAMS,
    ),
    *_document(
        "direct_beam",
        _req("party_id"), _req("owner", "from_party"), "order_id", _req("quality_id"),
        _F("rate", reveals=("amount",)), _F("amount", reveals=("rate",)), "due_date", "vehicle_no", "driver_name",
        *_BEAMS, _req("count", "quality_count"),
    ),
    *_document(
        "client_beams",
        _req("party_id"), _req("quality_id"), "order_id", "vehicle_no", "gatepass_no", *_BEAMS,
    ),
    *_document("beam_loading", _req("loom_id"), _req("beam_id"), "fitter_id", "weavers", "expected_finish"),
    *_document("beam_transfer", _req("loom_id"), "beam_id", _req("to_loom_id"), "meters_left", _req("move_reason")),
    *_document("bana_issue", _req("loom_id"), "beam_id", _req("bana_lot_id"), _req("bana_lbs")),
    *_document("beam_finish", _req("load_id"), "meters_left", "beam_end", "last_than_crosses"),
    *_document(
        "production",
        _req("shift"), _req("loom_id"), "beam_id", "weaver_id", "pick_counter", _req("meters"), "bana_lot_id",
        "bana_lbs",
        "stop_min", "stop_reason", "max_meters", "efficiency", "running_efficiency", "bana_expected", "picks",
        "tana_used", "loom_no", "beam_no",
    ),
    *_document(
        "doffing",
        _req("loom_id"), "beam_id", "prev_beam_id", "prev_meters", _req("meters"), _req("grade", "grade_a"),
        "fault_notes", "weight_kg",
        "measured_gsm", "cost", "split_method", "shares", "split_text", "split_reason", "employee_id", "pct",
    ),
    *_document(
        "earning_adjustment",
        _req("employee_id"), _req("amount"), _req("adjust_reason"), "linked_id", "notes",
    ),
    *_document(
        "attendance",
        _req("employee_id"), _req("attendance_status", "present"), "in_time", "out_time", "ot_hours",
    ),
    *_document(
        "advance",
        _req("employee_id"), _req("advance_type", "advance"), _req("amount"), _req("paid_from"),
        _req("recovery_plan", "by_type"), "instalment", "notes", "recovered", "outstanding",
    ),
    *_document(
        "advance_write_off",
        _req("advance_id"), _req("write_off_reason"), "advance_no", "employee_id", "amount", "expense_head",
    ),
    *_document(
        "salary_sheet",
        "month", _req("employee_id"), "days_present", "ot_hours", _F("advance_deduction", flag="view_salaries"),
        "deduction_reason",
        "working_days", "ot_factor",
        *(_F(n, flag="view_salaries") for n in (
            "monthly_salary", "earned_salary", "ot_amount", "bonus", "gross", "advance_outstanding",
            "other_deduction", "net", "total_gross", "total_net",
        )),
    ),
    *_document(
        "contract_sheet",
        _req("period_from"), _req("period_to"), _req("employee_id"), "detail", "deduction_reason",
        *(_F(n, flag="view_salaries") for n in (
            "earnings", "adjustments", "earlier", "advance_outstanding", "advance_deduction", "other_deduction",
            "net", "pay_now", "carry", "total_earnings", "total_net", "total_pay_now",
        )),
    ),
    *_document(
        "pay_worker",
        _req("employee_id"), _req("paid_from"), "notes", "deduction_reason", "sheet_id",
        *(_F(n, flag="view_salaries") for n in (
            "amount", "other_deduction", "unpaid", "advance_outstanding", "net_payable", "advance_recovered",
            "new_advance", "balance_after",
        )),
    ),
    *_document(
        "final_settlement",
        _req("employee_id"), "paid_from", "notes", "month", "working_days", "days_present", "ot_hours",
        "deduction_reason", "write_off", "write_off_reason",
        *(_F(n, flag="view_salaries") for n in (
            "monthly_salary", "earned_salary", "ot_amount", "bonus", "gross", "other_deduction", "balance_before",
            "advance_outstanding", "amount", "received", "written_off_amount", "expense_head", "balance_after",
        )),
    ),
    *_screen(
        "worker_ledger",
        "date", "type", "reference", "description",
        *(_F(n, flag="view_salaries") for n in ("earned", "paid", "balance", "dr_cr")),
    ),
    *_screen(
        "worker_earning",
        "entry_date", "employee_id", "source", "quality_id", "grade", _F("quantity", flag="view_salaries"),
        _F("rate", flag="view_salaries"), _F("amount", flag="view_salaries"),
        "paid_on",
    ),
    *_document("loom_state", _req("loom_id"), _req("state"), _req("time"), _req("stop_reason"), "notes"),
    *_document(
        "job_order",
        _req("party_id"), _req("quality_id"), _req("meters"),
        _req("rate", reveals=("job_work_delivery.rate", "job_work_delivery.amount")),
        _req("rate_basis", "setting_pick_rate_unit"), _req("wastage_pct", "setting_wastage_pct"),
        "processing_allowed", "closed", "notes",
    ),
    *_document(
        "job_work_delivery",
        _req("order_id"), "party_id", "quality_id", _req("than_id"), _req("meters"), "ppi", "picks",
        _F("rate", reveals=("amount",)), "rate_basis", "processing_charges", "tax", "amount",
        _req("credit_days", "party_credit_days"),
        "due_date", "vehicle_no", "notes", "gatepass_no",
    ),
    *_document(
        "sales_invoice",
        _req("party_id"),
        "delivery_address",
        _req("item"),
        "quantity",
        _req("rate"),
        "amount",
        "subtotal",
        "discount",
        "freight",
        "other_charges",
        "tax",
        "total",
        "received_now",
        "received_into",
        "credit_days",
        "due_date",
        "override_reason",
        _F("cost_of_goods", flag="view_costs_profit"),
        _F("gross_profit", flag="view_costs_profit"),
        _F("cost_note", flag="view_costs_profit"),
        "vehicle_no",
        "driver_name",
        "notes",
    ),
    *_document(
        "other_sale",
        _req("party_id"),
        "delivery_address",
        _req("item"),
        "quantity",
        _req("rate"),
        "amount",
        "subtotal",
        "discount",
        "freight",
        "other_charges",
        "tax",
        "total",
        "received_now",
        "received_into",
        "credit_days",
        "due_date",
        "override_reason",
        _F("cost_of_goods", flag="view_costs_profit"),
        _F("gross_profit", flag="view_costs_profit"),
        _F("cost_note", flag="view_costs_profit"),
        "vehicle_no",
        "driver_name",
        "notes",
    ),
    *_document(
        "dispatch_gatepass",
        _req("vehicle_no"),
        "driver_name",
        "driver_phone",
        "driver_cnic",
        "transporter",
        "bilty_no",
        "packages",
        "loaded_by",
        "checked_by",
        _req("item"),
        "quantity",
        "notes",
    ),
    *_document(
        "gate_left",
        _req("gatepass_id"),
        _req("left_time"),
    ),
    *_document(
        "sales_return",
        _req("return_reason"),
        _req("item"),
        "quantity",
        "return_grade",
        "amount",
        "settle",
        "account_id",
        "invoice_no",
        "total",
        "refund",
        "notes",
        "party_id",
    ),
    *_document(
        "waste_sale",
        _req("party_id"), _req("weight"), _req("rate", reveals=("amount",)),
        _req("credit_days", "party_credit_days"), _req("received_now", "zero"), "received_into", "vehicle_no",
        "notes", "amount", "due_date", "gatepass_no",
    ),
    *_document(
        "stock_adjustment",
        _req("place", "tana_store"), "lot_id", "than_id", "waste_source", "processed_lot_id",
        "issue_id", "item_id", _req("counted"), _req("adjust_reason"),
        "system", "difference",
    ),
    *_document(
        "payment",
        _req("party_id"), _req("amount"), _req("account_id"), _req("mode", "account_type"), "cheque_no",
        "cheque_date", "reference", "notes", "allocated", "advance", "bill_no", "bill_date", "balance",
    ),
    *_document("debit_note", "party_id", "amount", "bill_id", "notes"),
    *_screen(
        "party",
        _req("party_name"), _req("party_type", "company"), _req("roles"), "contact_person", "phone", "address",
        "city", "ntn", "strn", "cnic", "opening_balance", "opening_side", "opening_date", "opening_reason",
        "credit_limit", "credit_days", "over_limit_action", "overdue_block_days", "default_rate", "rate_grey_m",
        "rate_printed_m", "rate_packed_m", "rate_printing_m", "rate_packing_pc", "rate_conversion_pick",
        "delivery_addresses", "cloth_held", "active",
    ),
    *_screen(
        "quality",
        "quality_name", _req("tana_count"), _req("tana_yarn_type"), _req("bana_count"), _req("bana_yarn_type"),
        _req("epi"), _req("ppi"), _req("width_in"), _req("weave"), _req("tana_crimp_pct", "setting_tana_crimp_pct"),
        _req("bana_crimp_pct", "setting_bana_crimp_pct"), _req("wastage_pct", "setting_wastage_pct"), "sale_rate",
        "reed_count", "ends_per_dent", "selvedge_ends", "than_length", "rate_printed", "rate_packed",
        "conversion_rate", "quality_code", "total_ends", "reed_width", "tana_lbs_m", "bana_lbs_m", "yarn_lbs_m",
        "picks_per_m", "gsm", "expected_m_day", _F("contract_rate", flag="view_salaries"),
        _F("latest_cost", flag="view_costs_profit"),
        "active",
    ),
    *_screen(
        "employee",
        _req("name"), _req("job"), "default_looms", "active",  # all a Manager sees (PERM-09)
        _F("pay_type", True, flag="view_salaries"),
        *(_F(n, flag="view_salaries") for n in (
            "father_name", "cnic", "phone", "address", "rate", "working_days", "ot_factor", "contract_basis",
            "rate_override", "pay_cycle", "effective_date", "joining_date", "leaving_date", "opening_balance",
            "opening_date", "opening_reason", "linked_user_id", "current_balance", "pay_history",
        )),
    ),
    *_screen(
        "rate_card",
        _req("job"), _req("basis"), "quality_id", "grade", "loom_type", _F("rate", True, flag="view_salaries"),
        _req("effective_from"), "effective_to", "notes", "active",
    ),
    *_screen(
        "loom",
        _req("loom_no"), _req("loom_type"), _req("width_in"), _F("double_beam", reveals=("double_beam_text",)),
        "double_beam_text", "rpm", "hall",
        _F("weavers", reveals=("weaver_names",)), "weaver_names",
        "default_weaver_id",  # replaced by weavers (MS-05); the column and its rules stay
        "efficiency_target", "active",
    ),
    *_screen(
        "process_type",
        _req("name"), _req("input_stages"), _req("output_stage"), _req("output_unit"), "allowed_loss_pct",
        "normal_days", _req("charge_basis"), _req("bill_on"), "active",
    ),
    *_screen(
        "design",
        _req("design_no"), _req("name"), _req("process_type_id"), "colour_ways", "standard_rate", "active",
    ),
    *_screen(
        "packing_spec",
        _req("name"), _req("piece_length_m"), _req("pieces_per_pack"), "packs_per_carton",
        "material_cost_per_piece", "active",
    ),
    *_screen("expense_head", _req("name"), _req("cost_group"), "include_in_cost", "active"),
    *_screen(
        "account",
        _req("name"), _req("type"), "bank", "account_no", "iban", _req("opening_balance", "zero"), "opening_date",
        "active",
    ),
    *_screen(
        "list_item",
        _req("kind"), "code", _req("name"), "hours", "sale_rate_pct", "disposal_action", "lot_no_required", "active",
    ),
    *_screen(
        "yarn_stock",
        "lot_no", "owner", "yarn_type", "count", "use", "opening", "received", "sent", "returned", "issued",
        "purchase_return", "use_change", "adjusted", "balance", _F("rate_per_lb", reveals=("value",)), "value", "days",
    ),
    *_screen(
        "beam_stock",
        "beam_no", "owner", "quality", "lot_no", "source", "sizing_output", "length", "status", "meters_left",
        "expected_cloth", "beam_cost",
    ),
    *_screen(
        "grey_cloth_stock",
        "quality", "grade", "owner", "thans", "meters", "value", "than_no", "loom_no", "beam_no", "doffed_on",
        "days", "status", "design", "lots", "quantity", "unit", "item_no", "source", "made_on", "grey", "grey_out",
        "printed", "printed_out", "packed", "fents", "sold",
    ),
    *_screen("waste_stock", "label", "in_lbs", "sold", "disposed", "adjusted", "balance"),
    *_document(
        "opening_yarn",
        _req("owner", "own"), "party_id", "use", "lot_no", "yarn_type", "count", "total_lbs", "cost_per_lb",
    ),
    *_document(
        "opening_beams",
        _req("owner", "own"), "party_id", _req("quality_id"), "beam_no", "ends", "length", "weight", "count",
    ),
    *_document(
        "opening_than",
        _req("owner", "own"), "party_id", _req("quality_id"), "than_no", "meters", "grade", "cost_per_m",
    ),
    *_document(
        "opening_lot",
        _req("owner", "own"), "party_id", _req("quality_id"), _req("kind"), "piece_length_m",
        "lot_no", "quantity", "colour_way", "grade", "cost_per_unit",
    ),
    *_document("opening_waste", _req("owner", "own"), "party_id", _req("waste_source"), _req("lbs")),
    *_document(
        "than_tool",
        _req("tool"), _req("than_id"), "new_grade", "meters", "cut_loss", _req("tool_reason"), "than_no", "old_grade",
    ),
    *_document("use_change", _req("lot_id"), _req("to_use"), _req("lbs"), _req("change_reason"), "from_use"),
    *_document(
        "waste_disposal",
        _req("waste_source"), _req("owner", "own"), _req("lbs"), _req("action"), "party_id", "rate",
        "reuse_lot_id",
        "disposal_reason", "notes",
    ),
    *_screen(
        "movement_history",
        "date", "place", "item", "quality", "owner", "quantity", "unit", "source", "reference", "user",
    ),
    *_screen(
        "payables",
        "bill_no", "party_name", "bill_date", "due_date", _F("total", reveals=("balance",)), "paid", "balance",
        "days_overdue", "status",
    ),
    *_document(
        "purchase_bill",
        _req("party_id"),
        "for_month",
        "supplier_invoice_no",
        _req("head_id"),
        "description",
        _req("amount"),
        _req("credit_days", "party_credit_days"),
        "due_date",
    ),
    *_document(
        "receipt",
        _req("party_id"),
        _req("amount"),
        _req("account_id"),
        _req("mode", "account_type"),
        "cheque_no",
        "cheque_date",
        "cheque_bank",
        "reference",
        "notes",
        "allocated",
        "advance",
        "bill_no",
        "bill_date",
        "balance",
    ),
    *_document(
        "cheque_status",
        _req("cheque_id"),
        _req("status"),
        "account_id",
        "bounce_charge",
        "notes",
        "cheque_no",
        "amount",
        "party_id",
    ),
    *_document(
        "ledger_entry",
        _req("party_id"),
        _req("side"),
        _req("amount"),
        _req("entry_reason"),
    ),
    *_document(
        "account_transfer",
        _req("account_id"),
        _req("to_account_id"),
        _req("amount"),
        "notes",
    ),
    *_document(
        "cash_closing",
        _req("account_id"),
        _req("counted"),
        "notes",
        "expected",
        "difference",
    ),
    *_document(
        "expense",
        _req("head_id"),
        "for_month",
        "description",
        "paid_to",
        _req("amount"),
        "paid_from",
        "party_id",
        _req("credit_days", "party_credit_days"),
        "due_date",
        "loom_id",
    ),
    *_document(
        "month_lock",
        _req("month"),
        "locked",
        _F("cost_per_meter", flag="view_costs_profit"),
        "notes",
    ),
    *_screen(
        "receivables",
        "bill_no",
        "party_name",
        "bill_date",
        "due_date",
        _F("total", reveals=('balance',)),
        "received",
        "balance",
        "days_overdue",
        "status",
        "credit_limit",
        "limit_used",
    ),
    *_screen(
        "party_ledger",
        "date",
        "type",
        "reference",
        "description",
        "debit",
        "credit",
        "balance",
        "dr_cr",
    ),
    *_screen(
        "cash_book",
        "date",
        "source",
        "reference",
        "party_head",
        "money_in",
        "money_out",
        "balance",
    ),
    *_screen(
        "cheque_register",
        "cheque_no",
        "direction",
        "party_name",
        "bank",
        "amount",
        "cheque_date",
        "status",
        "status_date",
        "deposited_to",
        "days_left",
    ),
    *_screen(
        "cost_sheet",
        "line",
        "amount",
        "per_meter",
        "share",
    ),
    *_screen(
        "dashboard",
        "they_owe",
        "we_owe",
        "due_this_week",
        "overdue_buyers",
        "cash_in_hand",
        "bank_balance",
        "pending_cheques",
        "over_limit",
        "sales_month",
        _F("expenses_month", flag="view_salaries"),
        "meters_month",
        _F("cost_per_meter", flag="view_costs_profit"),
        "where_is",
        "too_long",
        _F("owed_workers", flag="view_salaries"),
        _F("advances_out", flag="view_salaries"),
        "pending_boras",
        "pending_sizings",
        "looms",
        "unsold",
        "awaiting_dispatch",
        "pending_exits",
        "integrity_alerts",
        "approvals",
        "low_bags",
    ),
]  # fmt: skip

FIELDS: dict[str, FieldDef] = {f.key: f for f in _ALL}

_REVEALED_BY: dict[str, tuple[str, ...]] = {key: tuple(f.key for f in _ALL if key in f.reveals) for key in FIELDS}


def is_protected(key: str, cost_fields: Collection[str]) -> bool:
    """Fields that can never be hidden from the Owner: system, required, pay and cost fields."""
    f = FIELDS[key]
    return f.system or f.required or bool(f.flag) or key.split(".", 1)[1] in cost_fields


# -- temporary policy (owner, 29 December 2026; PD-91) ------------------------------------------------------------
# A hidden amount kept that entry's bill, ledger and cash lines off the user's PC, so balances, credit checks and
# bill allocation used partial data. Until the Owner decides otherwise, no rule hides money from these roles.
# Server twin: private.money_visible_role and private.money_key (migration 20270203).
MONEY_VISIBLE_ROLES: tuple[str, ...] = ("manager", "accountant")
MONEY_NAMES = frozenset(
    [
        "advance",
        "advance_deduction",
        "advance_outstanding",
        "advance_recovered",
        "advances_out",
        "amount",
        "balance",
        "balance_after",
        "balance_before",
        "bank_balance",
        "beam_cost",
        "bill",
        "bill_total",
        "bonus",
        "bounce_charge",
        "carry",
        "cash_in_hand",
        "charge",
        "claim_amount",
        "claim_expected",
        "cloth_cost",
        "contract_rate",
        "conversion_rate",
        "cost",
        "cost_of_goods",
        "cost_per_lb",
        "cost_per_m",
        "cost_per_meter",
        "cost_per_unit",
        "cost_sent",
        "credit",
        "credit_days",
        "credit_limit",
        "current_balance",
        "debit",
        "default_rate",
        "discount",
        "due_date",
        "due_this_week",
        "earned",
        "earned_salary",
        "earnings",
        "expected_bill",
        "expected_low",
        "expenses_month",
        "freight",
        "gross",
        "gross_profit",
        "instalment",
        "issue_cost_per_meter",
        "issue_cost_per_unit",
        "latest_cost",
        "limit_used",
        "material_cost",
        "material_cost_per_piece",
        "money_in",
        "money_out",
        "monthly_salary",
        "net",
        "net_payable",
        "new_advance",
        "opening_balance",
        "ot_amount",
        "other_charges",
        "other_deduction",
        "outstanding",
        "over_limit",
        "over_limit_action",
        "overdue_block_days",
        "overdue_buyers",
        "owed_workers",
        "paid",
        "paid_now",
        "pay_history",
        "pay_now",
        "per_meter",
        "processing_charges",
        "rate",
        "rate_conversion_pick",
        "rate_grey_m",
        "rate_override",
        "rate_packed",
        "rate_packed_m",
        "rate_packing_pc",
        "rate_per_10",
        "rate_per_bag",
        "rate_per_lb",
        "rate_printed",
        "rate_printed_m",
        "rate_printing_m",
        "received",
        "received_now",
        "recovered",
        "refund",
        "sale_rate",
        "sale_rate_pct",
        "sales_month",
        "share",
        "shares",
        "standard_rate",
        "subtotal",
        "tax",
        "they_owe",
        "total",
        "total_earnings",
        "total_gross",
        "total_net",
        "total_pay_now",
        "unpaid",
        "value",
        "we_owe",
        "write_off",
        "written_off_amount",
    ]
)
_QUANTITIES = frozenset({"waste_stock.balance", "yarn_stock.balance", "yarn_stock.received"})


def is_money(key: str) -> bool:
    return key.split(".", 1)[1] in MONEY_NAMES and key not in _QUANTITIES


# The amounts and rates a Manager or Accountant types or checks on an entry (owner, 29 December 2026). The shipped
# cost default does not hide them from those roles; cost, profit, stock value and pay figures still follow their flag.
# Server twin: private.transaction_key (migration 20270205).
TRANSACTION_MONEY = frozenset(
    f"{screen}.{name}"
    for screen, names in {
        "bora_entry": "rate_per_10 rate_per_bag rate_per_lb amount bill_total paid_now claim_amount",
        "yarn_return": "rate_per_lb amount",
        "direct_beam": "rate amount",
        "sizing_input": "rate expected_bill",
        "sizing_output": "claim_amount claim_expected bill expected_bill",
        "process_issue": "rate expected_low expected_bill",
        "process_receipt": "claim_amount bill expected_bill charge",
        "job_order": "rate",
        "job_work_delivery": "rate amount",
        "sales_invoice": "rate amount received_now",
        "other_sale": "rate amount received_now",
        "sales_return": "amount",
        "debit_note": "amount",
        "waste_disposal": "rate",
        "waste_sale": "rate amount received_now",
        "expense": "amount",
    }.items()
    for name in names.split()
)


def usable(rules: Mapping[str, str], role: str) -> dict[str, str]:
    """`rules` without those the temporary policy switches off for this role. The stored rules stay."""
    if role not in MONEY_VISIBLE_ROLES:
        return dict(rules)
    return {k: level for k, level in rules.items() if level != "hidden" or not is_money(k)}


def refusal(key: str, level: str | None, *, for_owner: bool, cost_fields: Collection[str], role: str = "") -> str:
    """Why this rule may not be saved, or "" when it may (§4.2 rules 2 and 3, CC-68)."""
    if level != "hidden":
        return ""
    f = FIELDS[key]
    if f.system:
        return "a system field cannot be hidden"
    if f.required and not f.default:
        return "a required field with no safe default cannot be hidden"
    if for_owner and is_protected(key, cost_fields):
        return "this field cannot be hidden from the Owner"
    if role in MONEY_VISIBLE_ROLES and is_money(key):
        return "for now money is not hidden from Manager or Accountant"
    return ""


def resolve(
    key: str,
    *,
    user_rules: Mapping[str, str],
    role_rules: Mapping[str, str],
    flags: Collection[str],
    cost_fields: Collection[str],
    role: str = "",
) -> State:
    """The user's exception, else the role's rule, else hidden with what it reveals, else the shipped default:
    pay and cost fields follow their permission flag (PD-39, PD-53: a rule may widen it)."""
    f = FIELDS[key]
    if key in user_rules:
        return State(user_rules[key], "user", ruled=True)
    if key in role_rules:
        return State(role_rules[key], "role", ruled=True)
    revealed = False  # hidden by a default; keep looking for a rule that hides it too
    if not f.system:
        seen = {key}
        todo = list(_REVEALED_BY[key])
        while todo:
            source = todo.pop()
            if source in seen:
                continue
            seen.add(source)
            level = user_rules.get(source) or role_rules.get(source)
            if level == "hidden":
                return State("hidden", "reveal", ruled=True)
            if level is None and _hidden_by_default(source, flags, cost_fields, role):
                revealed = True
            if level is None:  # not set itself: it may be hidden because something else reveals it
                todo.extend(_REVEALED_BY[source])
    if revealed:
        return State("hidden", "reveal")
    return State("hidden" if _hidden_by_default(key, flags, cost_fields, role) else "editable")


def _hidden_by_default(key: str, flags: Collection[str], cost_fields: Collection[str], role: str) -> bool:
    f = FIELDS[key]
    if f.system or (role in MONEY_VISIBLE_ROLES and key in TRANSACTION_MONEY):
        return False
    if f.flag:  # salary and pay fields follow their own flag, not the cost list (PD-53)
        return f.flag not in flags
    return key.split(".", 1)[1] in cost_fields and "view_costs_profit" not in flags
