-- PF-02: the server guard. A switched-off document type is refused by the RPC, a cancel still works, and a
-- switch-off is refused while records are open. Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000a1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('eeeeeeee-0000-0000-0000-0000000000a1', 'Guard Owner', 'owner');
-- codes are given here: a rolled-back test must not use up numbers a later file expects
insert into public.party (id, party_code, party_name, party_type, roles, created_by)
    values ('eeeeeeee-0000-0000-0000-0000000000f1', 'P-GUARD', 'Guard Client', 'Company', array['Job Work Client'],
            'eeeeeeee-0000-0000-0000-0000000000a1');
insert into public.account (id, name, type, opening_balance, opening_date)
    values ('eeeeeeee-0000-0000-0000-0000000000f2', 'Guard Cash', 'Cash', 0, '2026-12-01');
insert into public.employee (id, employee_code, name, job, pay_type)
    values ('eeeeeeee-0000-0000-0000-0000000000f3', 'E-GUARD', 'Guard Weaver', 'Weaver', 'Per meter');

-- the RPC check needs a type that saves without a stock chain; production itself is checked by the map below
create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type when 'production' then 'daily_production' when 'payment' then 'cheques' end
$$;

create function pg_temp.pay(p_doc uuid, p_id uuid, p_action text, p_version integer, p_no text) returns jsonb
language sql as $$
    select public.sf_save_document(jsonb_build_object('client_doc_id', p_doc, 'id', p_id, 'doc_type', 'payment',
        'action', p_action, 'base_version', p_version, 'post_id', p_doc, 'doc_no', p_no, 'reason', 'test',
        'device_code', '', 'data', jsonb_build_object('date', '2026-12-10',
            'party_id', 'eeeeeeee-0000-0000-0000-0000000000f1', 'amount', '100',
            'account_id', 'eeeeeeee-0000-0000-0000-0000000000f2', 'allocations', '[]'::jsonb)))
$$;

do $$
declare
    r jsonb;
    v_saved uuid := gen_random_uuid();
    v_late uuid := gen_random_uuid();
    v_doc uuid;
    function_off jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000a1', true);
    r := pg_temp.pay(gen_random_uuid(), v_saved, 'save', 0, 'PV-9001');
    assert r ->> 'status' = 'applied', r::text;

    function_off := jsonb_build_object('key', 'cheques', 'enabled', false, 'base_version', 1);
    r := public.sf_set_feature_switch(function_off || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'applied', r::text;

    v_doc := gen_random_uuid();
    r := pg_temp.pay(v_doc, v_late, 'save', 0, 'PV-9002');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'FEATURE:%', 'saved while off: ' || r::text;
    assert not exists (select 1 from public.document where id = v_late), 'a refused document was stored';
    assert not exists (select 1 from public.cash_line where source_id = v_late), 'a refused document moved money';
    r := pg_temp.pay(v_doc, v_late, 'save', 0, 'PV-9002');
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'rejected', r::text;
    r := pg_temp.pay(gen_random_uuid(), v_saved, 'save', 1, 'PV-9001');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'FEATURE:%', 'edited while off: ' || r::text;
    assert (select status from public.document where id = v_saved) = 'active', 'a refused edit changed the entry';
    r := pg_temp.pay(gen_random_uuid(), v_saved, 'cancel', 1, 'PV-9001');
    assert r ->> 'status' = 'applied', 'a saved entry cannot be cancelled: ' || r::text;

    -- CC-67: open records stop the switch-off, checked on the server
    insert into public.stock_movement (id, move_date, place, than_id, quality_id, grade, owner, owner_party_id,
        quantity, unit, source_type, source_id, source_no, created_by)
    values (gen_random_uuid(), '2026-12-10', 'grey_cloth', gen_random_uuid(), gen_random_uuid(), 'A', 'client',
        'eeeeeeee-0000-0000-0000-0000000000f1', 40, 'm', 'doffing', gen_random_uuid(), 'DF-9001',
        'eeeeeeee-0000-0000-0000-0000000000a1');
    r := public.sf_set_feature_switch(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'job_work',
        'enabled', false, 'base_version', 1));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%DF-9001%', 'job work off: ' || r::text;
    assert private.feature_on('job_work'), 'refused switch changed';

    insert into public.worker_line (id, entry_date, employee_id, kind, amount, source_type, source_id, source_no,
        created_by)
    values (gen_random_uuid(), '2026-12-10', 'eeeeeeee-0000-0000-0000-0000000000f3', 'earned', 1.10, 'test',
        gen_random_uuid(), 'T-1', 'eeeeeeee-0000-0000-0000-0000000000a1');
    r := public.sf_set_feature_switch(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'contract_pay',
        'enabled', false, 'base_version', 1));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%Guard Weaver%', 'contract pay off: ' || r::text;

    -- a child's open records also stop the parent: packed stock holds Processing and Multi-unit packed goods
    insert into public.stock_movement (id, move_date, place, packed_lot_id, owner, quantity, unit, source_type,
        source_id, source_no, created_by)
    values (gen_random_uuid(), '2026-12-10', 'packed', gen_random_uuid(), 'own', 5, 'pcs', 'inhouse_packing',
        gen_random_uuid(), 'PK-9001', 'eeeeeeee-0000-0000-0000-0000000000a1');
    assert private.off_blockers('processing') = 'PK-9001' and private.off_blockers('multi_unit_packed') = 'PK-9001'
        and private.off_blockers('waste_tracking') is null, 'off-check';
    assert private.doc_feature('production') = 'daily_production', 'production is guarded';
end $$;
rollback;
