"""PF-06 (PRD Part 4 §4.2 rule 6, CC-68): the app's side of server enforcement. What the server no longer sends is
taken off this PC at the next sync, unsent work is kept, and warnings quote no hidden figure."""

import json
import re
from datetime import date
from pathlib import Path

import pytest
from ops_support import World

from stockflow.domain.fields import FIELDS
from stockflow.domain.session import Session
from stockflow.services import field_scrub, masters
from stockflow.services.field_service import FieldService
from stockflow.services.ops import DocumentService, queries
from stockflow.services.settings_service import SettingsService
from stockflow.sync.pull import pull_stream

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

OWNER = Session.builtin("owner", "u1")
MANAGER = Session.builtin("manager", "u2")
MIGRATION = Path(__file__).parents[1] / "supabase/migrations/20270137000000_field_enforcement.sql"


class Server:
    def __init__(self, *keys, rows=()):
        self.keys, self.rows, self.asked = list(keys), list(rows), []

    def pull(self, rpc, params):
        self.asked.append(rpc)
        if rpc == field_scrub.RPC:
            return [{"key": k} for k in self.keys]
        return [r for r in self.rows if r["change_id"] > params["since"]]


def data_of(conn, doc_id):
    return json.loads(conn.execute("SELECT data FROM document WHERE id=?", (doc_id,)).fetchone()[0])


def payload_of(conn, doc_id):
    row = conn.execute("SELECT payload FROM outbox WHERE entity_id=? ORDER BY seq DESC", (doc_id,)).fetchone()
    return json.loads(row[0])["data"]


def synced(conn, *entities):
    conn.execute("UPDATE outbox SET status='done'")
    for table in entities:
        conn.execute(f"UPDATE {table} SET sync_state='synced'")


def sizing(w):
    return {"date": date.today(), "party_id": w.sizer, "lot_id": w.lot("T-031"), "bags": "1", "weight": "100",
            "quality_id": w.quality, "beam_length": "1080", "beams": "2", "rate_basis": "beam"}  # fmt: skip


@pytest.fixture
def world(conn):
    w = World(conn)
    conn.execute("UPDATE party SET default_rate='20000', phone='0300' WHERE id=?", (w.sizer,))
    w.bora()
    return w


def test_server_reveals_match_the_registry():
    block = MIGRATION.read_text().split("-- @reveals")[1].split("-- @end")[0]
    found = {key: set(reveals.split(",")) for key, reveals in re.findall(r"\('([\w.]+)', '\{([^}]*)\}'\)", block)}
    later = (
        r"update public\.field_def set reveals = (reveals \|\| )?'\{([^}]*)\}'"
        r"(?:::text\[\])?\s+where key = '([\w.]+)'"
    )
    for path in sorted(MIGRATION.parent.glob("*.sql")):  # a later screen sets or adds its own, in file order
        for added, reveals, key in re.findall(later, path.read_text()):
            found[key] = set(reveals.split(",")) | (found.get(key, set()) if added else set())
    assert found == {f.key: set(f.reveals) for f in FIELDS.values() if f.reveals}


def test_cc68_a_field_hidden_after_it_arrived_is_removed_at_the_next_sync(conn, world):
    doc = world.save("sizing_input", sizing(world))
    synced(conn, "document", "party", "quality", "employee")
    unsent = world.save("sizing_input", sizing(world))  # not on the server yet
    conn.execute("INSERT INTO sync_cursor (stream, cursor) VALUES ('documents', 9)")
    books = conn.execute("SELECT count(*) FROM ledger_line").fetchone()[0]

    server = Server("sizing_input.rate", "sizing_input.expected_bill", "party.phone", "employee.rate")
    assert field_scrub.refresh(conn, server)

    kept = data_of(conn, doc)
    assert kept["weight"] == "100" and "rate" not in kept and "expected_bill" not in kept
    assert "rate" not in payload_of(conn, doc)
    audit = conn.execute("SELECT detail FROM audit_log WHERE entity_id=?", (doc,)).fetchone()[0]
    assert '"rate"' not in audit
    assert conn.execute("SELECT phone FROM party WHERE id=?", (world.sizer,)).fetchone()[0] is None
    assert conn.execute("SELECT count(*) FROM employee_pay").fetchone()[0] == 0
    assert data_of(conn, unsent)["rate"] == "20000" and payload_of(conn, unsent)["rate"] == "20000"  # untouched
    assert conn.execute("SELECT count(*) FROM sync_cursor").fetchone()[0] == 0  # everything is downloaded again
    assert conn.execute("SELECT count(*) FROM ledger_line").fetchone()[0] == books  # no record is deleted
    assert not field_scrub.refresh(conn, server)  # the same answer changes nothing
    assert field_scrub.refresh(conn, Server())  # shown again: the downloads restart


