"""PC duties (SYNC-23, ADR-0002): a kind of document may be assigned to one PC, so two cannot clash.

`pc_duties_mode`: off, offline (only while this PC cannot reach the server; default) or always. The server
repeats the "always" case (private.pc_duty_refusal); it cannot tell whether a PC was offline when saving.
"""

from __future__ import annotations

import sqlite3

from stockflow.domain.errors import PermissionDenied
from stockflow.services.number_series import device_code
from stockflow.services.settings_service import read


def check_pc_duty(conn: sqlite3.Connection, doc_type: str, *, online: bool) -> None:
    """Call before saving a new document of this kind."""
    mode = read(conn, "pc_duties_mode")
    assigned = read(conn, "pc_duties").get(doc_type)
    if mode == "off" or (mode == "offline" and online) or not assigned:
        return
    mine = device_code(conn)
    if mine != assigned:
        label = doc_type.replace("_", " ").capitalize()
        this = f"This PC is {mine}." if mine else "This PC has no PC code."
        raise PermissionDenied(f"{label} is entered on PC {assigned} only. {this}")
