"""Writes supabase/tests/zz_parity_test.sql: the app's own saves, replayed on the server (ADR-0003 point 7).

The scenario runs here on a throwaway SQLite database with fixed ids and times. The SQL test sends the same payloads
to the server functions and checks that every document and every book line comes out the same, then tries the
refused, duplicate and clashing cases. Run `uv run python tools/gen_parity_test.py` after changing either side;
tests/test_parity_sql.py fails when the file is stale.
"""

from __future__ import annotations

# ruff: noqa: S608, E501
import json
import sys
import tempfile
import uuid
from datetime import date
from decimal import Decimal
from pathlib import Path
from unittest.mock import patch

ROOT = Path(__file__).resolve().parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "tests")]
TARGET = ROOT / "supabase" / "tests" / "zz_parity_test.sql"
OWNER_ID = "e0000000-0000-0000-0000-0000000000a1"
STAMP = "2026-12-18T00:00:00.000+00:00"

# table -> columns that must match the server line for line
BOOKS = {
    "stock_movement": "place quantity unit lot_id beam_id than_id quality_id grade loom_id owner owner_party_id "
    "waste_source source_type source_id source_no move_date reverses_id",
    "ledger_line": "party_id debit credit source_type source_id source_no entry_date reverses_id",
    "cash_line": "account_id money_in money_out source_type source_id entry_date reverses_id",
    "bill": "direction party_id bill_no total due_date source_id",
    "bill_allocation": "bill_id amount source_type source_id entry_date reverses_id",
    "bill_void": "bill_id",
    "gatepass": "gatepass_no direction party_id source_id returnable",
    "gatepass_event": "gatepass_id kind",
}
_NUMERIC = {"quantity", "debit", "credit", "money_in", "money_out", "total", "amount"}


class _Server:
    def __init__(self) -> None:
        self.calls: list[tuple[str, dict]] = []

    def call_rpc(self, rpc, params, *, as_user=None):
        payload = params["payload"]
        self.calls.append((rpc, payload))
        return {"status": "applied", "version": payload["base_version"] + 1, "party_code": None}


