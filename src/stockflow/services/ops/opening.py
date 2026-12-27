"""Opening Stock (PRD Part 8 §4.9; BR-47, INV-17, PERM-08): what the factory holds on the day it starts.

Owner only, and closed once any month is locked (PD-79). Beams on a loom and cloth at a processor are entered
here as ready beams and grey thans, then loaded or issued by the normal entries. Party, cash, bank and worker
openings are on their masters. Keep in step with private.doc_opening.
"""

from __future__ import annotations

import uuid
from decimal import Decimal
from typing import Any

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.services import masters
from stockflow.services.ops.base import (
    Built,
    Context,
    DocType,
    choice,
    need,
    need_party,
    number,
    q6,
    s,
    text,
)
from stockflow.services.ops.sizing import beam_rows
from stockflow.services.posting import Posting
from stockflow.services.settings_service import read

_CLIENT = "Job Work Client"
_STORE = {"Tana": "tana_store", "Bana": "bana_store"}
_PLACE = {"printed": "printed", "packed": "packed", "fent": "fents"}


def _owner(ctx: Context, data: dict[str, Any]) -> tuple[str, str | None]:
    owner = choice(data, "owner", ("own", "client"), "own")
    if owner == "own":
        return owner, None
    return owner, need_party(ctx.conn, data.get("party_id"), _CLIENT)["id"]


def _unique(ctx: Context, view: str, column: str, value: str, taken: set[str], name: str) -> str:
    used = ctx.conn.execute(f"SELECT 1 FROM {view} WHERE lower({column})=lower(?)", (value,)).fetchone()  # noqa: S608
    if used or value.casefold() in taken:
        raise ValidationError(name, f"{value} is already used")
    taken.add(value.casefold())
    return value


class _Opening(DocType):
    menu, series = "inventory.opening_stock", "opening_stock"

    def build(self, ctx: Context, data: dict[str, Any]) -> Built:
        if ctx.session.role != "owner":
            raise PermissionDenied("Only the Owner enters opening stock")
        if ctx.conn.execute("SELECT 1 FROM month_lock WHERE locked=1").fetchone():
            raise ValidationError("date", "opening stock is closed: a month has been locked")
        if read(ctx.conn, "opening_stock_closed"):
            raise ValidationError("date", "opening stock is closed (Settings)")
        owner, party_id = _owner(ctx, data)
        head = {"date": ctx.on.isoformat(), "owner": owner, "owner_party_id": party_id, "party_id": party_id}
        return self.rows(ctx, data, head)

    def rows(self, ctx: Context, data: dict[str, Any], head: dict[str, Any]) -> Built:
        raise NotImplementedError

    def lines(self, data: dict[str, Any], key: str) -> list[dict[str, Any]]:
        raw = data.get(key) or []
        if not raw:
            raise ValidationError(key, "add at least one line")
        return list(raw)


class OpeningYarn(_Opening):
    name, title = "opening_yarn", "Opening Yarn"

    def rows(self, ctx: Context, data: dict[str, Any], head: dict[str, Any]) -> Built:
        taken: set[str] = set()
        lines: list[dict[str, Any]] = []
        for line in self.lines(data, "lines"):
            use = choice(line, "use", tuple(_STORE), "Tana")
            lbs = number(line, "total_lbs", positive=True)
            per_lb = number(line, "cost_per_lb", default="0")
            lot_no = _unique(ctx, "yarn_lot", "lot_no", text(line, "lot_no", required=True), taken, "lot_no")
            lines.append(
                {
                    "id": line.get("id") or str(uuid.uuid4()),
                    "lot_no": lot_no,
                    "yarn_type": text(line, "yarn_type", required=True),
                    "count": s(number(line, "count", positive=True)),
                    "use": use,
                    "total_lbs": s(lbs),
                    "cost_per_lb": s(per_lb),
                    "rate_per_10": s(per_lb * 10),
                }
            )

        def post(p: Posting) -> None:
            for x in lines:
                p.movement(
                    "opening", _STORE[x["use"]], x["total_lbs"], "lbs", lot_id=x["id"], owner=head["owner"],
                    owner_party_id=head["owner_party_id"],
                )  # fmt: skip

        return Built(head | {"lines": lines}, post, creates=[f"lot:{x['id']}" for x in lines])


class OpeningBeams(_Opening):
    name, title = "opening_beams", "Opening Beams"

    def rows(self, ctx: Context, data: dict[str, Any], head: dict[str, Any]) -> Built:
        quality = need(ctx.conn, "quality", data.get("quality_id"), "quality_id")
        ends = masters.quality_values(quality)["total_ends"]
        count = Decimal(quality["tana_count"])
        beams = beam_rows(ctx, self.lines(data, "beams_in"), ends, count, per_row_count=True)

        def post(p: Posting) -> None:
            for beam in beams:
                p.movement(
                    "opening", "beams_ready", 1, "beam", beam_id=beam["id"], owner=head["owner"],
                    owner_party_id=head["owner_party_id"],
                )  # fmt: skip

        out = head | {"quality_id": quality["id"], "count": s(count), "beams_in": beams}
        return Built(out, post, creates=[f"beam:{b['id']}" for b in beams])


