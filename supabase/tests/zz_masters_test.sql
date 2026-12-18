-- P4: every master has allowed, denied and duplicate cases; opening balances post; pay rates stay hidden. Rolled back.
begin;
insert into auth.users values ('d0000000-0000-0000-0000-0000000000a1'), ('d0000000-0000-0000-0000-0000000000b1'),
                              ('d0000000-0000-0000-0000-0000000000c1'), ('d0000000-0000-0000-0000-0000000000d1');
update public.app_user set active = false where role = 'owner';
update public.role_flag set view_salaries = false where role = 'manager';  -- setperm_test leaves it on
insert into public.app_user (user_id, full_name, role) values
    ('d0000000-0000-0000-0000-0000000000a1', 'M Owner', 'owner'),
    ('d0000000-0000-0000-0000-0000000000b1', 'M Manager', 'manager'),
    ('d0000000-0000-0000-0000-0000000000c1', 'M Accountant', 'accountant'),
    ('d0000000-0000-0000-0000-0000000000d1', 'M Viewer', 'viewer');

create function pg_temp.send(p_role text, p_entity text, p_payload jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-0000000000' || case p_role
        when 'owner' then 'a1' when 'manager' then 'b1' when 'accountant' then 'c1' else 'd1' end, true);
    set local role authenticated;
    execute format('select public.sf_upsert_%s($1)', p_entity) into r
        using jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 0) || p_payload;
    reset role;
    return r;
end $$;

do $$
declare
    s record;
    r jsonb;
    d uuid;
    p jsonb;
