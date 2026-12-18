"""P4-01 to P4-03: all §7.1 party fields, checks, and the opening balance in the ledger."""

import json
from datetime import date
from decimal import Decimal

import pytest
from masters_support import FakeServer, push

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.permissions import Permissions, builtin
from stockflow.domain.session import Session
from stockflow.infrastructure.db.connection import connect
from stockflow.infrastructure.db.migrations import available, migrate
from stockflow.services import books
from stockflow.services.conflict_service import ConflictService
from stockflow.services.party_service import PartyInput, PartyService
from stockflow.services.posting import line_id
from stockflow.services.settings_service import SettingsService

OWNER = Session.builtin("owner", "u1")


def party(**changes):
    return PartyInput(**({"party_name": "Example Textiles", "party_type": "Company", "roles": ("Buyer",)} | changes))


def stored(conn, pid):
    return PartyService(conn, OWNER).get(pid)


def test_every_prd_field_is_saved(conn):
    pid = PartyService(conn, OWNER).create(
        party(contact_person="Bilal", phone="0300", address="Main Rd", city="Faisalabad", ntn="N", strn="S",
              cnic="C", credit_limit="300,000", credit_days="30", over_limit_action="block",
              overdue_block_days="60", default_rate="200")
    )  # fmt: skip
    row = stored(conn, pid)
    assert (row["contact_person"], row["address"], row["ntn"], row["strn"], row["cnic"]) == (
        "Bilal", "Main Rd", "N", "S", "C")  # fmt: skip
    assert (row["credit_limit"], row["credit_days"], row["overdue_block_days"], row["default_rate"]) == (
        Decimal("300000"), 30, 60, Decimal("200"))  # fmt: skip
    assert row["over_limit_action"] == "block" and row["active"] == 1


def test_amounts_are_stored_exactly(conn):
    pid = PartyService(conn, OWNER).create(party(credit_limit="1234567890123456.78"))
    assert stored(conn, pid)["credit_limit"] == Decimal("1234567890123456.78")


def test_over_limit_action_defaults_from_settings(conn):
    service = PartyService(conn, OWNER)
    assert stored(conn, service.create(party()))["over_limit_action"] == "warn"
    SettingsService(conn, OWNER).set("over_limit_action", "block")
    assert stored(conn, service.create(party(party_name="B")))["over_limit_action"] == "block"


@pytest.mark.parametrize(
    "bad",
    [
        {"party_name": " "}, {"party_type": "Firm"}, {"roles": ()}, {"roles": ("Pilot",)}, {"credit_limit": "-1"},
        {"credit_limit": "lots"}, {"credit_days": "1.5"}, {"credit_days": "-1"}, {"over_limit_action": "ignore"},
        {"default_rate": "-2"}, {"opening_balance": "-5"}, {"opening_side": "nobody"},
    ],
)  # fmt: skip
def test_every_check(conn, bad):
    with pytest.raises(ValidationError):
        PartyService(conn, OWNER).create(party(**bad))
    assert conn.execute("SELECT count(*) FROM outbox").fetchone()[0] == 0


@pytest.mark.parametrize("role", ["accountant", "viewer"])
def test_roles_that_may_not_add(conn, role):
    with pytest.raises(PermissionDenied):
        PartyService(conn, Session.builtin(role, "u")).create(party())


def test_manager_adds_but_sets_no_limit_and_no_opening_balance(conn):
    manager = PartyService(conn, Session.builtin("manager", "m"))
    for extra in ({"credit_limit": "1,000"}, {"opening_balance": "1,000"}):
        with pytest.raises(PermissionDenied):
            manager.create(party(**extra))
    manager.create(party(credit_limit="0"))


def test_opening_balance_needs_the_manual_ledger_permission(conn):
    keys = [("masters.parties", a) for a in ("view", "add", "edit")]
    clerk = PartyService(conn, Session("c", "C", "clerk", Permissions.of(keys)))
    with pytest.raises(PermissionDenied):
        clerk.create(party(opening_balance="10"))
    assert builtin("accountant").can("finance.manual_ledger", "add")


@pytest.mark.parametrize(("side", "balance"), [("they_owe", "50000"), ("we_owe", "-50000")])
def test_opening_balance_posts_once(conn, side, balance):
    service = PartyService(conn, OWNER)
    pid = service.create(party(opening_balance="50,000", opening_side=side, opening_date=date(2026, 12, 1)))
    server = FakeServer()
    push(conn, server)
    conn.execute("UPDATE outbox SET status='pending'")  # the reply was lost: send it again
    push(conn, server)
    assert books.party_balance(conn, pid) == Decimal(balance)
    assert opening_lines(conn) == [("2026-12-01", "opening")]
    download_server_line(conn, server, pid)  # the server's own line must not count a second time
    assert books.party_balance(conn, pid) == Decimal(balance)
    assert len(opening_lines(conn)) == 1 and len(server.seen) == 1


