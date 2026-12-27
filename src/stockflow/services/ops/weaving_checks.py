"""Warnings where one weaving step does not agree with another (switch "weaving_checks"). Each asks for a
confirmation and blocks nothing; with the switch off nothing is asked."""

from __future__ import annotations

from decimal import Decimal
from typing import Any

from stockflow.domain.money import display
from stockflow.services import feature_service, masters
from stockflow.services.ops.base import ZERO, Context
from stockflow.services.settings_service import read


def _warn(ctx: Context, said: str) -> None:
    if feature_service.is_on(ctx.conn, "weaving_checks"):
        ctx.warnings.append(said)


def loom_fits(ctx: Context, loom: dict[str, Any], quality: dict[str, Any]) -> None:
    reed = masters.quality_values(quality).get("reed_width")
    if reed and loom["width_in"] and reed > Decimal(loom["width_in"]):
        _warn(
            ctx,
            f"the reed width {display(reed)} in is more than {loom['loom_no']} takes "
            f"({display(Decimal(loom['width_in']))} in)",
        )


def beam_received(ctx: Context, beam: dict[str, Any]) -> None:
    if ctx.on.isoformat() < beam["doc_date"]:
        _warn(ctx, f"beam {beam['beam_no']} was received only on {beam['doc_date']}, after this date")


def beam_end(ctx: Context, beam: dict[str, Any], end_m: Decimal) -> None:
    if end_m > Decimal(beam["length"]) * Decimal(read(ctx.conn, "beam_unwoven_alert_pct")) / 100:
        _warn(ctx, f"{display(end_m)} m of tana on beam {beam['beam_no']} is unwoven and leaves the beam")


def doffed_over_logged(ctx: Context, beam: dict[str, Any], doffed: Decimal, logged: Decimal) -> None:
    if logged and doffed > logged * (1 + Decimal(read(ctx.conn, "doffing_over_length_pct")) / 100):
        _warn(
            ctx,
            f"{display(doffed)} m doffed from beam {beam['beam_no']}, but Daily Production has only "
            f"{display(logged)} m",
        )


def sized_beams(ctx: Context, beams: list[dict[str, Any]], quality: dict[str, Any]) -> None:
    ends = masters.quality_values(quality).get("total_ends")
    heavy = Decimal(read(ctx.conn, "beam_pickup_alert_pct"))
    for beam in beams:
        if ends and Decimal(beam["ends"]) != ends:
            _warn(ctx, f"beam {beam['beam_no']} has {beam['ends']} ends; the quality has {display(ends, 0)} ends")
        if beam["pickup_pct"] and Decimal(beam["pickup_pct"]) > heavy:
            _warn(
                ctx,
                f"beam {beam['beam_no']} is {display(Decimal(beam['pickup_pct']), 0)}% heavier than the yarn in it",
            )


def weft_type(ctx: Context, lot: dict[str, Any], quality: dict[str, Any]) -> None:
    got, wanted = lot["yarn_type"], quality["bana_yarn_type"]
    if got and wanted and got.casefold() != wanted.casefold():
        _warn(ctx, f"lot {lot['lot_no']} is {got} yarn; the quality's bana is {wanted}")


def shift_output(
    ctx: Context, loom: dict[str, Any], meters: Decimal, stop: Decimal, hours: Decimal, state: str | None
) -> None:
    if meters <= ZERO:
        return
    if stop >= hours * 60:
        _warn(ctx, "the loom is recorded as stopped for the whole shift, yet meters are entered")
    if state == "Repair":
        _warn(ctx, f"{loom['loom_no']} is recorded as in Repair")


def counter(ctx: Context, typed: Decimal, counted: Decimal) -> None:
    if abs(typed - counted) > counted * Decimal(read(ctx.conn, "pick_counter_tolerance_pct")) / 100:
        _warn(ctx, f"the pick counter gives {display(counted)} m, not the {display(typed)} m typed")
