"""Paper numbers (BR-08, SYNC-13, EQ-02): prefix from Settings, plus an optional code for this PC.

`BE-0045` without a code, `BE-A-0045` with code A. A number is taken inside the transaction that saves the
document, so a failed save uses none and a saved number is never issued again. Callers depend on `NumberSeries`,
so another way of numbering (for example numbers reserved on the server) can replace `LocalSeries`.

Every document applier must call `seen` for downloaded rows: a new or restored PC then carries on after them.
Without a code, two PCs that are offline at the same time can take the same number (EQ-02).
"""

from __future__ import annotations

import re
import sqlite3
from datetime import date
from typing import Protocol

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.domain.settings import DEVICE_CODE, series_stem
from stockflow.infrastructure.db.connection import transaction
from stockflow.services.settings_service import read
from stockflow.sync.outbox import audit

# doc type -> digits in the PRD example; 0 = a monthly sheet (SAL-2026-12, WG-2026-12-A)
FORMATS = {
    "bora_entry": 4,
    "sizing_input": 3,
    "sizing_output": 3,
    "beam_loading": 4,
    "production": 4,
    "than": 4,
    "sales_invoice": 4,
    "sales_return": 3,
    "job_work_order": 3,
    "job_work_delivery": 3,
    "purchase_bill": 4,
    "payment": 4,
    "receipt": 4,
    "expense": 4,
    "salary_sheet": 0,
    "wage_sheet": 0,
    "advance": 3,
    "gatepass_in": 3,
    "gatepass_out": 3,
    "waste_sale": 3,
    "stock_adjustment": 3,
    "yarn_return": 3,
    "direct_beam": 3,
    "process_issue": 4,
    "process_receipt": 4,
    "packing": 4,
    "dispatch_gatepass": 4,
    "other_sale": 3,
    "waste_disposal": 3,
    "contract_sheet": 4,
    "pay_worker": 4,
    "rate_card": 4,
    "printed_lot": 4,
    "packed_lot": 4,
    "beam_transfer": 3,
    "loom_status": 4,
    "bana_issue": 4,
    "yarn_use_change": 3,
    "than_tool": 3,
    "repack": 3,
    "client_yarn_return": 3,
    "earning_adjustment": 3,
    "debit_note": 3,
    "account_transfer": 3,
    "cheque_status": 3,
    "ledger_entry": 3,
    "month_lock": 3,
    "cash_closing": 3,
    "final_settlement": 3,
    "opening_stock": 3,
}
_BARE_FIRST = "salary_sheet"  # one sheet a month is normal: only a second one gets a letter


class NumberSeries(Protocol):
    def next(self, conn: sqlite3.Connection, doc_type: str, on: date) -> str: ...

    def seen(self, conn: sqlite3.Connection, doc_type: str, number: str) -> None: ...


def device_code(conn: sqlite3.Connection) -> str:
    row = conn.execute("SELECT value FROM app_setting WHERE key='device_code'").fetchone()
    return str(row[0]) if row else ""


def set_device_code(conn: sqlite3.Connection, session: Session, code: str) -> None:
    """This PC only; never synced."""
    if session.role != "owner":
        raise PermissionDenied("Only the Owner sets the PC code")
    code = code.strip().upper()
    if code and not re.fullmatch(DEVICE_CODE, code):
        raise ValidationError("device_code", "1 to 4 letters or digits, starting with a letter, or blank")
    with transaction(conn):
        prefixes = read(conn, "number_prefixes")
        for doc_type in prefixes:
            series_stem(prefixes, doc_type, code)
        old = device_code(conn)
        conn.execute(
            "INSERT INTO app_setting (key, value) VALUES ('device_code', ?) "
            "ON CONFLICT (key) DO UPDATE SET value=excluded.value",
            (code,),
        )
        audit(
            conn,
            user_id=session.user_id,
            action="update",
            entity="device_code",
            entity_id="this PC",
            detail={"old": old, "new": code},
        )


def _letters(n: int) -> str:  # 1 = A, 26 = Z, 27 = AA
    text = ""
    while n:
        n, rest = divmod(n - 1, 26)
        text = chr(ord("A") + rest) + text
    return text


def _from_letters(text: str) -> int:
    n = 0
    for letter in text:
        n = n * 26 + ord(letter) - ord("A") + 1
    return n


class LocalSeries:
    """Numbers counted on this PC."""

    def next(self, conn: sqlite3.Connection, doc_type: str, on: date) -> str:
        if not conn.in_transaction:
            raise RuntimeError("a number must be taken inside the same transaction as the document")
        digits, code = FORMATS[doc_type], device_code(conn)
        period = "" if digits else f"{on:%Y-%m}"
        last = conn.execute(
            "INSERT INTO number_counter (doc_type, code, period, last) VALUES (?,?,?,1) "
            "ON CONFLICT (doc_type, code, period) DO UPDATE SET last = last + 1 RETURNING last",
            (doc_type, code, period),
        ).fetchall()[0][0]
        stem = series_stem(read(conn, "number_prefixes"), doc_type, code)
        if digits:
            return f"{stem}{last:0{digits}d}"
        bare = doc_type == _BARE_FIRST and last == 1
        return f"{stem}{period}" if bare else f"{stem}{period}-{_letters(last)}"

    def seen(self, conn: sqlite3.Connection, doc_type: str, number: str) -> None:
        """Count past a number that is already on a document. Numbers of another shape are ignored."""
        prefixes = read(conn, "number_prefixes")
        own = prefixes[doc_type]
        if any(p != own and p.startswith(own) and number.startswith(p) for p in prefixes.values()):
            return  # PD-49: PR-P-0011 is a process receipt, not production by a PC coded P
        tail = r"([0-9]+)" if FORMATS[doc_type] else r"([0-9]{4}-[0-9]{2})(?:-([A-Z]+))?"
        found = re.fullmatch(f"{re.escape(own)}(?:({DEVICE_CODE})-)?{tail}", number)
        if found is None:
            return
        code = found[1] or ""
        if FORMATS[doc_type]:
            period, last = "", int(found[2])
        else:
            period, last = found[2], _from_letters(found[3] or "A")
        if last:
            conn.execute(
                "INSERT INTO number_counter (doc_type, code, period, last) VALUES (?,?,?,?) "
                "ON CONFLICT (doc_type, code, period) DO UPDATE SET last = max(last, excluded.last)",
                (doc_type, code, period, last),
            )
