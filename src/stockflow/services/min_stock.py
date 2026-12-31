"""Minimum bag stock per Yarn Type (client, 30 Dec 2026).

No balance and no alert is stored: both are worked out from the stock book each time (INV-01), so a saved, edited,
cancelled or downloaded entry shows at once, nothing is counted twice and an alert clears by itself.

Stock is kept in Pounds per lot, so bags = each lot's Pounds in the Tana and Bana stores / that lot's Pounds per
bag. Only our own yarn counts (INV-04). The minimums are one setting: only the Owner changes it (PERM-02).
"""

from __future__ import annotations

import sqlite3
from dataclasses import dataclass, field
from decimal import ROUND_HALF_UP, Decimal

from stockflow.domain.errors import ValidationError
from stockflow.domain.session import Session
from stockflow.services.detail_service import LAST_SYNCED
from stockflow.services.feature_service import is_on
from stockflow.services.field_service import hidden
from stockflow.services.masters import list_options
from stockflow.services.server_scope import SERVER_KEY
from stockflow.services.settings_service import SettingsService, read

BELOW, AT, HEALTHY = "Below Minimum", "At Minimum", "Healthy"
_CENT = Decimal("0.01")


@dataclass(frozen=True)
class Level:
    yarn_type: str  # code
    name: str
    bags: Decimal
    minimum: int
    shortage: Decimal
    status: str


@dataclass(frozen=True)
class Report:
    levels: list[Level] = field(default_factory=list)
    problem: str = ""  # why nothing can be judged; no alert is raised then
    note: str = ""  # the figures are right for this PC but not yet with the server

    @property
    def alerts(self) -> list[Level]:
        return [x for x in self.levels if x.status != HEALTHY]


def offered(conn: sqlite3.Connection, session: Session) -> bool:
    """Who may see the alerts: whoever may see yarn stock and holds the whole stock book it is added up from."""
    can = session.permissions.can
    return (
        is_on(conn, "min_bag_alerts")
        and can("inventory.yarn_stock", "view")
        and can("inventory.movement_history", "view")
        and not {"yarn_type", "balance"} & set(hidden(conn, session, "yarn_stock"))
    )


def minimums(conn: sqlite3.Connection) -> dict[str, int]:
    return dict(read(conn, "min_bag_stock"))


def set_minimum(conn: sqlite3.Connection, session: Session, yarn_type: str, bags: int | None) -> None:
    """None removes the limit. SettingsService refuses anyone but the Owner and checks the number."""
    values = minimums(conn)
    if bags is None:
        values.pop(yarn_type, None)
    else:
        if yarn_type not in {code for code, _ in list_options(conn, "yarn_type", yarn_type)}:
            raise ValidationError("yarn_type", "choose a yarn type from the list")
        values[yarn_type] = bags
    SettingsService(conn, session).set("min_bag_stock", values)


def report(conn: sqlite3.Connection, session: Session) -> Report:
    if not offered(conn, session):
        return Report()
    limits = minimums(conn)
    if not limits:
        return Report()
    stored = {r[0] for r in conn.execute("SELECT key FROM app_setting WHERE key IN (?,?)", (SERVER_KEY, LAST_SYNCED))}
    if SERVER_KEY in stored and LAST_SYNCED not in stored:
        return Report(problem="This PC has not finished its first sync, so stock cannot be judged yet.")
    default = read(conn, "weight_per_bag_lbs")
    lots = {r["id"]: r for r in conn.execute("SELECT id, yarn_type, lbs_per_bag FROM yarn_lot")}
    bags = dict.fromkeys(limits, Decimal(0))
    rows = conn.execute(
        "SELECT lot_id, dsum(quantity) FROM stock_movement_live "
        "WHERE place IN ('tana_store', 'bana_store') AND owner='own' GROUP BY lot_id"
    )
    for lot_id, total in rows:
        pounds = Decimal(total or 0)
        lot = lots.get(lot_id)
        if lot is None:
            if pounds:  # part of the stock cannot be put under a type: a low figure might be false
                return Report(problem="Some yarn lots are not on this PC, so stock cannot be judged yet.")
            continue
        if lot["yarn_type"] not in bags:
            continue
        per_bag = Decimal(lot["lbs_per_bag"] or 0) or default  # returned loom yarn has no bag weight
        bags[lot["yarn_type"]] += pounds / per_bag
    names = dict(conn.execute("SELECT code, name FROM list_item WHERE kind='yarn_type'").fetchall())
    levels = []
    for code, minimum in limits.items():
        have = bags[code].quantize(_CENT, ROUND_HALF_UP)  # judged on the figure that is shown
        status = BELOW if have < minimum else AT if have == minimum else HEALTHY
        shortage = max(minimum - have, Decimal(0)).quantize(_CENT)
        levels.append(Level(code, names.get(code, code), have, minimum, shortage, status))
    levels.sort(key=lambda x: ((BELOW, AT, HEALTHY).index(x.status), x.name.lower()))
    waiting = conn.execute("SELECT count(*) FROM outbox WHERE status NOT IN ('done', 'cancelled')").fetchone()[0]
    note = f"{waiting} entries on this PC are not synced yet." if waiting and SERVER_KEY in stored else ""
    return Report(levels, note=note)


def summary(found: Report) -> str:
    """One line per alert, for the tooltip."""
    return "\n".join(f"{x.name}: {x.bags} bags, minimum {x.minimum} ({x.status})" for x in found.alerts)
