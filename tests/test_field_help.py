"""Field Help store (PF-08; PRD Part 4 §4.4, Part 14 §10.5, CC-73): shipped texts, Owner edits, reset, sync."""

import json

import pytest
from test_convergence import sync
from test_field_visibility import MANAGER, OWNER, count, other  # noqa: F401  (fixture)

from stockflow.domain.errors import PermissionDenied, ValidationError
from stockflow.domain.field_help import DEFAULTS
from stockflow.domain.fields import FIELDS
from stockflow.domain.permissions import Permissions
from stockflow.domain.session import Session
from stockflow.services.conflict_service import ConflictService
from stockflow.services.field_help_service import FieldHelpService, entry, help_for, stamp
from stockflow.services.field_service import FieldService

pytestmark = pytest.mark.usefixtures("money_rules_apply")  # mechanism tests; policy: test_money_visible.py

KEY = "quality.ppi"
QUALITY_HELP = (
    "quality_name", "tana_count", "tana_yarn_type", "bana_count", "bana_yarn_type", "epi", "ppi", "width_in",
    "weave", "tana_crimp_pct", "bana_crimp_pct", "wastage_pct", "sale_rate",
)  # fmt: skip


# -- shipped defaults --------------------------------------------------------
def test_cc73_default_text_is_served_offline(conn):
    found = entry(conn, KEY)
    assert found.english.startswith("How many bana (weft) threads are packed into one inch of cloth")
    assert found.urdu.startswith("کپڑے کی لمبائی میں ایک انچ کے اندر")
    assert (found.example, found.type, found.formula) == ("68", "Input", "")
    assert found.used_in == "picks for pay, meters from counter, bana per meter"
    assert not found.edited and found.version == 0


def test_cc73_every_shipped_entry_is_a_registered_field_with_both_languages():
    assert set(DEFAULTS) <= set(FIELDS)
    for key, shipped in DEFAULTS.items():
        assert shipped.english and shipped.urdu, key
    assert {f"quality.{name}" for name in QUALITY_HELP} <= set(DEFAULTS)


def test_a_field_without_shipped_text_has_an_empty_entry_and_an_unknown_key_is_refused(conn, monkeypatch):
    monkeypatch.delitem(DEFAULTS, "bora_entry.vehicle_no")  # every key ships with a text; take one away
    assert entry(conn, "bora_entry.vehicle_no").english == ""
    with pytest.raises(ValueError):
        entry(conn, "bora_entry.nothing")


def test_help_says_who_may_edit_the_field_and_is_not_shown_for_a_hidden_one(conn):
    assert help_for(conn, MANAGER, KEY).editable
    FieldService(conn, OWNER).set(KEY, "view", role="manager")
    assert not help_for(conn, MANAGER, KEY).editable
    FieldService(conn, OWNER).set("quality.sale_rate", "hidden", role="manager")
    assert help_for(conn, MANAGER, "quality.sale_rate") is None
    assert help_for(conn, OWNER, "quality.sale_rate").editable


# -- Owner edits -------------------------------------------------------------
def test_an_owner_edit_is_versioned_audited_queued_and_resettable(conn):
    service = FieldHelpService(conn, OWNER)
    shipped = entry(conn, KEY)
    service.edit(KEY, english="Picks in one inch.")
    service.edit(KEY, example="72")
    found = entry(conn, KEY)
    assert (found.english, found.example, found.urdu) == ("Picks in one inch.", "72", shipped.urdu)
    assert found.edited
    service.reset(KEY)
    assert entry(conn, KEY) == shipped
    assert [(h["english"], h["example"]) for h in service.history(KEY)] == [
        (None, None),
        ("Picks in one inch.", "72"),
        ("Picks in one inch.", None),
    ]
    queued = conn.execute("SELECT * FROM outbox ORDER BY seq").fetchall()
    assert [(q["rpc"], q["entity"], q["entity_id"]) for q in queued] == [("sf_set_field_help", "field_help", KEY)] * 3
    logs = conn.execute("SELECT * FROM audit_log ORDER BY rowid").fetchall()
    assert [x["action"] for x in logs] == ["Help text change"] * 3
    assert json.loads(logs[0]["detail"])["new"]["english"] == "Picks in one inch."
    assert json.loads(logs[2]["detail"])["old"]["example"] == "72"


def test_saving_the_same_or_the_shipped_text_records_nothing(conn):
    service = FieldHelpService(conn, OWNER)
    service.edit(KEY, english=entry(conn, KEY).english)
    service.reset(KEY)
    assert count(conn, "field_help") == 0 and count(conn, "outbox") == 0 and count(conn, "audit_log") == 0
    service.edit(KEY, english="Short.")
    service.edit(KEY, english=" Short. ")
    assert count(conn, "field_help") == 1


@pytest.mark.parametrize(
    "session",
    [
        MANAGER,
        Session.builtin("accountant", "u3"),
        Session("u5", "Custom", "clerk", Permissions.of([], ["edit_field_help"])),
        Session("u1", "Owner without the flag", "owner", Permissions.of([])),
    ],
    ids=["manager", "accountant", "custom-with-flag", "owner-without-flag"],
)
def test_others_are_refused_locally(conn, session):
    FieldHelpService(conn, OWNER).edit(KEY, english="Owner text.")
    for act in (lambda s: s.edit(KEY, english="Mine."), lambda s: s.reset(KEY)):
        with pytest.raises(PermissionDenied):
            act(FieldHelpService(conn, session))
    assert count(conn, "field_help") == 1 and count(conn, "outbox") == 1 and count(conn, "audit_log") == 1


