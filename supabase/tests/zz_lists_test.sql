-- MS-06 (BR-88): Lists seeds, allowed / denied / duplicate, fixed codes, no delete, download. Rolled back.
begin;
insert into auth.users values ('e6000000-0000-0000-0000-0000000000a1'), ('e6000000-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e6000000-0000-0000-0000-0000000000a1', 'L Owner', 'owner'),
    ('e6000000-0000-0000-0000-0000000000b1', 'L Manager', 'manager');

create function pg_temp.send(p_role text, p_payload jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'e6000000-0000-0000-0000-0000000000'
        || case p_role when 'owner' then 'a1' else 'b1' end, true);
    set local role authenticated;
    select public.sf_upsert_list_item(jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 0)
        || p_payload) into r;
    reset role;
    return r;
end $$;

do $$
declare
    r jsonb;
    p jsonb;
    v_grade uuid := '5f000003-0000-4000-8000-000000000002';
    v_count bigint;
begin
    assert (select array_agg(code order by sort_no) from public.list_item where kind = 'grade')
        = array['A', 'B', 'Rag', 'Fent'], 'grade seeds';
    assert (select jsonb_agg(jsonb_build_object('name', code, 'hours', hours::text) order by sort_no)
            from public.list_item where kind = 'shift')
        = (select value from public.app_setting where key = 'shifts'), 'shift seeds';
    assert (select count(*) from public.list_item where kind = 'stop_reason') = 8, 'stop reasons';
    assert (select count(*) from public.list_item where kind = 'job') = 11, 'jobs';
    assert (select count(*) from public.list_item where kind = 'waste_type') = 6, 'waste types';

    p := jsonb_build_object('id', gen_random_uuid(), 'client_doc_id', gen_random_uuid(), 'kind', 'job',
        'name', 'Dyer', 'code', 'Dyer', 'active', true);
    r := pg_temp.send('manager', p - 'client_doc_id' - 'id' || jsonb_build_object('id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'manager adds: ' || r;
    r := pg_temp.send('owner', p);
    assert r ->> 'status' = 'applied' and (r ->> 'version')::int = 1, 'add: ' || r;
    r := pg_temp.send('owner', p);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied', 'dup: ' || r;

    r := pg_temp.send('owner', jsonb_build_object('id', v_grade, 'base_version', 1, 'name', 'Second',
        'sale_rate_pct', '80'));
    assert r ->> 'status' = 'applied', 'rename: ' || r;
    assert (select code = 'B' and name = 'Second' from public.list_item where id = v_grade), 'code kept';
    r := pg_temp.send('owner', jsonb_build_object('id', v_grade, 'base_version', 1, 'name', 'Third'));
    assert r ->> 'status' = 'conflict', 'stale: ' || r;
    r := pg_temp.send('owner', jsonb_build_object('id', v_grade, 'base_version', 2, 'code', 'X'));
    assert r ->> 'status' = 'rejected', 'code change: ' || r;
    r := pg_temp.send('owner', jsonb_build_object('id', gen_random_uuid(), 'kind', 'grade', 'name', 'b', 'code', 'b'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%already exists', 'old code reused: ' || r;
    r := pg_temp.send('owner', jsonb_build_object('id', gen_random_uuid(), 'kind', 'shift', 'name', 'Eve',
        'code', 'Eve'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%list_item_shift_hours%', 'no hours: ' || r;

    -- a manager reads every list but writes and deletes nothing, not even the Owner deletes
    perform set_config('request.jwt.claim.sub', 'e6000000-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    select count(*) into v_count from public.sf_pull_list_items(0);
    assert v_count > 30, 'manager download: ' || v_count;
    assert (select x ->> 'sale_rate_pct' from public.sf_pull_list_items(0) x where x ->> 'id' = v_grade::text) = '80';
    perform set_config('request.jwt.claim.sub', 'e6000000-0000-0000-0000-0000000000a1', true);
    begin
        delete from public.list_item where id = v_grade;
        raise exception 'a list item was deleted';
    exception when insufficient_privilege then null;
    end;
    reset role;

    -- MS-07: weaving checks the Lists; a saved entry keeps a value deactivated since
    r := jsonb_build_object('source_id', gen_random_uuid());
    assert private.list_code(r, '{}', 'grade', 'grade', 'A') = 'A', 'default grade';
    update public.list_item set active = false where id = v_grade;
    begin
        perform private.list_code(r, '{"grade": "B"}', 'grade', 'grade');
        raise exception 'a new entry took a deactivated grade';
    exception when others then
        assert sqlerrm like '%choose an active item%', sqlerrm;
    end;
    insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by)
    values ((r ->> 'source_id')::uuid, 'doffing', 'MS07-TEST', current_date, '{"grade": "B"}', 1,
            'e6000000-0000-0000-0000-0000000000a1');
    assert private.list_code(r, '{"grade": "B"}', 'grade', 'grade') = 'B', 'saved value kept';
    begin
        perform private.list_code(r, '{"grade": "Z"}', 'grade', 'grade');
        raise exception 'an unknown grade was taken';
    exception when others then
        assert sqlerrm like '%choose an active item%', sqlerrm;
    end;
    assert pg_get_functiondef('private.doc_production(jsonb, jsonb)'::regprocedure) not like '%app_setting%';
    assert pg_get_functiondef('private.doc_doffing_base(jsonb, jsonb)'::regprocedure) like '%list_code%';

    perform set_config('request.jwt.claim.sub', 'e6000000-0000-0000-0000-0000000000a1', true);
    r := pg_temp.send('owner', jsonb_build_object('id', '5f000001-0000-4000-8000-000000000002', 'base_version', 1,
        'active', false));
    assert r ->> 'status' = 'applied', 'deactivate: ' || r;
    r := pg_temp.send('owner', jsonb_build_object('id', '5f000001-0000-4000-8000-000000000001', 'base_version', 1,
        'active', false));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%last active%', 'last shift: ' || r;
    raise notice 'List checks passed';
end $$;
rollback;