def _scenario(conn):
    from ops_support import World

    from stockflow.domain.session import Session
    from stockflow.services.settings_service import SettingsService
    from stockflow.sync.engine import SyncEngine
    from stockflow.sync.worker import APPLIERS

    server = _Server()
    owner = Session.builtin("owner", OWNER_ID)

    def push():
        SyncEngine(conn, server, APPLIERS).run_once()

    with patch("ops_support.OWNER", owner):
        w = World(conn, owner)
        push()

        def step(result):
            push()
            return result

        def edit(doc, kind, **change):
            data = w.svc.get(doc)["data"] | change
            return step(w.save(kind, data, doc_id=doc, reason="corrected"))

        def cancel(doc):
            w.svc.cancel(doc, "entered in error")
            push()

        first = step(w.bora(paid_now="100000", paid_from=w.account))
        lines = w.svc.get(first)["data"]["lines"]
        lines[1] |= {"bags": "6", "total_lbs": None, "rate_per_10": "3050"}
        edit(first, "bora_entry", lines=lines, paid_now="90000")
        pay = {"date": date(2026, 12, 2), "party_id": w.supplier, "account_id": w.account, "mode": "Cash"}
        payment = step(w.save("payment", pay | {"amount": "300000"}))  # the rest stays as an advance
        step(w.bora(date=date(2026, 12, 2), lines=[w.line("T-040", "Tana", bags="3", rate="2990.5")]))
        cancel(payment)
        payment = step(w.save("payment", pay | {"amount": "90000", "mode": "Cheque", "cheque_no": "1"}))
        edit(payment, "payment", amount="80000", allocations=None)

        si = step(w.sizing_input())
        spare = step(w.sizing_input(lot_id=w.lot("T-040"), weight="100", beams="1", beam_length="100",
                                    rate="7.5", rate_basis="lb"))  # fmt: skip
        cancel(spare)
        one = [{"beam_no": "BM-0101", "ends": "4788", "length": "1080", "weight": "248"}]
        two = [{"beam_no": "BM-0102", "ends": "4788", "length": "1080", "weight": "248.3"}]
        step(w.sizing_output(si, beams_in=one, returned="0", close=False, bill="20000"))
        closing = step(w.sizing_output(si, beams_in=two, returned="38", bill="20000"))
        edit(closing, "sizing_output", returned="37.5")

        order = step(w.save("job_order", {"date": date(2026, 12, 1), "party_id": w.client, "quality_id": w.quality,
                                          "meters": "1000", "rate": "0.30", "wastage_pct": "3"}))  # fmt: skip
        step(w.save("client_beams", {"date": date(2026, 12, 2), "party_id": w.client, "quality_id": w.quality,
                                     "order_id": order,
                                     "beams_in": [{"beam_no": "CB-1", "length": "900"}]}))  # fmt: skip
        step(w.bora(party_id=w.client, owner="client", order_id=order, lines=[w.line("C-9", "Bana", rate="0")]))
        edit(order, "job_order", meters="1200")

        load = step(w.save("beam_loading", {"date": date(2026, 12, 9), "loom_id": w.loom,
                                            "beam_id": w.beam("BM-0101")}))  # fmt: skip
        step(w.production())
        SettingsService(conn, owner).set("bana_wastage_posting", "entry")
        push()
        night = step(w.production(shift="Night", bana_lbs="7.25", stop_min="0"))
        edit(night, "production", meters="31.5")
        SettingsService(conn, owner).set("bana_wastage_posting", "doffing")
        push()
        step(w.production(date=date(2026, 12, 11), meters="33.333", bana_lbs="8"))
        than = step(w.save("doffing", {"date": date(2026, 12, 11), "loom_id": w.loom, "meters": "95",
                                       "grade": "B", "weight_kg": "18.2"}))  # fmt: skip
        edit(than, "doffing", meters="96.5")
        step(w.save("loom_state", {"date": date(2026, 12, 12), "loom_id": w.loom, "state": "Repair"}))
        finish = step(w.save("beam_finish", {"date": date(2026, 12, 20), "load_id": load}))
        cancel(finish)
        step(w.save("beam_finish", {"date": date(2026, 12, 21), "load_id": load}))

        # Part 7 §4.3: the client's cloth is woven on its own beam and delivered, with the conversion bill
        step(w.save("beam_loading", {"date": date(2026, 12, 21), "loom_id": w.loom, "beam_id": w.beam("CB-1")}))
        step(w.production(date=date(2026, 12, 21), bana_lot_id=w.lot("C-9"), meters="30", bana_lbs="7"))
        cloth = step(w.save("doffing", {"date": date(2026, 12, 21), "loom_id": w.loom, "meters": "30", "grade": "A"}))
        delivery = step(w.save("job_work_delivery", {"date": date(2026, 12, 22), "order_id": order,
                                                     "lines": [{"than_id": cloth}], "vehicle_no": "LEB-77"}))  # fmt: skip
        cancel(delivery)
        step(w.save("job_work_delivery", {"date": date(2026, 12, 22), "order_id": order,
                                          "lines": [{"than_id": cloth}]}))  # fmt: skip

        # Part 6: waste sold (with and without Paid Now), counting differences in every store
        from ops_support import party

        from stockflow.services.ops.inventory import waste_groups

        buyer = party(conn, "Example Waste Dealer", "Waste Buyer", credit_days=30)
        push()
        in_stock = sum((g["lbs"] for g in waste_groups(conn)), Decimal(0))
        first = (in_stock / 8).quantize(Decimal("0.001"))
        sale = step(w.save("waste_sale", {"date": date(2026, 12, 22), "party_id": buyer, "weight": str(first),
                                          "rate": "40", "received_now": "300", "received_into": w.account}))  # fmt: skip
        edit(sale, "waste_sale", weight=str(first * 2))
        cancel(sale)
        step(w.save("waste_sale", {"date": date(2026, 12, 23), "party_id": buyer, "weight": str(first * 3),
                                   "rate": "42.5", "vehicle_no": "LEA-123"}))  # fmt: skip
        left = sum((g["lbs"] for g in waste_groups(conn, "sizing")), Decimal(0))
        step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "waste", "waste_source": "sizing",
                                         "counted": str(left + Decimal("0.5")), "adjust_reason": "Found a bag"}))  # fmt: skip
        ends = sum((g["lbs"] for g in waste_groups(conn, "beam_ends")), Decimal(0))
        step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "waste", "waste_source": "beam_ends",
                                         "counted": str(ends - 5), "adjust_reason": "Sold by weight"}))  # fmt: skip
        bana = w.stock("bana_store", lot_id=w.lot("B-032"))
        adjustment = step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "bana_store",
                                                      "lot_id": w.lot("B-032"), "counted": str(bana - 3),
                                                      "adjust_reason": "Bag weight short"}))  # fmt: skip
        edit(adjustment, "stock_adjustment", counted=str(bana - 4))
        step(w.save("stock_adjustment", {"date": date(2026, 12, 24), "place": "grey_cloth", "than_id": than,
                                         "counted": str(w.stock("grey_cloth", than_id=than) - Decimal("1.5")),
                                         "adjust_reason": "Cut for a sample"}))  # fmt: skip
    return server.calls


