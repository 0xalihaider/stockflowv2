-- PF-15 (PRD Part 4 §4.1, Part 14 §10.6; BR-10, PERM-10, PERM-11, PERM-18): the v3 audit actions are recorded with
-- user and time, "viewed by" included, and no client writes the log itself. Rolled back.
begin;
insert into auth.users values ('f1500000-0000-0000-0000-0000000000a1'), ('f1500000-0000-0000-0000-0000000000b1'),
                              ('f1500000-0000-0000-0000-0000000000c1'), ('f1500000-0000-0000-0000-0000000000b2');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role, active) values
    ('f1500000-0000-0000-0000-0000000000a1', 'V Owner', 'owner', true),
    ('f1500000-0000-0000-0000-0000000000b1', 'V Manager', 'manager', true),
    ('f1500000-0000-0000-0000-0000000000c1', 'V Accountant', 'accountant', true),
    ('f1500000-0000-0000-0000-0000000000b2', 'V Left', 'accountant', false);
do $$
declare
    boss    uuid := 'f1500000-0000-0000-0000-0000000000a1';
    manager uuid := 'f1500000-0000-0000-0000-0000000000b1';
    books   uuid := 'f1500000-0000-0000-0000-0000000000c1';
    gone    uuid := 'f1500000-0000-0000-0000-0000000000b2';
    sheet   uuid := gen_random_uuid();
    view    jsonb;
    body    jsonb;
    r       jsonb;
    a       public.audit_log;
    t       text;
    f       regprocedure;
begin
    -- the client cannot write, change or remove a row, and cannot reach the writer
    foreach t in array array['anon', 'authenticated'] loop
        assert not has_table_privilege(t, 'public.audit_log', 'insert, update, delete, truncate'), t;
        assert not has_function_privilege(t, 'private.record_view(uuid, jsonb)', 'execute'), t;
    end loop;
    assert not has_function_privilege('anon', 'public.sf_record_view(jsonb)', 'execute');

    view := jsonb_build_object('client_doc_id', gen_random_uuid(), 'screen', 'salary_sheet', 'record_id', sheet,
                               'viewed_at', '2026-12-01T09:00:00+00:00');
    perform set_config('request.jwt.claim.sub', books::text, true);
    set local role authenticated;
    begin
        insert into public.audit_log (user_id, action, entity, entity_id)
        values (books, 'Viewed sensitive', 'salary_sheet', sheet::text);
        raise exception 'a client wrote an audit row';
    exception when insufficient_privilege then null;
    end;
    r := public.sf_record_view(view);
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_record_view(view);
    assert r ->> 'status' = 'duplicate', r::text;
    foreach body in array array['{"screen": "bora_entry"}', '{"screen": null}', '{"record_id": "anything at all"}',
                                '{"record_id": null}']::jsonb[] loop
        r := public.sf_record_view(view || jsonb_build_object('client_doc_id', gen_random_uuid()) || body);
        assert r ->> 'status' = 'rejected', body::text || ' -> ' || r::text;
    end loop;
    r := public.sf_record_view(view || jsonb_build_object('client_doc_id', gen_random_uuid(), 'screen', 'cost_sheet',
                                                          'record_id', '2026-12', 'user_id', boss));
    assert r ->> 'status' = 'applied', r::text;

    perform set_config('request.jwt.claim.sub', manager::text, true);
    r := public.sf_record_view(view || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', r::text;

    -- the Owner: feature switch, help text, field visibility, rejected, and an approved view
    perform set_config('request.jwt.claim.sub', boss::text, true);
    reset role;
    set local role authenticated;
    r := public.sf_set_feature_switch(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cheques',
        'enabled', false, 'base_version', (select version from public.feature_switch where key = 'cheques')));
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_set_field_help(jsonb_build_object('client_doc_id', gen_random_uuid(), 'field_key', 'party.phone',
        'english', 'Phone', 'urdu', 'Phone', 'base_version', coalesce((select max(version) from public.field_help
        where field_key = 'party.phone'), 0)));
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_set_field_rule(jsonb_build_object('client_doc_id', gen_random_uuid(), 'field_key', 'party.phone',
        'role', 'viewer', 'level', 'hidden', 'base_version', coalesce((select version from public.field_rule
        where id = 'party.phone|role:viewer'), 0)));
    assert r ->> 'status' = 'applied', r::text;
    body := jsonb_build_object('client_doc_id', gen_random_uuid(), 'cancelled_doc_id', sheet, 'author_id', gone,
                               'entity', 'party', 'reason', ' ');
    r := public.sf_record_resolution(body);
    assert r ->> 'status' = 'rejected', 'a rejection needs a reason: ' || r::text;
    r := public.sf_record_resolution(body || jsonb_build_object('client_doc_id', gen_random_uuid(),
                                                                'reason', 'not wanted'));
    assert r ->> 'status' = 'applied', r::text;
    -- a view queued by someone since deactivated goes up in their name, not the Owner's
    r := public.sf_approve_entry('sf_record_view', gone, 'they left',
                                 view || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'log_sensitive_views',
        'value', 'no'::text, 'base_version', 1));
    assert r ->> 'status' = 'rejected', r::text;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'log_sensitive_views',
        'value', false, 'base_version', 1));
    assert r ->> 'status' = 'applied', r::text;
    reset role;

    select * into strict a from public.audit_log
     where action = 'Viewed sensitive' and user_id = books and entity = 'salary_sheet';
    assert a.entity_id = sheet::text and a.at = now() and a.detail ->> 'viewed_at' = '2026-12-01T09:00:00+00:00',
        row_to_json(a)::text;
    assert (select count(*) from public.audit_log where action = 'Viewed sensitive' and user_id = books) = 2;
    assert not exists (select 1 from public.audit_log where action = 'Viewed sensitive' and user_id in (manager, boss));
    assert exists (select 1 from public.audit_log where action = 'Viewed sensitive' and user_id = gone);
    foreach t in array array['Feature switch', 'Help text change', 'Field visibility change', 'Rejected'] loop
        assert exists (select 1 from public.audit_log where action = t and user_id = boss and at = now()), t;
    end loop;
    select * into strict a from public.audit_log where action = 'Rejected' and user_id = boss;
    assert a.detail ->> 'reason' = 'not wanted' and a.detail ->> 'author_name' = 'V Left', a.detail::text;
    raise notice 'Audit v3 checks passed';
end $$;
rollback;
