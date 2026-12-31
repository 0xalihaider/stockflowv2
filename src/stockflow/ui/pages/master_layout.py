"""How each master form is laid out. Presentation only: what is required or calculated comes from the service.

A field not named here goes to the end of the last section, so a new field is never lost from a form.
Required fields stay in the open sections, except those the factory's Settings already fill in (Quality crimp and
wastage, the bill timing of a process type).
"""

from __future__ import annotations

from dataclasses import dataclass


@dataclass(frozen=True)
class Layout:
    sections: tuple[tuple[str, tuple[str, ...]], ...]  # (title, field names), always open
    advanced: tuple[str, ...] = ()  # optional or pre-filled, collapsed until asked for
    advanced_title: str = "Advanced specifications"
    calculated: tuple[str, ...] = ()  # read-only results, collapsed until asked for


_PARTY_RATES = (
    "default_rate",
    "rate_grey_m",
    "rate_printed_m",
    "rate_packed_m",
    "rate_printing_m",
    "rate_packing_pc",
    "rate_conversion_pick",
)

LAYOUTS: dict[str, Layout] = {
    "party": Layout(
        (
            ("Party", ("party_name", "party_type", "roles")),
            ("Contact", ("contact_person", "phone", "city", "address")),
            (
                "Balance and credit",
                (
                    "opening_balance",
                    "opening_side",
                    "opening_date",
                    "opening_reason",
                    "credit_limit",
                    "credit_days",
                ),
            ),
        ),
        ("delivery_addresses", "ntn", "strn", "cnic", "over_limit_action", "overdue_block_days", *_PARTY_RATES),
        "Tax numbers, delivery and rates",
    ),
    "quality": Layout(
        (
            ("Warp (tana) and weft (bana)", ("tana_count", "tana_yarn_type", "bana_count", "bana_yarn_type")),
            ("Fabric", ("epi", "ppi", "width_in", "weave", "quality_name")),
            ("Sale rates", ("sale_rate", "rate_printed", "rate_packed", "conversion_rate")),
        ),
        (
            "tana_crimp_pct",
            "bana_crimp_pct",
            "wastage_pct",
            "reed_count",
            "ends_per_dent",
            "selvedge_ends",
            "than_length",
        ),
        calculated=(
            "total_ends",
            "reed_width",
            "tana_lbs_m",
            "bana_lbs_m",
            "yarn_lbs_m",
            "picks_per_m",
            "gsm",
            "expected_m_day",
            "contract_rate",
            "latest_cost",
        ),
    ),
    "loom": Layout(
        (
            ("Loom", ("loom_no", "loom_type", "width_in", "double_beam", "hall")),
            ("Weavers", ("weavers",)),
            ("Expected output", ("preview_quality", "max_m_hour", "expected_m_day")),
        ),
        ("rpm", "efficiency_target"),
        "Machine settings",
    ),
    "employee": Layout(
        (
            ("Employee", ("name", "job", "phone", "joining_date")),
            ("Pay", ("pay_type", "rate", "contract_basis", "effective_date", "opening_reason")),
        ),
        (
            "father_name",
            "cnic",
            "address",
            "working_days",
            "ot_factor",
            "rate_override",
            "pay_cycle",
            "leaving_date",
            "linked_user_id",
            "opening_balance",
            "opening_date",
        ),
        "Personal details, pay overrides and opening balance",
    ),
    "process_type": Layout(
        (("Process", ("name", "input_stages", "output_stage", "output_unit", "charge_basis")),),
        ("bill_on", "allowed_loss_pct", "normal_days"),
        "Billing and alerts",
    ),
    "design": Layout(
        (("Design", ("design_no", "name", "process_type_id")),),
        ("colour_ways", "standard_rate"),
        "Colours and rate",
    ),
    "packing_spec": Layout(
        (("Packing", ("name", "piece_length_m", "pieces_per_pack")),),
        ("packs_per_carton", "material_cost_per_piece"),
        "Carton and material cost",
    ),
    "expense_head": Layout((("Expense head", ("name", "cost_group", "include_in_cost")),)),
    "account": Layout(
        (("Account", ("name", "type", "opening_balance", "opening_date")),),
        ("bank", "account_no", "iban"),
        "Bank details",
    ),
    "list_item": Layout(
        (("List item", ("kind", "name", "code", "hours", "sale_rate_pct", "disposal_action", "lot_no_required")),),
    ),
    "rate_card": Layout(
        (
            ("Rate", ("job", "basis", "rate", "effective_from")),
            ("Applies to (blank = all)", ("quality_id", "grade", "loom_type")),
        ),
        ("effective_to", "notes"),
        "End date and notes",
    ),
}

# shown inside an empty calculated box: what is still missing
HINTS = {
    "quality_name": "From the recipe",
    **{
        name: "Needs the recipe"
        for name in ("total_ends", "reed_width", "tana_lbs_m", "bana_lbs_m", "yarn_lbs_m", "picks_per_m", "gsm")
    },
    "expected_m_day": "Needs PPI and RPM",
    "quality.expected_m_day": "Needs PPI",
    "max_m_hour": "Choose a quality",
    "latest_cost": "No Cost Sheet yet",
    "rpm": "By loom type",
}
