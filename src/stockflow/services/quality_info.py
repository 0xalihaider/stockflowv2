"""What the Quality Info panel shows (PRD Part 12 §8.2). Read only; a hidden field is left out."""

from __future__ import annotations

import sqlite3
from decimal import Decimal

from stockflow.domain.money import display
from stockflow.domain.session import Session
from stockflow.services import masters

# (field, label, places; None = text as stored)
_ROWS = (
    ("quality_code", "Code", None),
    ("quality_name", "Quality", None),
    ("tana_count", "Tana Count", None),
    ("bana_count", "Bana Count", None),
    ("epi", "EPI", None),
    ("ppi", "PPI", None),
    ("width_in", "Width (in)", None),
    ("total_ends", "Total Ends", 0),
    ("gsm", "GSM", 0),
    ("tana_lbs_m", "Tana Pounds per meter", 4),
    ("bana_lbs_m", "Bana Pounds per meter", 4),
    ("picks_per_m", "Picks per meter", 0),
    ("than_length", "Standard Than Length (m)", None),
    ("sale_rate", "Grey Rate (per m)", 2),
    ("rate_printed", "Printed Rate (per m)", 2),
    ("rate_packed", "Packed Rate (per pc)", 2),
    ("conversion_rate", "Conversion Rate (per pick)", None),
    ("contract_rate", "Contract Rates", None),  # absent unless the user may see it and Contract pay is on
)


def quality_info(conn: sqlite3.Connection, session: Session, quality_id: str) -> list[tuple[str, str, str]]:
    """(field name, label, text). A stock row has no field name."""
    if not session.permissions.can("masters.qualities"):
        return []
    if conn.execute("SELECT 1 FROM quality WHERE id=?", (quality_id,)).fetchone() is None:
        return []
    row = masters.MasterService(conn, session, masters.QUALITY).get(quality_id)
    out = []
    for name, label, places in _ROWS:
        value = row.get(name)
        if value in (None, ""):
            continue
        out.append((name, label, display(value, places) if isinstance(value, Decimal) and places is not None
                    else str(value)))  # fmt: skip
    if session.permissions.can("inventory.grey_cloth_stock"):
        for stage, quantity, unit in masters.quality_stock(conn, quality_id):
            places = 0 if unit == "beam" else 2
            out.append(("", stage, f"{display(quantity, places)} {unit}"))
    return out
