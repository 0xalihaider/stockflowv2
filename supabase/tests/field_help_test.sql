-- PF-08: Field Help store. Owner only (edit_field_help), versioned, reset, audited, downloaded. Rolled back.
begin;
insert into auth.users values ('e8e8e8e8-0000-0000-0000-0000000000a1'), ('e8e8e8e8-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e8e8e8e8-0000-0000-0000-0000000000a1', 'Help Owner', 'owner'),
    ('e8e8e8e8-0000-0000-0000-0000000000b1', 'Help Manager', 'manager');

do $$
declare r jsonb; d jsonb; e jsonb;
    owner_id constant text := 'e8e8e8e8-0000-0000-0000-0000000000a1';
    manager_id constant text := 'e8e8e8e8-0000-0000-0000-0000000000b1';
begin
    d := jsonb_build_object('client_doc_id', gen_random_uuid(), 'field_key', 'quality.ppi',
        'english', 'Picks in one inch.', 'urdu', null, 'example', null, 'used_in', null, 'base_version', 0);

    -- others are refused, a Manager even when the role was given the flag
    update public.role_flag set edit_field_help = true where role = 'manager';
    perform set_config('request.jwt.claim.sub', manager_id, true);
    set local role authenticated;
    r := public.sf_set_field_help(d);
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'a Manager changed a help text: ' || r::text;
    begin
        insert into public.field_help (field_key, version, english) values ('quality.ppi', 1, 'x');
        raise exception 'direct insert was allowed';
    exception when insufficient_privilege then null;
    end;

    perform set_config('request.jwt.claim.sub', owner_id, true);
    d := d || jsonb_build_object('client_doc_id', gen_random_uuid());
    r := public.sf_set_field_help(d);
    assert r ->> 'status' = 'applied' and r ->> 'version' = '1', r::text;
    r := public.sf_set_field_help(d);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied' and r ->> 'version' = '1', r::text;
    r := public.sf_set_field_help(d || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'conflict' and r ->> 'version' = '1', r::text;

    -- reset to default is a new version with no texts; the old one stays
    r := public.sf_set_field_help(d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'english', null,
        'base_version', 1));
    assert r ->> 'status' = 'applied' and r ->> 'version' = '2', r::text;

    foreach e in array array['{"field_key": "no_such.field"}', '{"field_key": null}', '{"urdu": "  "}']::jsonb[]
    loop
        r := public.sf_set_field_help(d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 2) || e);
        assert r ->> 'status' = 'rejected', e::text || ' -> ' || r::text;
    end loop;

    perform set_config('request.jwt.claim.sub', manager_id, true);
    assert (select count(*) from public.sf_pull_field_help(0)) = 2, 'help texts are not downloaded';
    assert (select p ->> 'id' = 'quality.ppi' and p ->> 'english' = 'Picks in one inch.'
            from public.sf_pull_field_help(0) as p limit 1), 'pull row';
    perform set_config('request.jwt.claim.sub', 'e8e8e8e8-0000-0000-0000-0000000000c1', true);  -- not a user
    assert (select count(*) from public.sf_pull_field_help(0)) = 0, 'a stranger can read the help texts';

    -- an entry whose author cannot send it is approved by the Owner (SYNC-22)
    perform set_config('request.jwt.claim.sub', owner_id, true);
    r := public.sf_approve_entry('sf_set_field_help', manager_id::uuid, 'left the factory',
        d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 2));
    assert r ->> 'status' = 'applied' and r ->> 'version' = '3', r::text;

    reset role;
    assert (select detail from public.audit_log where action = 'Help text change' and entity_id = 'quality.ppi'
            and detail -> 'new' ->> 'english' = 'Picks in one inch.' limit 1)
           @> '{"old": {"english": null}}', 'audit';
    assert (select count(*) from public.audit_log where action = 'Help text change' and entity_id = 'quality.ppi') = 3,
        'every change audited';
    update public.role_flag set edit_field_help = false where role = 'manager';
end $$;
rollback;
