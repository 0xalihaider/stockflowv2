"""The Loom Status Board (§2.9): the tiles of queries.loom_board with the cloth still on the loom and the open
stoppage, minus what this user may not see (§4.2) and what a switched-off feature does not record (§4.3)."""

from __future__ import annotations

import sqlite3
from datetime import datetime
from typing import Any

from stockflow.domain.session import Session
from stockflow.services import masters
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.ops import queries
from stockflow.services.ops.weaving import cloth_on_loom

# tile value -> the fields that give it away when hidden (Field Visibility keys)
_SHOWS = {
    "loom_type": ("loom.loom_type",),
    "weaver": ("loom.weavers", "beam_loading.weavers"),
    "quality": ("beam_stock.quality",),
    "expected_finish": ("beam_loading.expected_finish",),
    "today_meters": ("production.meters",),
    "last_efficiency": ("production.efficiency",),
    "cloth_on_loom": ("production.meters", "doffing.meters"),
    "stop_reason": ("loom_state.stop_reason",),
    "stopped_since": ("loom_state.time",),
}
# worked out from Daily Production entries: nothing records them while it is switched off
_FROM_PRODUCTION = ("today_meters", "last_efficiency", "cloth_on_loom")


def tiles(conn: sqlite3.Connection, session: Session, now: datetime) -> list[dict[str, Any]]:
    """One tile per loom. A value of None (or "") is not shown."""
    session.permissions.require("operations.loom_status", "view")
    screens = ("loom", "beam_loading", "beam_stock", "production", "doffing", "loom_state")
    gone = {f"{screen}.{name}" for screen in screens for name in hidden(conn, session, screen)}
    blank = {name for name, keys in _SHOWS.items() if gone.intersection(keys)}
    if not is_on(conn, "daily_production"):
        blank.update(_FROM_PRODUCTION)
    stops = queries.stoppages(conn, now)
    out = queries.loom_board(conn, queries.work_date(conn, now))
    for tile in out:
        stop = stops.get(tile["loom_id"])
        reason = stop["reason"] if stop else None
        tile["stop_reason"] = (
            dict(masters.list_options(conn, "stop_reason", reason)).get(reason, reason) if reason else None
        )
        tile["stopped_since"] = stop["since"] if stop else None
        tile["cloth_on_loom"] = cloth_on_loom(conn, tile["loom_id"])
        for name in blank:
            tile[name] = "" if name in ("loom_type", "weaver", "quality") else None
        if tile["last_efficiency"] is None:
            tile["below_target"] = False
        if "beam_stock.meters_left" in gone:
            tile["beams"] = [beam | {"meters_left": None} for beam in tile["beams"]]
            tile["meters_left"] = None
    return out
