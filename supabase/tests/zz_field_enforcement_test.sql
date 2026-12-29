-- PF-06 / CC-68 (PRD Part 4 §4.2 rule 6, PERM-02, PERM-E3, SYNC-29): the database strips hidden fields from what it
-- sends, refuses direct reads and writes to locked fields, and recalculates hidden values. Rolled back.
begin;
-- the hiding mechanism, with the temporary PD-91 policy off (rolled back below); policy: zz_money_visible_test
create or replace function private.money_visible_role(p_role text) returns boolean
language sql immutable set search_path = '' as $$ select false $$;
insert into auth.users values ('e6000000-0000-0000-0000-0000000000a1'), ('e6000000-0000-0000-0000-0000000000b1'),
                              ('e6000000-0000-0000-0000-0000000000b2'), ('e6000000-0000-0000-0000-0000000000c1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e6000000-0000-0000-0000-0000000000a1', 'F Owner', 'owner'),
    ('e6000000-0000-0000-0000-0000000000b1', 'F Manager', 'manager'),
    ('e6000000-0000-0000-0000-0000000000b2', 'F Manager 2', 'manager'),
    ('e6000000-0000-0000-0000-0000000000c1', 'F Accountant', 'accountant');

insert into public.party (id, party_code, party_name, roles, phone, party_type, default_rate, created_by)
select 'e6000000-0000-0000-0000-00000000d001', 'P-E601', 'Field Client', array['Job Work Client'], '0300',
       'Company', 100, 'e6000000-0000-0000-0000-0000000000a1';
insert into public.quality (id, quality_code, quality_name, tana_count, tana_yarn_type, bana_count, bana_yarn_type,
                            epi, ppi, width_in, weave, tana_crimp_pct, bana_crimp_pct, wastage_pct, sale_rate)
values ('e6000000-0000-0000-0000-00000000d002', 'Q-E601', 'Field Q', 30, 'Cotton', 30, 'Cotton', 76, 68, 63,
        'Plain', 8, 5, 3, 120);
insert into public.document (id, doc_type, doc_no, doc_date, party_id, data, version, created_by) values
    ('e6000000-0000-0000-0000-00000000d003', 'sizing_input', 'SI-E601', '2026-12-01',
     'e6000000-0000-0000-0000-00000000d001',
     '{"rate": "20000", "expected_bill": "40000", "weight": "500", "notes": "x"}', 1,
     'e6000000-0000-0000-0000-0000000000a1'),
    ('e6000000-0000-0000-0000-00000000d004', 'bora_entry', 'BE-E601', '2026-12-01',
     'e6000000-0000-0000-0000-00000000d001', '{"bill_total": "900", "paid_now": "0"}', 1,
     'e6000000-0000-0000-0000-0000000000a1');
insert into public.bill (id, direction, party_id, bill_no, bill_date, due_date, total, source_type, source_id,
                         source_no, created_by)
values ('e6000000-0000-0000-0000-00000000d005', 'payable', 'e6000000-0000-0000-0000-00000000d001', 'BE-E601',
        '2026-12-01', '2026-12-31', 900, 'bora', 'e6000000-0000-0000-0000-00000000d004', 'BE-E601',
        'e6000000-0000-0000-0000-0000000000a1');
insert into public.ledger_line (id, entry_date, party_id, debit, credit, source_type, source_id, source_no,
                                created_by)
values ('e6000000-0000-0000-0000-00000000d006', '2026-12-01', 'e6000000-0000-0000-0000-00000000d001', 0, 900,
        'bora', 'e6000000-0000-0000-0000-00000000d004', 'BE-E601', 'e6000000-0000-0000-0000-0000000000a1');

create function pg_temp.act(p_user text) returns void language sql as $$
    select set_config('request.jwt.claim.sub', 'e6000000-0000-0000-0000-0000000000' || p_user, true)::void
$$;
create function pg_temp.rule(p_key text, p_level text, p_role text, p_user text default null) returns void
language sql as $$
    insert into public.field_rule (id, field_key, role, user_id, level)
    values (p_key || coalesce('|role:' || p_role, '|user:' || p_user), p_key, p_role,
            ('e6000000-0000-0000-0000-0000000000' || p_user)::uuid, p_level)
    on conflict (id) do update set level = excluded.level
$$;
-- one downloaded row, as that user
create function pg_temp.pull(p_user text, p_rpc text, p_id text) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform pg_temp.act(p_user);
    set local role authenticated;
    execute format('select x from public.%I(0, 2000) x where x ->> ''id'' = $1', p_rpc) into r using p_id;
    reset role;
    return r;
end $$;
create function pg_temp.seen(p_user text, p_table text) returns bigint language plpgsql as $$
declare
    n bigint;