def _local_checks(conn) -> str:
    out = []
    for table, columns in BOOKS.items():
        names = ["id", *columns.split()]
        rows = conn.execute(f"SELECT {', '.join(names)} FROM {table} ORDER BY id").fetchall()  # noqa: S608
        records = [
            {n: (bool(v) if n == "returnable" else str(v) if isinstance(v, Decimal) else v)
             for n, v in zip(names, row, strict=True)}
            for row in rows
        ]  # fmt: skip
        select = ", ".join(f"round(x.{n}::numeric, 6)" if n in _NUMERIC else f"x.{n}::text" for n in names)
        server = ", ".join(f"round(t.{n}, 6)" if n in _NUMERIC else f"t.{n}::text" for n in names)
        types = ", ".join(f"{n} text" for n in names)
        body = json.dumps(records, separators=(",", ":"))
        if "returnable" in names:
            types = types.replace("returnable text", "returnable boolean")
        out.append(
            f"    select count(*) into n from (select {select} from jsonb_to_recordset($j${body}$j$) x({types})\n"
            f"        except select {server} from public.{table} t) d;\n"
            f"    assert n = 0, '{table}: ' || n || ' line(s) of the app are missing or differ on the server';\n"
            f"    select count(*) into n from public.{table} t where t.created_by = '{OWNER_ID}';\n"
            f"    assert n = {len(records)}, '{table}: the server has ' || n || ' lines, the app {len(records)}';\n"
        )
    documents = [
        {"id": r[0], "status": r[1], "doc_no": r[2], "data": json.loads(r[3])}
        for r in conn.execute("SELECT id, status, doc_no, data FROM document ORDER BY id")
    ]
    body = json.dumps(documents, separators=(",", ":"))
    out.append(
        f"    for doc in select * from jsonb_to_recordset($j${body}$j$)\n"
        "               x(id uuid, status text, doc_no text, data jsonb) loop\n"
        "        select * into row_ from public.document where id = doc.id;\n"
        "        assert row_.status = doc.status and row_.doc_no = doc.doc_no, 'document ' || doc.doc_no;\n"
        "        for k in select key from jsonb_each(doc.data) where doc.status = 'active' loop\n"
        "            assert row_.data -> k is not distinct from doc.data -> k, doc.doc_no || ' ' || k || ': app '\n"
        "                || coalesce((doc.data -> k)::text, '-') || ' server ' || coalesce((row_.data -> k)::text, '-');\n"
        "        end loop;\n"
        "    end loop;\n"
    )
    return "".join(out)


def render() -> str:
    counter = iter(range(1, 1_000_000))

    def fixed_uuid() -> uuid.UUID:
        return uuid.uuid5(uuid.NAMESPACE_OID, f"parity-{next(counter)}")

    from stockflow.infrastructure.db.connection import connect
    from stockflow.infrastructure.db.migrations import migrate

    with tempfile.TemporaryDirectory() as folder, patch("uuid.uuid4", fixed_uuid):
        stamps = ("sync.outbox", "services.posting", "services.gatepass", "services.ops.service",
                  "services.ops.weaving")  # fmt: skip
        patches = [patch(f"stockflow.{name}.utc_now", lambda: STAMP) for name in stamps]
        for p in patches:
            p.start()
        try:
            conn = connect(Path(folder) / "parity.sqlite3")
            migrate(conn, Path(folder) / "backups")
            calls = _scenario(conn)
            checks = _local_checks(conn)
            conn.close()
        finally:
            for p in patches:
                p.stop()
    sends = []
    for number, (rpc, payload) in enumerate(calls, 1):
        body = json.dumps(payload, separators=(",", ":"), sort_keys=True)
        sends.append(f"select pg_temp.send({number}, '{rpc}', $j${body}$j$);\n")
    first = next(p for rpc, p in calls if rpc == "sf_save_document")
    each: dict[str, dict] = {}
    for rpc, payload in calls:
        if rpc == "sf_save_document" and payload["action"] == "save":
            each.setdefault(payload["doc_type"], payload)
    return (
        _HEADER
        + "".join(sends)
        + _CHECKS.replace("--BOOKS--\n", checks).replace(
            "--FIRST--", json.dumps(first, separators=(",", ":"), sort_keys=True)
        )
        + _EACH_TYPE.replace(
            "--EACH--", json.dumps(list(each.values()), separators=(",", ":"), sort_keys=True)
        ).replace("--COUNT--", str(len(each)))
        + "rollback;\n"
    )


