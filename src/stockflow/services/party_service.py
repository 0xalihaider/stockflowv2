"""Parties master (PRD Part 12 §8.1): the shared master save pattern plus credit limits, default rates,
delivery addresses and the opening balance."""

from __future__ import annotations

import sqlite3
from dataclasses import asdict, dataclass
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError
from stockflow.domain.money import to_decimal
from stockflow.domain.session import Session
from stockflow.infrastructure.images import Prepared
from stockflow.services import books
from stockflow.services.field_service import same, states
from stockflow.services.masters import Field, Master, MasterService, apply_result, on_cancel, on_resend, stream_of
from stockflow.services.month_lock import check_month_open
from stockflow.services.settings_service import read

PARTY_TYPES = ("Company", "Person")
PROCESSOR_ROLES = ("Printer", "Packer", "Other Processor")
PARTY_ROLES = ("Supplier", "Buyer", "Sizing Unit", "Job Work Client", *PROCESSOR_ROLES,
               "Transporter", "Waste Buyer", "Other")  # fmt: skip
# Default Rates, one per type; `default_rate` is the sizing one (Sizing Input reads it)
RATES = (
    ("default_rate", "Sizing Rate per Beam"),
    ("rate_grey_m", "Grey Sale Rate per Meter"),
    ("rate_printed_m", "Printed Sale Rate per Meter"),
    ("rate_packed_m", "Packed Sale Rate per Meter"),
    ("rate_printing_m", "Printing Rate per Meter"),
    ("rate_packing_pc", "Packing Rate per Piece"),
    ("rate_conversion_pick", "Conversion Rate per Pick"),
)
PERM = "masters.parties"
CREDIT_PERM = "masters.credit_limits"  # "credit limits, rates": its own row in the PRD table (PERM-07)
STOCK_PERM = "inventory.grey_cloth_stock"
OPENING_PERM = "finance.manual_ledger"  # opening balances are manual ledger entries (FIN-17)
SIDES = (("they_owe", "They owe us"), ("we_owe", "We owe them"))


@dataclass(frozen=True)
class PartyInput:
    party_name: str
    party_type: str
    roles: tuple[str, ...]
    phone: str = ""
    city: str = ""
    credit_limit: Decimal | str | int = Decimal(0)
    contact_person: str = ""
    address: str = ""
    ntn: str = ""
    strn: str = ""
    cnic: str = ""
    opening_balance: Decimal | str | int = Decimal(0)
    opening_side: str = "they_owe"
    opening_date: date | None = None
    opening_reason: str = ""  # required to change a saved opening balance
    credit_days: int | str = 0
    over_limit_action: str = ""  # blank = the Settings default
    overdue_block_days: int | str | None = None  # blank = the Settings value (PD-12)
    default_rate: Decimal | str | None = None
    rate_grey_m: Decimal | str | None = None
    rate_printed_m: Decimal | str | None = None
    rate_packed_m: Decimal | str | None = None
    rate_printing_m: Decimal | str | None = None
    rate_packing_pc: Decimal | str | None = None
    rate_conversion_pick: Decimal | str | None = None
    delivery_addresses: tuple[str, ...] = ()
    active: bool = True


def _signed(row: dict[str, Any]) -> Decimal:
    amount = to_decimal(row.get("opening_balance") or 0)
    return amount if row.get("opening_side") == "they_owe" else -amount


def _opening_changed(row: dict[str, Any], current: dict[str, Any] | None) -> bool:
    if current is None:
        return _signed(row) != 0
    if _signed(row) != _signed(current):
        return True
    return _signed(row) != 0 and row.get("opening_date") != current.get("opening_date")


def may_set_rate(conn: sqlite3.Connection, session: Session, name: str, screen: str = "party") -> bool:
    """Rates are Owner-edit by default (PD-52); a Field Visibility rule "Editable" opens one rate to a role."""
    if session.permissions.can(CREDIT_PERM, "edit"):
        return True
    state = states(conn, session, screen)[name]
    return state.ruled and state.editable


def _before(service: MasterService, row: dict[str, Any], current: dict[str, Any] | None) -> None:
    permissions = service.session.permissions
    if row["credit_limit"] != (current["credit_limit"] if current else 0):
        permissions.require(CREDIT_PERM, "edit", "Your role cannot set credit limits")
    for name, _label in RATES:
        if name not in row or same(row[name], current.get(name) if current else None):
            continue
        if not may_set_rate(service.conn, service.session, name):
            permissions.require(CREDIT_PERM, "edit", "Your role cannot set rates")
    if _opening_changed(row, current):
        permissions.require(OPENING_PERM, "add", "Your role cannot set opening balances")
        if current is not None and _signed(current) != 0 and not row["opening_reason"]:
            raise ValidationError("opening_reason", "say why the opening balance changes")
        for day in (row["opening_date"], current["opening_date"] if current else None):
            if day:
                check_month_open(service.conn, day)