class OpeningThans(_Opening):
    name, title = "opening_than", "Opening Grey Cloth"

    def rows(self, ctx: Context, data: dict[str, Any], head: dict[str, Any]) -> Built:
        quality = need(ctx.conn, "quality", data.get("quality_id"), "quality_id")
        taken: set[str] = set()
        pieces = []
        for line in self.lines(data, "pieces"):
            than_no = _unique(ctx, "than", "than_no", text(line, "than_no", required=True), taken, "than_no")
            meters = number(line, "meters", positive=True)
            per_m = number(line, "cost_per_m", default="0")
            pieces.append(
                {
                    "id": line.get("id") or str(uuid.uuid4()),
                    "than_no": than_no,
                    "doc_date": head["date"],
                    "quality_id": quality["id"],
                    "meters": s(meters),
                    "grade": text(line, "grade", required=True),
                    "cost_per_m": s(per_m),
                    "cost": s(q6(per_m * meters)) if per_m else None,
                    "owner": head["owner"],
                    "owner_party_id": head["owner_party_id"],
                }
            )

        def post(p: Posting) -> None:
            for x in pieces:
                p.movement(
                    "opening", "grey_cloth", x["meters"], "m", than_id=x["id"], quality_id=quality["id"],
                    grade=x["grade"], owner=head["owner"], owner_party_id=head["owner_party_id"],
                )  # fmt: skip

        out = head | {"quality_id": quality["id"], "pieces": pieces}
        return Built(out, post, creates=[f"than:{x['id']}" for x in pieces])


class OpeningLots(_Opening):
    name, title = "opening_lot", "Opening Printed, Packed and Fents"

    def rows(self, ctx: Context, data: dict[str, Any], head: dict[str, Any]) -> Built:
        quality = need(ctx.conn, "quality", data.get("quality_id"), "quality_id")
        kind = choice(data, "kind", tuple(_PLACE), "printed")
        unit = "pcs" if kind == "packed" else "m"
        taken: set[str] = set()
        lots = []
        for line in self.lines(data, "lots"):
            lot_no = _unique(ctx, "processed_lot", "lot_no", text(line, "lot_no", required=True), taken, "lot_no")
            lots.append(
                {
                    "id": line.get("id") or str(uuid.uuid4()),
                    "lot_no": lot_no,
                    "kind": kind,
                    "quality_id": quality["id"],
                    "design_id": None,
                    "colour_way": text(line, "colour_way"),
                    "grade": "Fent" if kind == "fent" else text(line, "grade", required=True),
                    "owner": head["owner"],
                    "owner_party_id": head["owner_party_id"],
                    "order_id": None,
                    "quantity": s(number(line, "quantity", positive=True)),
                    "unit": unit,
                    "cost_per_unit": s(number(line, "cost_per_unit", default="0")),
                    "sources": [],
                }
            )

        def post(p: Posting) -> None:
            for x in lots:
                p.movement(
                    "opening", _PLACE[kind], x["quantity"], unit, quality_id=quality["id"], grade=x["grade"],
                    owner=head["owner"], owner_party_id=head["owner_party_id"], **{f"{kind}_lot_id": x["id"]},
                )  # fmt: skip

        out = head | {"quality_id": quality["id"], "kind": kind, "lots": lots}
        if kind == "packed" and data.get("piece_length_m") not in (None, ""):  # lets the pieces be opened later
            out["piece_length_m"] = s(number(data, "piece_length_m", positive=True))
        prefix = {"printed": "plot", "packed": "klot", "fent": "flot"}[kind]
        return Built(out, post, creates=[f"{prefix}:{x['id']}" for x in lots])


class OpeningWaste(_Opening):
    name, title = "opening_waste", "Opening Waste"

    def rows(self, ctx: Context, data: dict[str, Any], head: dict[str, Any]) -> Built:
        if head["owner"] != "own":  # BUG-03: waste stock has no client owner, so it is never taken as ours
            raise ValidationError("owner", "opening waste can only be our own")
        source = choice(data, "waste_source", ("sizing", "bana", "beam_ends"), "sizing")
        lbs = number(data, "lbs", positive=True)

        def post(p: Posting) -> None:
            p.movement("opening", "waste", lbs, "lbs", waste_source=source)

        out = head | {"owner": "own", "owner_party_id": None, "party_id": None, "waste_source": source, "lbs": s(lbs)}
        return Built(out, post)
