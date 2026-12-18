"""The filters every Inventory screen shares (PRD Part 6 intro): owner, lot, count, quality and date."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import date
from typing import Any


@dataclass(frozen=True)
class StockFilter:
    """Nothing set = everything. `owner` is "own" or a client's party id.

    `date_to` is "as of": balances count movements up to that day. `date_from` and `places` narrow the movement list
    only, because a balance that starts part-way through is not a balance.
    """

    owner: str = ""
    lot_id: str = ""
    count: str = ""
    quality_id: str = ""
    date_from: date | None = None
    date_to: date | None = None
    places: tuple[str, ...] = ()
    than_id: str = ""
    beam_id: str = ""

    def movement_sql(self, alias: str = "m", *, history: bool = False) -> tuple[str, list[Any]]:
        """AND-clauses over stock_movement_live and their values. Column names are constants; values are bound."""
        parts: list[str] = []
        args: list[Any] = []
        if self.owner == "own":
            parts.append(f"AND {alias}.owner='own'")
        elif self.owner:
            parts.append(f"AND {alias}.owner='client' AND {alias}.owner_party_id=?")
            args.append(self.owner)
        for column, value in (
            ("lot_id", self.lot_id),
            ("quality_id", self.quality_id),
            ("than_id", self.than_id),
            ("beam_id", self.beam_id),
        ):
            if value:
                parts.append(f"AND {alias}.{column}=?")
                args.append(value)
        if self.count:  # a count belongs to a yarn lot or to a beam made from one
            parts.append(
                f"AND ({alias}.lot_id IN (SELECT id FROM yarn_lot WHERE count=?) "  # noqa: S608
                f"OR {alias}.beam_id IN (SELECT id FROM beam WHERE count=?))"
            )
            args += [self.count, self.count]
        if self.date_to:
            parts.append(f"AND {alias}.move_date<=?")
            args.append(self.date_to.isoformat())
        if history:
            if self.date_from:
                parts.append(f"AND {alias}.move_date>=?")
                args.append(self.date_from.isoformat())
            if self.places:
                parts.append(f"AND {alias}.place IN ({','.join('?' * len(self.places))})")
                args.extend(self.places)
        return " ".join(parts), args

    def owner_ok(self, owner: str | None, owner_party_id: str | None) -> bool:
        """For rows read from a view (lot, beam, than) rather than from movements."""
        if not self.owner:
            return True
        if self.owner == "own":
            return owner == "own"
        return owner == "client" and owner_party_id == self.owner