def _finish(conn: sqlite3.Connection, row: dict[str, Any]) -> None:
    if _signed(row) and not row["opening_date"]:
        row["opening_date"] = date.today().isoformat()


def _decorate(conn: sqlite3.Connection, session: Session, row: dict[str, Any]) -> None:
    if session.permissions.can("finance.party_ledger"):  # others never download the ledger
        row["current_balance"] = books.party_balance(conn, row["id"])
        row["available_credit"] = formulas.available_credit(row["credit_limit"], row["current_balance"])
    if session.permissions.can(STOCK_PERM) and set(row.get("roles") or ()) & set(PROCESSOR_ROLES):
        row["cloth_held"] = books.cloth_held(conn, row["id"])


PARTY = Master(
    "party",
    "parties",
    PERM,
    "parties",
    (
        Field("party_name", "Party Name", required=True),
        Field("party_type", "Party Type", "choice", required=True, choices=PARTY_TYPES, default="Company"),
        Field("roles", "Roles", "multi", required=True, choices=PARTY_ROLES),
        Field("contact_person", "Contact Person", blank=""),
        Field("phone", "Phone", blank=""),
        Field("address", "Address", blank=""),
        Field("delivery_addresses", "Delivery Addresses", "lines"),
        Field("city", "City", blank=""),
        Field("ntn", "NTN", blank=""),
        Field("strn", "STRN", blank=""),
        Field("cnic", "CNIC", blank=""),
        Field("opening_balance", "Opening Balance", "number", default=Decimal(0)),
        Field("opening_side", "Opening Balance Side", "choice", choices=SIDES, default="they_owe"),
        Field("opening_date", "Opening As Of", "date"),
        Field("opening_reason", "Reason for Change", column=False, blank=""),
        Field("credit_limit", "Credit Limit (Rs)", "number", default=Decimal(0)),
        Field("credit_days", "Credit Days", "int", default=0),
        Field(
            "over_limit_action",
            "Over-limit Action",
            "choice",
            choices=(("warn", "Warn"), ("block", "Block")),
            default=lambda conn: read(conn, "over_limit_action"),
        ),  # fmt: skip
        Field("overdue_block_days", "Block if overdue more than (days)", "int"),
        *(Field(name, label, "number") for name, label in RATES),
        Field("active", "Active", "bool", default=True),
    ),
    "party_name",
    (
        ("party_code", "Code"),
        ("party_name", "Party Name"),
        ("party_type", "Type"),
        ("city", "City"),
        ("credit_limit", "Credit Limit (Rs)"),
        ("current_balance", "Current Balance", "ledger"),
        ("available_credit", "Available Credit", "ledger"),
        ("cloth_held", "Cloth Held (m)", "stock"),
    ),
    "party_name",
    code="party_code",
    finish=_finish,
    decorate=_decorate,
    before=_before,
)


class PartyService(MasterService):
    def __init__(self, conn: sqlite3.Connection, session: Session) -> None:
        super().__init__(conn, session, PARTY)

    def create(self, data: PartyInput | dict[str, Any], photo: Prepared | None = None) -> str:
        return super().create(data if isinstance(data, dict) else asdict(data), photo)

    def update(self, party_id: str, data: PartyInput | dict[str, Any], photo: Prepared | None = None) -> None:
        super().update(party_id, data if isinstance(data, dict) else asdict(data), photo)

    def _expand(self, row: sqlite3.Row) -> dict[str, Any]:
        out = super()._expand(row)
        out["opening_reason"] = ""
        return out


apply_server_result = apply_result(PARTY)
_resend = on_resend(PARTY)


def on_party_resend(conn: sqlite3.Connection, entity_id: str) -> None:
    """The server asks why an opening balance changes; a later save that did not touch it carries no reason."""
    _resend(conn, entity_id)
    conn.execute(
        "UPDATE outbox SET payload=json_set(payload, '$.opening_reason', 'resent by the Owner') "
        "WHERE entity='party' AND entity_id=? AND status='pending' AND attempts=0 "
        "AND coalesce(json_extract(payload, '$.opening_reason'), '')=''",
        (entity_id,),
    )


on_party_cancel = on_cancel(PARTY)
STREAM = stream_of(PARTY)
