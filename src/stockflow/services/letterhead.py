"""The factory's name, address, NTN and logo as every printout and report header shows them (Settings, BR-14)."""

from __future__ import annotations

import sqlite3

from stockflow.services.settings_service import read


def letterhead(conn: sqlite3.Connection) -> dict[str, str]:
    return {
        "factory": read(conn, "factory_name"),
        "factory_address": read(conn, "factory_address"),
        "factory_ntn": read(conn, "factory_ntn"),
        "factory_logo": read(conn, "factory_logo"),  # a data: URL, so it prints on every PC and offline
    }
