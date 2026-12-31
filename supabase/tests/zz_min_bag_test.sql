-- Minimum bag stock: one setting, written only by the Owner, whole bags of yarn types that exist. Rolled back.
begin;
insert into auth.users (id) values ('e8000000-0000-0000-0000-0000000000a1'), ('e8000000-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e8000000-0000-0000-0000-0000000000a1', 'M Owner', 'owner'),
    ('e8000000-0000-0000-0000-0000000000b1', 'M Manager', 'manager');

create function pg_temp.act(p_who text) returns void language sql as $$
    select set_config('request.jwt.claim.sub', 'e8000000-0000-0000-0000-0000000000' || p_who, true)
$$;
create function pg_temp.put(p_value jsonb, p_base integer) returns jsonb language sql as $$
    select public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'min_bag_stock',
        'value', p_value, 'base_version', p_base))
$$;

do $$
declare
    r jsonb;
    v_base integer := (select version from public.app_setting where key = 'min_bag_stock');
    v_bad jsonb;
begin
    perform pg_temp.act('b1');
    r := pg_temp.put('{"Cotton": 100}', v_base);
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', r::text;

    perform pg_temp.act('a1');
    foreach v_bad in array array['{"Cotton": -1}', '{"Cotton": 2.5}', '{"Cotton": "5"}', '{"No such": 5}', '[]']::jsonb[]
    loop
        r := pg_temp.put(v_bad, v_base);
        assert r ->> 'status' = 'rejected', v_bad::text || r::text;
    end loop;
    r := pg_temp.put('{"Cotton": 100, "PC": 0}', v_base);
    assert r ->> 'status' = 'applied', r::text;
    assert (select value from public.app_setting where key = 'min_bag_stock') = '{"Cotton": 100, "PC": 0}';
    r := pg_temp.put('{}', v_base);
    assert r ->> 'status' = 'conflict', r::text;
    assert exists (select 1 from public.sf_pull_settings(0) p where p ->> 'key' = 'min_bag_stock'), 'downloads';
    assert not has_table_privilege('authenticated', 'public.app_setting', 'update'), 'no direct write';
end $$;
rollback;