begin
    perform pg_temp.act(p_user);
    set local role authenticated;
    execute format('select count(*) from public.%I where id::text like ''e6000000%%''', p_table) into n;
    reset role;
    return n;
end $$;

-- CC-68: hidden fields are absent from pulls for that user, present for the Owner; direct reads refused
do $$
declare
    q constant text := 'e6000000-0000-0000-0000-00000000d002';
    s constant text := 'e6000000-0000-0000-0000-00000000d003';
    r jsonb;
begin
    perform pg_temp.rule('quality.sale_rate', 'hidden', 'manager');
    perform pg_temp.rule('sizing_input.rate', 'hidden', 'manager');
    perform pg_temp.rule('party.phone', 'hidden', 'manager');

    r := pg_temp.pull('b1', 'sf_pull_qualities', q);
    assert r ->> 'quality_name' = 'Field Q' and not r ? 'sale_rate', 'hidden in pull: ' || r::text;
    assert pg_temp.pull('a1', 'sf_pull_qualities', q) ->> 'sale_rate' = '120', 'the Owner gets it';
    assert not pg_temp.pull('b1', 'sf_pull_parties', 'e6000000-0000-0000-0000-00000000d001') ? 'phone', 'phone';
    r := pg_temp.pull('b1', 'sf_pull_documents', s) -> 'data';
    assert r ->> 'weight' = '500' and not r ? 'rate' and not r ? 'expected_bill', 'rate reveals the bill: ' || r::text;
    r := pg_temp.pull('a1', 'sf_pull_documents', s) -> 'data';
    assert r ->> 'rate' = '20000' and r ->> 'expected_bill' = '40000', 'owner: ' || r::text;

    assert pg_temp.seen('b1', 'quality') = 0 and pg_temp.seen('a1', 'quality') = 1, 'direct quality read';
    assert pg_temp.seen('b1', 'party') = 0 and pg_temp.seen('a1', 'party') = 1, 'direct party read';

    -- the exception of one user widens one field for that user only
    perform pg_temp.rule('quality.sale_rate', 'editable', null, 'b2');
    assert pg_temp.pull('b2', 'sf_pull_qualities', q) ->> 'sale_rate' = '120', 'exception';
    assert not pg_temp.pull('b1', 'sf_pull_qualities', q) ? 'sale_rate', 'others unchanged';

    perform pg_temp.act('b1');
    set local role authenticated;
    assert exists (select 1 from public.sf_hidden_fields() x where x ->> 'key' = 'quality.sale_rate')
       and exists (select 1 from public.sf_hidden_fields() x where x ->> 'key' = 'sizing_input.expected_bill'),
        'the app is told what to take off the PC';
    reset role;
    perform pg_temp.act('a1');
    set local role authenticated;
    assert not exists (select 1 from public.sf_hidden_fields()), 'nothing hidden from the Owner';
    reset role;
end $$;

-- books: the amount of an entry hidden by a rule is not sent as a bill or ledger line either
do $$
declare
    b constant text := 'e6000000-0000-0000-0000-00000000d005';
    l constant text := 'e6000000-0000-0000-0000-00000000d006';
begin
    assert pg_temp.pull('c1', 'sf_pull_bills', b) ->> 'total' = '900', 'before the rule';
    perform pg_temp.rule('bora_entry.amount', 'hidden', 'accountant');
    assert pg_temp.pull('c1', 'sf_pull_bills', b) is null and pg_temp.pull('c1', 'sf_pull_ledger_lines', l) is null,
        'no amounts';
    assert pg_temp.pull('a1', 'sf_pull_bills', b) ->> 'total' = '900'
       and pg_temp.pull('a1', 'sf_pull_ledger_lines', l) ->> 'credit' = '900', 'owner';
    assert pg_temp.seen('c1', 'bill') = 0 and pg_temp.seen('c1', 'ledger_line') = 0, 'direct book read';
    assert pg_temp.seen('a1', 'bill') = 1 and pg_temp.seen('a1', 'ledger_line') = 1, 'owner direct read';
end $$;

-- writes: locked master fields
create function pg_temp.upsert(p_user text, p_rpc text, p_data jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform pg_temp.act(p_user);
    set local role authenticated;
    execute format('select public.%I($1)', p_rpc) into r
        using p_data || jsonb_build_object('client_doc_id', gen_random_uuid());
    reset role;
    return r;
end $$;

do $$
declare
    base constant jsonb := '{"id": "e6000000-0000-0000-0000-00000000d001", "party_name": "Field Client",
                             "roles": ["Job Work Client"]}';
    r jsonb;
