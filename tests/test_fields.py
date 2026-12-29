"""Shipped field defaults (PERM-05, PD-91)."""

from stockflow.domain import fields, settings

COSTS = set(settings.DEFAULTS["cost_fields"])


def test_entry_amounts_are_not_hidden_from_manager_or_accountant_by_default():
    """PD-91: the amounts of one's own entry are shown; cost and profit figures and Viewer stay as before."""

    def level(key, role):
        return fields.resolve(key, user_rules={}, role_rules={}, flags=set(), cost_fields=COSTS, role=role).level

    assert all(key in fields.FIELDS for key in fields.TRANSACTION_MONEY)
    for role in ("manager", "accountant"):
        assert [k for k in fields.TRANSACTION_MONEY if level(k, role) == "hidden"] == []
    for key in ("sales_invoice.cost_of_goods", "sales_invoice.gross_profit", "process_receipt.cost_per_meter"):
        assert level(key, "manager") == "hidden"
    assert level("bora_entry.bill_total", "viewer") == "hidden" and level("sales_invoice.rate", "viewer") == "hidden"