def test_a_hidden_paid_now_takes_the_amount_off_its_payment(conn, world):
    bora = world.bora(lines=[world.line("T-050", "Tana")], paid_now="100", paid_from=world.account)
    synced(conn, "document")
    field_scrub.refresh(conn, Server("bora_entry.paid_now", "*.bill_total"))
    paid = data_of(conn, data_of(conn, bora)["payment_id"])
    assert "amount" not in paid and "bill_total" not in data_of(conn, bora)


def test_a_master_downloaded_without_a_required_field_gets_the_safe_default(conn):
    row = {"id": "q1", "quality_name": "Q-X", "tana_count": "30", "tana_yarn_type": "Cotton", "bana_count": "30",
           "bana_yarn_type": "Cotton", "epi": "76", "ppi": "68", "width_in": "63", "weave": "Plain",
           "bana_crimp_pct": "5", "wastage_pct": "3", "active": True, "version": 1, "change_id": 1}  # fmt: skip
    stream = masters.stream_of(masters.QUALITY)
    assert pull_stream(conn, Server(rows=[row]), stream) == 1
    assert conn.execute("SELECT tana_crimp_pct FROM quality WHERE id='q1'").fetchone()[0] is not None
    conn.execute("UPDATE quality SET tana_crimp_pct='9' WHERE id='q1'")
    conn.execute("DELETE FROM sync_cursor")
    pull_stream(conn, Server(rows=[row]), stream)  # a value this PC holds is not replaced by the default
    assert str(conn.execute("SELECT tana_crimp_pct FROM quality WHERE id='q1'").fetchone()[0]) == "9"


def test_hidden_values_are_not_uploaded_and_are_still_calculated(conn, world):
    FieldService(conn, OWNER).set("sizing_input.rate", "hidden", role="manager")
    doc = DocumentService(conn, MANAGER).save("sizing_input", sizing(world), accept_warnings=True)
    sent = payload_of(conn, doc)
    assert "rate" not in sent and "expected_bill" not in sent and sent["weight"] == "100"
    assert data_of(conn, doc)["expected_bill"] == "40000"


def test_an_edit_does_not_upload_a_value_this_pc_was_never_sent(conn, world):
    svc = DocumentService(conn, OWNER)
    doc = svc.save("sizing_input", sizing(world), accept_warnings=True)
    conn.execute("UPDATE document SET data=json_remove(data, '$.rate', '$.expected_bill') WHERE id=?", (doc,))
    manager = DocumentService(conn, Session.builtin("manager", "u1"))
    SettingsService(conn, OWNER).set("manager_edit_own_same_day", True)
    manager.save("sizing_input", sizing(world), doc_id=doc, reason="fix", accept_warnings=True)
    assert "rate" not in payload_of(conn, doc)


def test_warnings_and_open_bills_quote_no_hidden_figure(conn, world):
    conn.execute("UPDATE party SET credit_limit='1' WHERE id=?", (world.supplier,))
    plain = queries.limit_warning(conn, world.supplier, OWNER)
    assert "against a limit of" in plain
    FieldService(conn, OWNER).set("payables.balance", "hidden", role="manager")
    said = queries.limit_warning(conn, world.supplier, MANAGER)
    assert said and not any(c.isdigit() for c in said)
    bills = queries.open_bills(conn, world.supplier, date.today(), MANAGER)
    assert bills and "balance" not in bills[0] and "bill_no" in bills[0]
    assert "balance" in queries.open_bills(conn, world.supplier, date.today())[0]