begin
    update public.role_permission set can_edit = true where role = 'manager' and sub_menu = 'masters.parties';
    perform pg_temp.rule('party.address', 'view', 'manager');

    r := pg_temp.upsert('b1', 'sf_upsert_party', base || '{"phone": "0999", "base_version": 1}');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' = 'phone: your role cannot change this', r::text;
    r := pg_temp.upsert('b1', 'sf_upsert_party', base || '{"address": "new", "base_version": 1}');
    assert r ->> 'status' = 'rejected', 'view only: ' || r::text;
    -- the app sends a blank for what it was never given: the stored value stays
    r := pg_temp.upsert('b1', 'sf_upsert_party', base || '{"phone": null, "city": "Faisalabad", "base_version": 1}');
    assert r ->> 'status' = 'applied', r::text;
    assert (select phone = '0300' and city = 'Faisalabad' from public.party where party_code = 'P-E601'), 'kept';
    r := pg_temp.upsert('a1', 'sf_upsert_party', base || '{"phone": "0999", "base_version": 2}');
    assert r ->> 'status' = 'applied', 'owner writes it: ' || r::text;

    -- a new record with a hidden field: the server's default is taken, not the caller's value
    update public.role_permission set can_add = true where role = 'manager' and sub_menu = 'masters.accounts';
    perform pg_temp.rule('account.opening_balance', 'hidden', 'manager');
    r := pg_temp.upsert('b1', 'sf_upsert_account', '{"id": "e6000000-0000-0000-0000-00000000d009", "name": "E6 Cash",
        "type": "Cash", "opening_date": "2026-12-01", "opening_balance": "5", "base_version": 0}');
    assert r ->> 'status' = 'rejected', 'typed on a new record: ' || r::text;
    r := pg_temp.upsert('b1', 'sf_upsert_account', '{"id": "e6000000-0000-0000-0000-00000000d009", "name": "E6 Cash",
        "type": "Cash", "opening_date": "2026-12-01", "base_version": 0}');
    assert r ->> 'status' = 'applied', r::text;
    assert (select opening_balance = 0 from public.account where id = 'e6000000-0000-0000-0000-00000000d009'), 'zero';

    r := pg_temp.upsert('b1', 'sf_upsert_employee', '{"id": "e6000000-0000-0000-0000-00000000d007",
        "name": "W", "job": "Weaver", "pay_type": "Per meter", "rate": "5", "base_version": 0}');
    assert r ->> 'status' = 'rejected', 'manager cannot set pay: ' || r::text;
end $$;

-- writes: documents. Hidden values come from the server (its default, or the saved entry)
create function pg_temp.save(p_user text, p_id uuid, p_base integer, p_data jsonb) returns jsonb
language plpgsql as $$
declare
    r jsonb;
begin
    perform pg_temp.act(p_user);
    set local role authenticated;
    r := public.sf_save_document(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', p_id,
        'doc_type', 'job_order', 'action', 'save', 'base_version', p_base, 'doc_no', 'JO-E601', 'reason', 'fix',
        'data', jsonb_build_object('date', current_date, 'party_id', 'e6000000-0000-0000-0000-00000000d001',
            'quality_id', 'e6000000-0000-0000-0000-00000000d002', 'meters', '1000', 'rate', '2') || p_data));
    reset role;
    return r;
end $$;

do $$
declare
    id constant uuid := 'e6000000-0000-0000-0000-00000000d008';
    r jsonb;
begin
    update public.role_permission set can_add = true, can_edit = true, can_view = true
     where role = 'manager' and sub_menu = (select private.doc_menu('job_order'));
    perform pg_temp.rule('job_order.wastage_pct', 'hidden', 'manager');

    r := pg_temp.save('b1', id, 0, '{"wastage_pct": "9"}');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%your role cannot change this', 'typed: ' || r::text;
    r := pg_temp.save('b1', id, 0, '{}');
    assert r ->> 'status' = 'applied', r::text;
    assert (select d.data ->> 'wastage_pct' from public.document d where d.id = 'e6000000-0000-0000-0000-00000000d008')
           = private.setting('wastage_pct'), 'the server default was taken';

    r := pg_temp.save('a1', id, 1, '{"wastage_pct": "4", "notes": "owner"}');
    assert r ->> 'status' = 'applied', r::text;
    perform pg_temp.rule('job_order.notes', 'view', 'manager');
    r := pg_temp.save('b1', id, 2, '{"notes": "changed"}');
    assert r ->> 'status' = 'rejected', 'view only: ' || r::text;
    update public.role_permission set can_edit = true where role = 'manager';
    r := pg_temp.save('b1', id, 2, '{"notes": "owner", "meters": "1200"}');
    assert r ->> 'status' = 'applied', r::text;
    assert (select d.data ->> 'wastage_pct' = '4' and d.data ->> 'meters' = '1200' from public.document d
             where d.id = 'e6000000-0000-0000-0000-00000000d008'), 'hidden value recalculated from the saved entry';
end $$;
rollback;
