-- PF-01: Feature Control data. Seeded once, readable by every active user, changed only by the Owner, audited.
-- Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('ffffffff-0000-0000-0000-0000000000a1'), ('ffffffff-0000-0000-0000-0000000000b1'),
    ('ffffffff-0000-0000-0000-0000000000c1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('ffffffff-0000-0000-0000-0000000000a1', 'Feature Owner', 'owner'),
    ('ffffffff-0000-0000-0000-0000000000b1', 'Feature Manager', 'manager');

do $$
declare r jsonb; d jsonb; e jsonb;
begin
    assert (select count(*) from public.feature_switch where not legacy and enabled) = 19, '16 PRD switches, weaving warnings, WhatsApp and bag alerts on';
    assert (select count(*) from public.feature_switch where legacy and not enabled) = 6, '6 legacy switches off';
    assert not (select enabled from public.feature_switch where key = 'payment_authorization'), 'starts off';
    assert (select count(*) from public.feature_switch where version = 1 and change_id > 0) = 26, 'seed versions';
    assert private.feature_on('in_house_packing') and not private.feature_on('legacy_waste_sale')
        and not private.feature_on('no_such_switch'), 'server read';

    -- others are refused, a Manager even when somebody gave the role the flag
    update public.role_flag set manage_features = true where role = 'manager';
    perform set_config('request.jwt.claim.sub', 'ffffffff-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    assert (select count(*) from public.sf_pull_feature_switches(0)) = 26, 'a Manager cannot read the switches';
    r := public.sf_set_feature_switch(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cheques',
        'enabled', false, 'base_version', 1));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'a Manager switched: ' || r::text;
    begin
        update public.feature_switch set enabled = false where key = 'cheques';
        raise exception 'direct update was allowed';
    exception when insufficient_privilege then null;
    end;

    perform set_config('request.jwt.claim.sub', 'ffffffff-0000-0000-0000-0000000000c1', true);  -- not a user
    assert (select count(*) from public.sf_pull_feature_switches(0)) = 0, 'a stranger can read the switches';

    perform set_config('request.jwt.claim.sub', 'ffffffff-0000-0000-0000-0000000000a1', true);
    d := jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cheques', 'enabled', false, 'base_version', 1);
    r := public.sf_set_feature_switch(d);
    assert r ->> 'status' = 'applied' and r ->> 'version' = '2', r::text;
    r := public.sf_set_feature_switch(d);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied' and r -> 'versions' ->> 'cheques' = '2',
        r::text;
    r := public.sf_set_feature_switch(d || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'conflict' and r ->> 'version' = '2', r::text;
    foreach e in array array['{"key": "no_such_switch"}', '{"enabled": "false"}', '{"enabled": null}']::jsonb[] loop
        r := public.sf_set_feature_switch(d || jsonb_build_object('client_doc_id', gen_random_uuid(),
            'base_version', 2) || e);
        assert r ->> 'status' = 'rejected', e::text || ' -> ' || r::text;
    end loop;

    -- CC-67: parent off switches the child off; the child cannot come back alone
    r := public.sf_set_feature_switch(d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'processing',
        'base_version', 1));
    assert r ->> 'status' = 'applied' and r -> 'versions' = '{"processing": 2, "in_house_packing": 2}', r::text;
    d := jsonb_build_object('key', 'in_house_packing', 'enabled', true, 'base_version', 2);
    r := public.sf_set_feature_switch(d || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected', 'a child came on under an off parent: ' || r::text;
    r := public.sf_set_feature_switch(d || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'with_parent', true));
    assert r ->> 'status' = 'applied' and r -> 'versions' = '{"processing": 3, "in_house_packing": 3}', r::text;

    reset role;
    assert private.feature_on('in_house_packing'), 'both on';
    update public.feature_switch set enabled = false where key = 'processing';
    assert not private.feature_on('in_house_packing'), 'server read honours the parent';

    assert (select detail from public.audit_log where action = 'Feature switch' and entity_id = 'cheques')
        @> '{"old": true, "new": false}', 'old and new value audited';
    assert (select count(*) from public.audit_log where action = 'Feature switch'
            and entity_id = 'in_house_packing') = 2, 'every changed switch audited';
end $$;
rollback;