def opening_lines(conn):
    rows = conn.execute("SELECT entry_date, source_type FROM ledger_line_live WHERE source_type='opening'")
    return [tuple(r) for r in rows]


def download_server_line(conn, server, pid, amount=None):
    """What private.party_after writes for the first save, as the pull stores it."""
    _, payload = server.calls[0]
    value = amount or payload["opening_balance"]
    debit, credit = (value, "0") if payload["opening_side"] == "they_owe" else ("0", value)
    conn.execute(
        "INSERT INTO ledger_line (id, entry_date, party_id, debit, credit, source_type, source_id, source_no, "
        "created_at) VALUES (?,?,?,?,?,'opening',?,'OPENING','t')",
        (line_id(payload["client_doc_id"], "ledger_line", 1), payload["opening_date"], pid, debit, credit, pid),
    )


def test_changing_the_opening_balance_needs_a_reason_and_replaces_it(conn):
    service = PartyService(conn, OWNER)
    pid = service.create(party(opening_balance="100"))
    with pytest.raises(ValidationError, match="opening_reason"):
        service.update(pid, party(opening_balance="80"))
    service.update(pid, party(opening_balance="80", opening_reason="typed wrong"))
    assert books.party_balance(conn, pid) == 80 and len(opening_lines(conn)) == 1
    service.update(pid, party(opening_balance="80", city="Multan"))
    assert books.party_balance(conn, pid) == 80
    service.update(pid, party(opening_balance="0", opening_reason="none owed"))
    assert books.party_balance(conn, pid) == 0 and opening_lines(conn) == []


class Refusing(FakeServer):
    def call_rpc(self, rpc, params, *, as_user=None):
        return {"status": "rejected", "reason": "the month is locked"}


def refused_change(conn):
    """A party the server holds with 100, then two changes of which the server refuses the first."""
    service = PartyService(conn, OWNER)
    pid = service.create(party(opening_balance="100"))
    server = FakeServer()
    push(conn, server)
    download_server_line(conn, server, pid)
    service.update(pid, party(opening_balance="80", opening_reason="typed wrong"))
    service.update(pid, party(opening_balance="60", opening_reason="again"))
    push(conn, Refusing())
    return pid


def test_a_refused_change_does_not_count(conn):
    pid = refused_change(conn)
    assert books.party_balance(conn, pid) == 100


@pytest.mark.parametrize("action", ["resend", "cancel"])
def test_resolving_a_refused_change_never_doubles_the_opening_balance(conn, action):
    pid = refused_change(conn)
    resolver = ConflictService(conn, OWNER)
    getattr(resolver, action)(resolver.list_open()[0].seq, "sorted out")
    assert books.party_balance(conn, pid) == 60  # the newest figure is what goes up next
    assert len(opening_lines(conn)) == 1
    pending = conn.execute("SELECT payload FROM outbox WHERE status='pending'").fetchall()
    assert all(json.loads(r[0])["opening_reason"] for r in pending)


def test_balances_show_only_to_ledger_viewers(conn):
    PartyService(conn, OWNER).create(party(credit_limit="300000", opening_balance="80000"))
    row = PartyService(conn, OWNER).list_page()[0]
    assert (row["current_balance"], row["available_credit"]) == (80000, 220000)
    row = PartyService(conn, Session.builtin("manager", "m")).list_page()[0]
    assert "current_balance" not in row and "available_credit" not in row


def test_deactivate_keeps_the_record(conn):
    service = PartyService(conn, OWNER)
    pid = service.create(party())
    service.set_active(pid, False)
    assert service.list_page() == [] and len(service.list_page(active_only=False)) == 1
    with pytest.raises(PermissionDenied):
        PartyService(conn, Session.builtin("manager", "m")).set_active(pid, True)


def test_upgrading_keeps_saved_parties_and_their_amounts(tmp_path):
    conn = connect(tmp_path / "old.sqlite3")
    for number, _name, sql in available():
        if number <= 16:
            conn.executescript(f"BEGIN;\n{sql}\nPRAGMA user_version = {number};\nCOMMIT;")
    conn.execute(
        "INSERT INTO party (id, party_code, party_name, party_type, roles, city, credit_limit, version, sync_state, "
        "created_at, updated_at) VALUES ('p1','P-0001','Old','Company','[\"Buyer\"]','Lahore','300000',2,"
        "'synced','t','t')"
    )
    migrate(conn, tmp_path / "backups")
    row = PartyService(conn, OWNER).get("p1")
    assert (row["party_code"], row["city"], row["credit_limit"], row["version"]) == ("P-0001", "Lahore", 300000, 2)
    assert (row["over_limit_action"], row["current_balance"]) == ("warn", 0)
    assert list((tmp_path / "backups").iterdir())
    conn.close()
