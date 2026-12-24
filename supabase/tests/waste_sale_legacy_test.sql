-- P6R-19: the server refuses a new WS- while legacy_waste_sale is off; a saved one cancels and nets to zero; on
-- restores it. Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('eeeeeeee-0000-0000-0000-0000000000b1', 'Waste Owner', 'owner');
insert into public.party (id, party_code, party_name, party_type, roles, created_by)
    values ('eeeeeeee-0000-0000-0000-0000000000b2', 'P-WASTE', 'Waste Buyer', 'Company', array['Waste Buyer'],
            'eeeeeeee-0000-0000-0000-0000000000b1');
insert into public.account (id, name, type, opening_balance, opening_date)
    values ('eeeeeeee-0000-0000-0000-0000000000b3', 'Waste Cash', 'Cash', 0, '2026-12-01');

create function pg_temp.sell(p_id uuid, p_action text, p_version integer, p_no text) returns jsonb
language sql as $$
    select public.sf_save_document(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', p_id,
        'doc_type', 'waste_sale', 'action', p_action, 'base_version', p_version, 'post_id', gen_random_uuid(),
        'doc_no', p_no, 'reason', 'test', 'device_code', '', 'data', jsonb_build_object('date', '2026-12-10',
            'party_id', 'eeeeeeee-0000-0000-0000-0000000000b2', 'weight', '5', 'rate', '40', 'credit_days', '30',
            'received_now', '50', 'received_into', 'eeeeeeee-0000-0000-0000-0000000000b3',
            'gatepass_no', 'GP-OUT-9001')))
$$;

create function pg_temp.set_switch(p_on boolean, p_version integer) returns void language plpgsql as $$
declare
    r jsonb;
begin
    r := public.sf_set_feature_switch(jsonb_build_object('client_doc_id', gen_random_uuid(),
        'key', 'legacy_waste_sale', 'enabled', p_on, 'base_version', p_version));
    assert r ->> 'status' = 'applied', r::text;
end $$;

do $$
declare
    r jsonb;
    v_old uuid := gen_random_uuid();
    v_new uuid := gen_random_uuid();
    v_waste numeric;
    v_on integer;
begin
    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000b1', true);
    insert into public.stock_movement (id, move_date, place, waste_source, owner, quantity, unit, source_type,
        source_id, source_no, created_by)
    values (gen_random_uuid(), '2026-12-09', 'waste', 'bana', 'own', 1000, 'lbs', 'doffing', gen_random_uuid(),
        'DF-9100', 'eeeeeeee-0000-0000-0000-0000000000b1');
    select sum(quantity) into v_waste from public.stock_movement where place = 'waste';
    select version into v_on from public.feature_switch where key = 'legacy_waste_sale';

    assert not private.feature_on('legacy_waste_sale'), 'off by default';
    r := pg_temp.sell(v_new, 'save', 0, 'WS-9002');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'FEATURE: legacy_waste_sale%', 'off: ' || r::text;
    assert not exists (select 1 from public.document where id = v_new), 'a refused sale was stored';
    assert not exists (select 1 from public.stock_movement where source_id = v_new), 'a refused sale moved stock';

    perform pg_temp.set_switch(true, v_on);
    r := pg_temp.sell(v_old, 'save', 0, 'WS-9001');
    assert r ->> 'status' = 'applied', 'switch on: ' || r::text;
    perform pg_temp.set_switch(false, v_on + 1);

    r := pg_temp.sell(v_old, 'save', 1, 'WS-9001');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'FEATURE:%', 'edited while off: ' || r::text;
    r := pg_temp.sell(v_old, 'cancel', 1, 'WS-9001');
    assert r ->> 'status' = 'applied', 'an old sale cannot be cancelled: ' || r::text;
    assert (select sum(quantity) from public.stock_movement where place = 'waste') = v_waste, 'waste not restored';
    assert (select sum(debit - credit) from public.ledger_line
             where party_id = 'eeeeeeee-0000-0000-0000-0000000000b2') = 0, 'ledger not zero';
    assert (select sum(money_in - money_out) from public.cash_line
             where account_id = 'eeeeeeee-0000-0000-0000-0000000000b3') = 0, 'cash not zero';
end $$;
rollback;
