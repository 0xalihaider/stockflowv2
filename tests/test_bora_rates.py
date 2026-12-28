"""Bora Entry: nothing is assumed about a bag; type any one price and the others follow (F-12)."""

from decimal import Decimal

import pytest
from ops_support import World

from stockflow.domain import formulas
from stockflow.domain.errors import ValidationError


def _line(world, **over):
    line = world.line("", "Bana") | {"bags": "5", "lbs_per_bag": "90", "rate_per_10": ""} | over
    doc = world.save("bora_entry", {"party_id": world.supplier, "owner": "own", "lines": [line]})
    return world.svc.get(doc)["data"]["lines"][0]


@pytest.mark.parametrize(
    "over",
    [
        {"rate_per_bag": "9000", "rate_from": "rate_per_bag"},
        {"amount": "45000", "rate_from": "amount"},
        {"rate_per_10": "1000", "amount": "1", "rate_from": "rate_per_10"},
    ],
)
def test_any_one_price_gives_the_others(conn, over):
    line = _line(World(conn), **over)
    assert (Decimal(line["bill_lbs"]), Decimal(line["rate_per_10"]), Decimal(line["amount"])) == (450, 1000, 45000)


def test_the_bag_weight_is_never_assumed(conn):
    with pytest.raises(ValidationError, match="required"):
        _line(World(conn), lbs_per_bag="", rate_per_10="1000")


def test_a_payable_balance_uses_up_the_credit_limit():
    assert formulas.available_credit(500000, -350000) == 150000
