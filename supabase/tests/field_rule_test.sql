-- PF-04: Field Visibility data. Rules per role and per user, Owner only, guarded (CC-68), audited. Rolled back.
begin;
insert into auth.users values ('f1f1f1f1-0000-0000-0000-0000000000a1'), ('f1f1f1f1-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('f1f1f1f1-0000-0000-0000-0000000000a1', 'Field Owner', 'owner'),
    ('f1f1f1f1-0000-0000-0000-0000000000b1', 'Field Manager', 'manager');

do $$
declare r jsonb; d jsonb; u jsonb; e jsonb;
    owner_id constant text := 'f1f1f1f1-0000-0000-0000-0000000000a1';
    manager_id constant text := 'f1f1f1f1-0000-0000-0000-0000000000b1';
begin
    d := jsonb_build_object('client_doc_id', gen_random_uuid(), 'field_key', 'bora_entry.vehicle_no',
        'role', 'manager', 'level', 'hidden', 'base_version', 0);

    -- others are refused, a Manager even when the role was given the flag
    update public.role_flag set manage_fields = true where role = 'manager';
    perform set_config('request.jwt.claim.sub', manager_id, true);
    set local role authenticated;
    r := public.sf_set_field_rule(d);
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'a Manager changed a rule: ' || r::text;
    begin
        insert into public.field_rule (id, field_key, role, level)
        values ('x', 'bora_entry.vehicle_no', 'manager', 'view');
        raise exception 'direct insert was allowed';
    exception when insufficient_privilege then null;
    end;

    perform set_config('request.jwt.claim.sub', owner_id, true);
    d := d || jsonb_build_object('client_doc_id', gen_random_uuid());
    r := public.sf_set_field_rule(d);
    assert r ->> 'status' = 'applied' and r ->> 'version' = '1', r::text;
    r := public.sf_set_field_rule(d);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied' and r ->> 'version' = '1', r::text;
    r := public.sf_set_field_rule(d || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'conflict' and r ->> 'version' = '1', r::text;

    -- the exception of one user, then removed again (the row stays)
    u := jsonb_build_object('field_key', 'bora_entry.vehicle_no', 'user_id', manager_id, 'level', 'view',
        'base_version', 0);
    r := public.sf_set_field_rule(u || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_set_field_rule(u || jsonb_build_object('client_doc_id', gen_random_uuid(), 'level', null,
        'base_version', 1));
    assert r ->> 'status' = 'applied' and r ->> 'version' = '2', r::text;

    -- CC-68 and §4.2 rule 3
    foreach e in array array[
        '{"field_key": "bora_entry.party_id"}', '{"field_key": "bora_entry.date"}',
        '{"field_key": "no_such.field"}', '{"level": "gone"}', '{"role": "nobody"}',
        '{"role": null}', '{"field_key": "employee.rate", "role": "owner"}',
        '{"field_key": "bora_entry.amount", "role": "owner"}',
        '{"field_key": "bora_entry.credit_days", "role": "owner"}']::jsonb[]
    loop
        r := public.sf_set_field_rule(d || jsonb_build_object('client_doc_id', gen_random_uuid()) || e);
        assert r ->> 'status' = 'rejected', e::text || ' -> ' || r::text;
    end loop;
    -- a required field with a safe default can be hidden
    r := public.sf_set_field_rule(d || jsonb_build_object('client_doc_id', gen_random_uuid(),
        'field_key', 'bora_entry.credit_days'));
    assert r ->> 'status' = 'applied', r::text;

    perform set_config('request.jwt.claim.sub', manager_id, true);
    assert (select count(*) from public.sf_pull_field_rules(0)) = 3, 'rules are not downloaded';
    perform set_config('request.jwt.claim.sub', 'f1f1f1f1-0000-0000-0000-0000000000c1', true);  -- not a user
    assert (select count(*) from public.sf_pull_field_rules(0)) = 0, 'a stranger can read the rules';

    reset role;
    assert (select detail from public.audit_log where action = 'Field visibility change'
            and entity_id = 'bora_entry.vehicle_no|role:manager') @> '{"old": null, "new": "hidden"}', 'audit';
    assert (select count(*) from public.audit_log where action = 'Field visibility change'
            and entity_id like 'bora_entry.vehicle_no|user:%') = 2, 'every change audited';
    update public.role_flag set manage_fields = false where role = 'manager';
end $$;
rollback;
