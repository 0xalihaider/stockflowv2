-- MS-05: Double beam? and Weavers by shift are saved, checked and downloaded; the old default weaver is kept and
-- stands for the first shift. Rolled back.
begin;
insert into auth.users values ('d0000000-0000-0000-0000-0000000005a1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role)
    values ('d0000000-0000-0000-0000-0000000005a1', 'L Owner', 'owner');

create function pg_temp.send(p_entity text, p_payload jsonb) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'd0000000-0000-0000-0000-0000000005a1', true);
    set local role authenticated;
    execute format('select public.sf_upsert_%s($1)', p_entity) into r
        using jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 0) || p_payload;
    reset role;
    return r;
end $$;

do $$
declare
    akram  uuid := gen_random_uuid();
    v_loom uuid := gen_random_uuid();
    r      jsonb;
    bad    jsonb;
    p      jsonb;
    l      public.loom;
    first  text;
    other  text;
begin
    select code into first from public.list_item where kind = 'shift' and active order by sort_no, name limit 1;
    select code into other from public.list_item where kind = 'shift' and active order by sort_no, name offset 1 limit 1;
    r := pg_temp.send('employee', jsonb_build_object('id', akram, 'name', 'Akram', 'job', 'Weaver',
        'pay_type', 'Salary', 'active', true));
    assert r ->> 'status' = 'applied', 'employee ' || r::text;
    p := jsonb_build_object('id', v_loom, 'loom_no', 'L-55', 'loom_type', 'Air Jet', 'width_in', '72', 'rpm', '600',
        'active', true);

    foreach bad in array array[
        jsonb_build_object('Evening', jsonb_build_array(akram)),
        jsonb_build_object(first, jsonb_build_array(gen_random_uuid())),
        jsonb_build_object(first, 'x'),
        '["x"]'::jsonb]
    loop
        r := pg_temp.send('loom', p || jsonb_build_object('weavers', bad));
        assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'weavers%', 'bad weavers ' || bad || ' ' || r;
    end loop;

    -- a loom from before MS-05: its default weaver works the first shift only
    r := pg_temp.send('loom', p || jsonb_build_object('default_weaver_id', akram));
    assert r ->> 'status' = 'applied', 'legacy ' || r;
    select * into l from public.loom where id = v_loom;
    assert not l.double_beam and l.weavers is null, 'legacy defaults';
    assert private.loom_weaver(l, first) = akram::text and private.loom_weaver(l, other) is null, 'legacy weaver';

    r := pg_temp.send('loom', jsonb_build_object('id', v_loom, 'base_version', 1, 'double_beam', true,
        'weavers', jsonb_build_object(other, jsonb_build_array(akram))));
    assert r ->> 'status' = 'applied', 'v3 ' || r;
    select * into l from public.loom where id = v_loom;
    assert l.double_beam and l.default_weaver_id = akram, 'old value kept';
    assert private.loom_weaver(l, other) = akram::text and private.loom_weaver(l, first) is null, 'by shift';
    assert (select x -> 'weavers' = l.weavers and (x ->> 'double_beam')::boolean
            from public.sf_pull_looms(0) x where x ->> 'id' = v_loom::text), 'pull';
    raise notice 'Loom v3 checks passed';
end $$;
rollback;
