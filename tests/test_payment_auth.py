"""Payment invoices: states, the approval gate on paying entries, amounts in words."""

from dataclasses import replace
from decimal import Decimal

import pytest

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.session import Session
from stockflow.domain.words import rupees_in_words
from stockflow.infrastructure.db.connection import transaction
from stockflow.services import payment_auth as auth

PARTY = "11111111-1111-1111-1111-111111111111"


@pytest.fixture(autouse=True)
def switched_on(conn):
    with transaction(conn):
        conn.execute(
            "INSERT INTO feature_switch (key, enabled, version, updated_at) VALUES (?, 1, 1, 'now')", (auth.SWITCH,)
        )


def session(role="owner"):
    return Session.builtin(role)


def invoice(**over):
    return {
        "recipient_type": "Supplier", "recipient_id": PARTY, "recipient_name": "Ali Traders", "amount": "500",
        "purpose": "yarn", "category": "Supplier payment", "method": "Cash",
    } | over  # fmt: skip


def approve(conn, invoice_id):
    """What the server answer does to this PC."""
    with transaction(conn):
        conn.execute("UPDATE payment_invoice SET status='approved' WHERE id=?", (invoice_id,))


def pay(conn, doc_id, amount="500", party=PARTY, old=None):
    with transaction(conn):
        conn.execute(
            "INSERT OR REPLACE INTO document (id, doc_type, doc_no, doc_date, party_id, data, status, created_at, "
            "updated_at) VALUES (?, 'payment', ?, '2026-12-28', ?, '{}', 'active', 'now', 'now')",
            (doc_id, doc_id, party),
        )
        auth.claim(conn, doc_id, "payment", {"amount": amount, "party_id": party}, party, None, old)


def test_print_moves_a_draft_to_awaiting_signature_and_queues_it(conn):
    service = auth.PaymentAuthService(conn, session())
    one = service.save(invoice())
    service.printed(one)
    row = auth.get(conn, session(), one)
    assert (row["invoice_no"], row["status"]) == ("PI-0001", "awaiting_signature")
    assert [r[0] for r in conn.execute("SELECT rpc FROM outbox ORDER BY seq")] == [auth.RPC, auth.RPC]


def test_paying_needs_an_approved_invoice_for_the_same_party_and_amount(conn):
    one = auth.PaymentAuthService(conn, session()).save(invoice())
    with pytest.raises(ValidationError, match="no approved payment invoice"):
        pay(conn, "PAY-1")
    approve(conn, one)
    with pytest.raises(ValidationError):
        pay(conn, "PAY-1", amount="501")
    pay(conn, "PAY-1")
    assert auth.get(conn, session(), one)["status"] == "paid"


def test_one_invoice_pays_once_and_a_cancelled_payment_frees_it(conn):
    one = auth.PaymentAuthService(conn, session()).save(invoice())
    approve(conn, one)
    pay(conn, "PAY-1")
    with pytest.raises(ValidationError):
        pay(conn, "PAY-2")
    with transaction(conn):
        conn.execute("UPDATE document SET status='cancelled' WHERE id='PAY-1'")
    pay(conn, "PAY-2")


def test_an_approval_without_a_signed_copy_or_a_server_is_refused(conn):
    service = auth.PaymentAuthService(conn, session())
    one = service.save(invoice())
    with pytest.raises(ValidationError, match="signed"):
        service.decide(one, "approve")


def test_a_manager_cannot_decide_by_default(conn):
    one = auth.PaymentAuthService(conn, session()).save(invoice())
    with pytest.raises(PermissionDenied):
        auth.PaymentAuthService(conn, session("manager")).decide(one, "approve")


def test_amount_in_words():
    assert rupees_in_words(Decimal("12345678.50")) == (
        "Rupees One Crore Twenty-Three Lakh Forty-Five Thousand Six Hundred Seventy-Eight and Fifty Paisa Only"
    )


def test_saving_moves_to_pending_verification_unless_kept_as_draft(conn):
    service = auth.PaymentAuthService(conn, session())
    one = service.save(invoice())
    two = service.save(invoice(amount="600"), draft=True)
    states = [auth.get(conn, session(), i)["status"] for i in (one, two)]
    assert states == ["pending_verification", "draft"]


def test_a_second_open_invoice_for_the_same_money_needs_confirmation(conn):
    service = auth.PaymentAuthService(conn, session())
    service.save(invoice())
    with pytest.raises(auth.Duplicate):
        service.save(invoice())
    service.save(invoice(), allow_duplicate=True)


def test_an_accountant_cannot_approve_directly_even_with_the_permission(conn):
    one = auth.PaymentAuthService(conn, session()).save(invoice())
    granted = replace(session("accountant"), permissions=session().permissions)
    with pytest.raises(PermissionDenied, match="accountant"):
        auth.PaymentAuthService(conn, granted).decide(one, "approve_direct")


def test_an_approver_may_approve_directly_without_an_image_and_it_is_sent_to_the_server(conn):
    sent = []

    class Server:
        def call_rpc(self, rpc, params, *, as_user=None):
            sent.append(params["payload"]["action"])
            return {"status": "rejected", "reason": "stop here"}

    one = auth.PaymentAuthService(conn, session()).save(invoice())
    with pytest.raises(ValidationError, match="stop here"):
        auth.PaymentAuthService(conn, session(), Server()).decide(one, "approve_direct")
    assert sent == ["approve_direct"]
    assert auth.get(conn, session(), one)["status"] == "pending_verification"  # nothing is approved locally


@pytest.mark.parametrize(
    ("doc_type", "data", "paid"),
    [
        ("sales_return", {"refund": "200"}, 200),
        ("sales_return", {"refund": "0"}, 0),
        ("expense", {"amount": "5", "paid_from": None}, 0),
        ("final_settlement", {"amount": "0"}, 0),
        ("receipt", {"amount": "900"}, 0),
    ],
)
def test_only_money_going_out_needs_authorization(doc_type, data, paid):
    assert auth.paid_out(doc_type, data) == paid