begin
    for s in select * from (values
        ('quality', 'manager', '{"quality_name": "30x30", "tana_count": "30", "tana_yarn_type": "Cotton",
          "bana_count": "30", "bana_yarn_type": "Cotton", "epi": "76", "ppi": "68", "width_in": "63",
          "weave": "Plain", "tana_crimp_pct": "8", "bana_crimp_pct": "5", "wastage_pct": "3", "sale_rate": null}'::jsonb),
        ('employee', 'accountant', '{"name": "Akram", "job": "Weaver", "pay_type": "Per pick", "rate": "0.12"}'),
        ('loom', 'manager', '{"loom_no": "L-07", "loom_type": "Air Jet", "width_in": "72", "rpm": "140"}'),
        ('expense_head', 'accountant', '{"name": "Security", "cost_group": "Fixed", "include_in_cost": true}'),
        ('account', 'accountant', '{"name": "Meezan", "type": "Bank", "opening_balance": "550000.25",
          "opening_date": "2026-12-01"}')
    ) v(entity, adder, data)
    loop
        d := gen_random_uuid();
        p := s.data || jsonb_build_object('id', gen_random_uuid(), 'client_doc_id', d, 'active', true);
        r := pg_temp.send('viewer', s.entity, s.data || jsonb_build_object('id', gen_random_uuid()));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', s.entity || ' viewer ' || r;
        r := pg_temp.send(s.adder, s.entity, p);
        assert r ->> 'status' = 'applied' and (r ->> 'version')::int = 1, s.entity || ' add ' || r;
        r := pg_temp.send(s.adder, s.entity, p);
        assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied', s.entity || ' dup ' || r;
        -- a manager adds but never edits; a stale version clashes; a partial edit keeps the rest
        r := pg_temp.send('manager', s.entity, jsonb_build_object('id', p ->> 'id', 'base_version', 1));
        assert r ->> 'status' = 'rejected', s.entity || ' manager edit ' || r;
        r := pg_temp.send('owner', s.entity, jsonb_build_object('id', p ->> 'id', 'base_version', 9));
        assert r ->> 'status' = 'conflict', s.entity || ' stale ' || r;
        r := pg_temp.send('owner', s.entity, jsonb_build_object('id', p ->> 'id', 'base_version', 1, 'active', false));
        assert r ->> 'status' = 'applied' and (r ->> 'version')::int = 2, s.entity || ' deactivate ' || r;
    end loop;

    r := pg_temp.send('owner', 'quality', jsonb_build_object('id', gen_random_uuid(), 'quality_name', 'x'));
    assert r ->> 'status' = 'rejected', 'a half recipe: ' || r;
    r := pg_temp.send('owner', 'expense_head', jsonb_build_object('id', gen_random_uuid(), 'name', 'rent',
        'cost_group', 'Fixed'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%expense_head_name_unique%', 'same name: ' || r;
    assert (select count(*) from public.expense_head where created_by is null) = 16;
    r := pg_temp.send('owner', 'account', jsonb_build_object('id', gen_random_uuid(), 'name', 'NaN', 'type', 'Cash',
        'opening_balance', 'NaN', 'opening_date', '2026-12-01'));
    assert r ->> 'status' = 'rejected', 'NaN: ' || r;
    assert not exists (select 1 from public.audit_log where detail ? 'rate'), 'pay rate in the audit log';
    raise notice 'Master upsert checks passed';
end $$;

-- parties: limits, opening balance and its ledger lines
do $$
declare
    v_party uuid := 'd0000000-0000-0000-0000-0000000000f1';
    base jsonb;
    r jsonb;
begin
    base := jsonb_build_object('id', v_party, 'party_name', 'Mills', 'party_type', 'Company', 'roles', '["Buyer"]'::jsonb,
        'opening_balance', '50000', 'opening_side', 'we_owe', 'opening_date', '2026-12-01', 'credit_limit', '0');
    r := pg_temp.send('manager', 'party', base);
    assert r ->> 'status' = 'rejected', 'manager opening balance: ' || r;
    r := pg_temp.send('owner', 'party', base || '{"client_doc_id": "d0000000-0000-0000-0000-000000000d01"}');
    assert r ->> 'status' = 'applied', r::text;
    r := pg_temp.send('owner', 'party', base || '{"client_doc_id": "d0000000-0000-0000-0000-000000000d01"}');
    assert r ->> 'status' = 'duplicate', r::text;
    assert (select count(*) = 1 and sum(credit) = 50000 and sum(debit) = 0 from public.ledger_line where party_id = v_party);
    assert (select id from public.ledger_line where party_id = v_party)
           = md5('d0000000-0000-0000-0000-000000000d01|ledger_line|1')::uuid, 'line id as the app makes it';
    r := pg_temp.send('owner', 'party', base || '{"base_version": 1, "opening_balance": "80"}');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%reason%', r::text;
    r := pg_temp.send('owner', 'party', base ||
        '{"base_version": 1, "opening_balance": "80", "opening_side": "they_owe", "opening_reason": "typed wrong"}');
    assert r ->> 'status' = 'applied', r::text;
    assert (select sum(debit) - sum(credit) = 80 and count(*) = 3 from public.ledger_line where party_id = v_party);

    insert into public.month_lock (month, locked, locked_by) values ('2026-12-01', true, 'd0000000-0000-0000-0000-0000000000a1');
    r := pg_temp.send('owner', 'party', base ||
        '{"base_version": 2, "opening_balance": "0", "opening_reason": "none", "party_name": "Changed"}');
    assert r ->> 'status' = 'rejected', 'locked month: ' || r;
    assert (select party_name from public.party where id = v_party) = 'Mills', 'nothing of a refused save stays';
    delete from public.month_lock;
    r := pg_temp.send('manager', 'party', jsonb_build_object('id', gen_random_uuid(), 'party_name', 'Plain',
        'party_type', 'Person', 'roles', '["Other"]'::jsonb, 'credit_limit', '0', 'opening_balance', '0'));
    assert r ->> 'status' = 'applied' and r ->> 'party_code' like 'P-%', r::text;
    raise notice 'Party opening balance checks passed';
end $$;

-- pay rates reach only the salary flag; amounts travel as text
do $$
declare
    n int;
    row jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    select count(*) into n from public.sf_pull_employee_pays(0);
    assert n = 0, 'a manager must not receive pay rates';
    select count(*) into n from public.sf_pull_employees(0);
    assert n = 1, 'a manager sees employees';
    perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-0000000000c1', true);
    select t into row from public.sf_pull_employee_pays(0) t limit 1;
    assert jsonb_typeof(row -> 'rate') = 'string' and row ->> 'rate' = '0.12', row::text;
    select t into row from public.sf_pull_accounts(0) t where t ->> 'name' = 'Meezan';
    assert row ->> 'opening_balance' = '550000.25', row::text;
    assert (select count(*) from public.sf_pull_qualities(0)) = 1 and (select count(*) from public.sf_pull_looms(0)) = 1;
    begin
        insert into public.quality (id) values (gen_random_uuid());
        raise exception 'direct insert should have been refused';
    exception when insufficient_privilege then null;
    end;
    reset role;
    raise notice 'Master read checks passed';
end $$;
rollback;
