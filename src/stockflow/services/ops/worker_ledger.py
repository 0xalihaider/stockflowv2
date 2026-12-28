"""The Worker Ledger (khata) of one worker (PRD v3 Part 11 §7.9; FIN-60, F-41). Read only."""

from __future__ import annotations

import json
import sqlite3
from datetime import date
from decimal import Decimal
from typing import Any

from stockflow.domain.session import Session
from stockflow.services.field_service import hidden

# ledger type -> (English, Urdu)
TYPES = {
    "opening": ("Opening", "ابتدائی"),
    "earned": ("Earned", "کمائی"),
    "adjustment": ("Adjustment", "تبدیلی"),
    "advance": ("Advance", "پیشگی"),
    "loan": ("Loan", "قرض"),
    "paid": ("Paid", "ادائیگی"),
    "deduction": ("Deduction", "کٹوتی"),
    "write_off": ("Write-off", "معافی"),
}
# source -> (English, Urdu)
_SOURCES = {
    "opening": ("Opening balance", "ابتدائی حساب"),
    "doffing": ("Than", "تھان"),
    "beam_loading": ("Beam fitted", "بیم فٹنگ"),
    "production": ("Daily production", "روزانہ پیداوار"),
    "earning_adjustment": ("Earning adjustment", "کمائی میں تبدیلی"),
    "salary_sheet": ("Salary", "تنخواہ"),
    "contract_sheet": ("Pay sheet", "ٹھیکہ شیٹ"),
    "advance": ("Cash advance", "نقد پیشگی"),
    "advance_write_off": ("Advance written off", "پیشگی معاف"),
    "pay_worker": ("Payment", "ادائیگی"),
    "final_settlement": ("Final settlement", "آخری حساب"),
}
WE_OWE, OWES_US = "Payable to worker", "Receivable from worker"


def side(balance: Decimal) -> str:
    return WE_OWE if balance > 0 else OWES_US if balance < 0 else ""


def ledger(conn: sqlite3.Connection, session: Session, employee_id: str) -> list[dict[str, Any]]:
    """Every line of the worker, oldest first, with the running balance (positive = we owe the worker)."""
    session.permissions.require("payroll.worker_ledger", "view")
    if not session.permissions.has_flag("view_salaries"):
        return []
    rows = conn.execute(
        "SELECT w.id, w.entry_date, w.kind, w.amount, w.source_type, w.source_id, w.source_no, w.reverses_id, "
        "d.data FROM worker_line_live AS w LEFT JOIN document AS d ON d.id = w.source_id "
        "WHERE w.employee_id=? ORDER BY w.entry_date, w.created_at, w.id",
        (employee_id,),
    ).fetchall()
    gone = hidden(conn, session, "worker_ledger")
    balance = Decimal(0)
    out = []
    for r in rows:
        amount = Decimal(r["amount"])
        balance += amount
        source = r["source_type"]
        english, urdu = _SOURCES.get(source, (source, source))
        data = json.loads(r["data"]) if r["data"] else {}
        note = data.get("adjust_reason") if source == "earning_adjustment" else None
        if r["reverses_id"]:
            english, urdu = f"{english} (cancelled)", f"{urdu} (منسوخ)"
        row = {
            "id": r["id"],
            "source_id": r["source_id"],
            "kind": r["kind"],
            "entry_date": r["entry_date"],
            "date": f"{date.fromisoformat(r['entry_date']):%d-%m-%Y}",
            "type": TYPES[r["kind"]][0],
            "reference": r["source_no"],
            "description": f"{english}: {note}" if note else english,
            "description_ur": f"{urdu}: {note}" if note else urdu,
            "earned": amount if amount > 0 else None,
            "paid": -amount if amount < 0 else None,
            "balance": balance,
            "dr_cr": side(balance),
        }
        out.append({k: (None if k in gone else v) for k, v in row.items()})
    return out