_HEADER = f"""-- GENERATED by tools/gen_parity_test.py. Do not edit. Rolled back.
-- The app's saves replayed on the server: same documents, same lines; then denied, duplicate and clashing cases.
begin;
insert into auth.users values ('{OWNER_ID}'), ('e0000000-0000-0000-0000-0000000000b1'),
                              ('e0000000-0000-0000-0000-0000000000d1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('{OWNER_ID}', 'P Owner', 'owner'),
    ('e0000000-0000-0000-0000-0000000000b1', 'P Manager', 'manager'),
    ('e0000000-0000-0000-0000-0000000000d1', 'P Viewer', 'viewer');

create function pg_temp.call(p_user text, p_rpc text, p_payload jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', p_user, true);
    set local role authenticated;
    execute format('select public.%I($1)', p_rpc) into r using p_payload;
    reset role;
    return r;
end $$;

create function pg_temp.send(p_step integer, p_rpc text, p_payload jsonb) returns void language plpgsql as $$
declare
    r jsonb := pg_temp.call('{OWNER_ID}', p_rpc, p_payload);
begin
    assert r ->> 'status' = 'applied', 'step ' || p_step || ' ' || p_rpc || ' '
        || coalesce(p_payload ->> 'doc_type', '') || ': ' || r::text;
end $$;

"""

_CHECKS = f"""
do $$
declare
    n    bigint;
    doc  record;
    row_ public.document;
    k    text;
    r    jsonb;
    p    jsonb := $j$--FIRST--$j$;
begin
--BOOKS--
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied', 'duplicate: ' || r;
    r := pg_temp.call('e0000000-0000-0000-0000-0000000000d1', 'sf_save_document',
                      p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', 'viewer: ' || r;
    r := pg_temp.call('e0000000-0000-0000-0000-0000000000b1', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'action', 'cancel', 'base_version',
        (select version from public.document where id = (p ->> 'id')::uuid), 'reason', 'no'));
    assert r ->> 'status' = 'rejected', 'manager cancel: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'base_version', 99, 'reason', 'stale'));
    assert r ->> 'status' = 'conflict', 'stale: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object(
        'client_doc_id', gen_random_uuid(), 'base_version',
        (select version from public.document where id = (p ->> 'id')::uuid), 'reason', 'lot is in use'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%used by%', 'dependants: ' || r;
    r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', gen_random_uuid(), 'post_id', gen_random_uuid(), 'doc_no', 'BE-9999'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'lot_no%', 'used lot: ' || r;

    perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-0000000000d1', true);
    set local role authenticated;
    assert (select count(*) from public.sf_pull_documents(0) x where x ->> 'doc_type' = 'bora_entry') > 0,
        'a viewer reads operations';
    assert not exists (select 1 from public.sf_pull_documents(0) x where x ->> 'doc_type' = 'payment'),
        'a viewer reads no payments';
    reset role;
end $$;
"""


# every document type: a resend changes nothing, a viewer may not add it
_EACH_TYPE = f"""
do $$
declare
    p    jsonb;
    r    jsonb;
    seen integer := 0;
begin
    for p in select value from jsonb_array_elements($j$--EACH--$j$) loop
        r := pg_temp.call('{OWNER_ID}', 'sf_save_document', p);
        assert r ->> 'status' = 'duplicate', (p ->> 'doc_type') || ' duplicate: ' || r;
        r := pg_temp.call('e0000000-0000-0000-0000-0000000000d1', 'sf_save_document',
                          p || jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid()));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', (p ->> 'doc_type') || ' viewer: ' || r;
        seen := seen + 1;
    end loop;
    assert seen = --COUNT--, 'every type was checked';
end $$;
"""


if __name__ == "__main__":
    TARGET.write_text(render())
    print(f"wrote {TARGET.relative_to(ROOT)}")