@pytest.mark.parametrize(("key", "texts"), [("nothing.x", {"english": "a"}), (KEY, {"urdu": "  "})])
def test_a_bad_edit_is_refused_and_nothing_is_saved(conn, key, texts):
    with pytest.raises(ValidationError):
        FieldHelpService(conn, OWNER).edit(key, **texts)
    assert count(conn, "field_help") == 0 and count(conn, "outbox") == 0


# -- sync --------------------------------------------------------------------
class Server:
    """Mirrors sf_set_field_help and sf_pull_field_help."""

    def __init__(self):
        self.rows = []

    def call_rpc(self, rpc, params, *, as_user=None):
        assert rpc == "sf_set_field_help"
        p = params["payload"]
        version = max((r["version"] for r in self.rows if r["field_key"] == p["field_key"]), default=0)
        if version != p["base_version"]:
            return {"status": "conflict", "reason": "changed on another computer", "version": version}
        row = {k: p[k] for k in ("field_key", "english", "urdu", "example", "used_in")}
        self.rows.append(row | {"id": p["field_key"], "version": version + 1, "change_id": len(self.rows) + 1})
        return {"status": "applied", "version": version + 1}

    def pull(self, rpc, params):
        if rpc != "sf_pull_field_help":
            return []
        return [r for r in self.rows if r["change_id"] > params["since"]][: params["max_rows"]]


def states(conn):
    return [tuple(r) for r in conn.execute("SELECT version, sync_state FROM field_help ORDER BY version, seq")]


def test_edits_and_history_reach_the_other_pc(qtbot, conn, db_path, other):  # noqa: F811
    server = Server()
    other_conn, other_path = other
    FieldHelpService(conn, OWNER).edit(KEY, english="One.")
    FieldHelpService(conn, OWNER).edit(KEY, english="Two.")  # second edit before upload
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    assert entry(other_conn, KEY).english == "Two." and entry(other_conn, KEY).version == 2
    assert states(conn) == states(other_conn) == [(1, "synced"), (2, "synced")]


def clash(qtbot, conn, db_path, other, *second):  # noqa: F811
    server = Server()
    other_conn, other_path = other
    FieldHelpService(conn, OWNER).edit(KEY, english="First PC.")
    FieldHelpService(other_conn, OWNER).edit(KEY, english="Second PC.")
    for text in second:
        FieldHelpService(other_conn, OWNER).edit(KEY, english=text)
    sync(qtbot, db_path, server)
    sync(qtbot, other_path, server)
    conflicts = ConflictService(other_conn, OWNER)
    item = conflicts.list_open()[0]
    assert item.status == "conflict" and entry(other_conn, KEY).english == (second or ("Second PC.",))[-1]
    return server, other_conn, other_path, conflicts, item


def test_cancelling_a_clashing_edit_takes_the_server_text(qtbot, conn, db_path, other):  # noqa: F811
    server, other_conn, other_path, conflicts, item = clash(qtbot, conn, db_path, other)
    conflicts.cancel(item.seq, "keep the other text")
    sync(qtbot, other_path, server)
    assert entry(other_conn, KEY).english == "First PC."


def test_resending_a_clashing_edit_makes_it_the_next_version(qtbot, conn, db_path, other):  # noqa: F811
    server, other_conn, other_path, conflicts, item = clash(qtbot, conn, db_path, other)
    conflicts.resend(item.seq, "my text is right")
    sync(qtbot, other_path, server)
    sync(qtbot, db_path, server)
    assert entry(conn, KEY).english == entry(other_conn, KEY).english == "Second PC."
    assert states(other_conn) == [(1, "synced"), (2, "synced")]


@pytest.mark.parametrize("decision", ["resend", "cancel"])
def test_a_clash_with_two_unsent_edits_leaves_none_pending(qtbot, conn, db_path, other, decision):  # noqa: F811
    server, other_conn, other_path, conflicts, item = clash(qtbot, conn, db_path, other, "Third.")
    getattr(conflicts, decision)(item.seq, "decided")
    sync(qtbot, other_path, server)
    FieldHelpService(other_conn, OWNER).edit(KEY, example="70")
    sync(qtbot, other_path, server)
    expected = "Third." if decision == "resend" else "First PC."
    assert entry(other_conn, KEY).english == expected and entry(other_conn, KEY).example == "70"
    assert {s for _, s in states(other_conn)} <= {"synced", "cancelled"}


def test_bug21_an_old_sheet_does_not_undo_a_later_edit(conn):
    service = FieldHelpService(conn, OWNER)
    exported = {"key": KEY, "english": entry(conn, KEY).english, "stamp": stamp(entry(conn, KEY))}
    service.edit(KEY, english="Edited on screen after the export")
    assert service.import_texts([exported]) == (0, [], [KEY])
    assert entry(conn, KEY).english == "Edited on screen after the export"
    fresh = exported | {"stamp": stamp(entry(conn, KEY)), "english": "From a new sheet"}
    assert service.import_texts([fresh]) == (1, [], [])
    assert service.import_texts([{"key": KEY, "english": "A sheet without a stamp"}]) == (1, [], [])
