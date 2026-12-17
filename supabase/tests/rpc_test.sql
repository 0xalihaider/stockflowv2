-- Run after local_stub_auth.sql and the migrations:  psql -v ON_ERROR_STOP=1 -f rpc_test.sql
-- Each check raises an exception on failure.
insert into auth.users values ('00000000-0000-0000-0000-00000000000a'), ('00000000-0000-0000-0000-00000000000b'),
                              ('00000000-0000-0000-0000-00000000000c');
insert into public.app_user values ('00000000-0000-0000-0000-00000000000a', 'Owner', 'owner'),
                                   ('00000000-0000-0000-0000-00000000000b', 'Manager', 'manager'),
                                   ('00000000-0000-0000-0000-00000000000c', 'Viewer', 'viewer');

create or replace function pg_temp.call_as(p_user text, p_payload jsonb) returns jsonb language plpgsql as $$
declare r jsonb;
begin
    perform set_config('request.jwt.claim.sub', p_user, true);
    set local role authenticated;
    r := public.sf_upsert_party(p_payload);
    reset role;
    return r;
end $$;

do $$
declare
    owner_id text := '00000000-0000-0000-0000-00000000000a';
    mgr_id   text := '00000000-0000-0000-0000-00000000000b';
    view_id  text := '00000000-0000-0000-0000-00000000000c';
    p1 text := '11111111-1111-1111-1111-111111111111';
    r jsonb;
begin
    -- 1 manager adds a party -> applied, code issued by server
    r := pg_temp.call_as(mgr_id, jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', p1, 'base_version', 0,
         'party_name', ' Example Textiles ', 'party_type', 'Company', 'roles', '["Buyer"]'::jsonb, 'credit_limit', '0'));
    assert r ->> 'status' = 'applied' and r ->> 'party_code' = 'P-0001', r::text;

    -- 2 replay of the same client_doc_id -> duplicate, no second row
    r := pg_temp.call_as(owner_id, jsonb_build_object('client_doc_id', 'aaaaaaaa-0000-0000-0000-000000000001',
         'id', gen_random_uuid(), 'base_version', 0, 'party_name', 'B', 'party_type', 'Person', 'roles', '["Other"]'::jsonb));
    assert r ->> 'status' = 'applied', r::text;
    r := pg_temp.call_as(owner_id, jsonb_build_object('client_doc_id', 'aaaaaaaa-0000-0000-0000-000000000001',
         'id', gen_random_uuid(), 'base_version', 0, 'party_name', 'B', 'party_type', 'Person', 'roles', '["Other"]'::jsonb));
    assert r ->> 'status' = 'duplicate' and (select count(*) from public.party) = 2, r::text;

    -- 3 manager may not edit; viewer may not add; manager may not set a credit limit
    r := pg_temp.call_as(mgr_id, jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', p1, 'base_version', 1,
         'party_name', 'X', 'party_type', 'Company', 'roles', '["Buyer"]'::jsonb));
    assert r ->> 'status' = 'rejected', r::text;
    r := pg_temp.call_as(view_id, jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid(),
         'base_version', 0, 'party_name', 'X', 'party_type', 'Company', 'roles', '["Buyer"]'::jsonb));
    assert r ->> 'status' = 'rejected', r::text;
    r := pg_temp.call_as(mgr_id, jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', gen_random_uuid(),
         'base_version', 0, 'party_name', 'X', 'party_type', 'Company', 'roles', '["Buyer"]'::jsonb, 'credit_limit', '5000'));
    assert r ->> 'status' = 'rejected', r::text;

    -- 4 owner edits with the right version -> applied v2; stale version -> conflict
    r := pg_temp.call_as(owner_id, jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', p1, 'base_version', 1,
         'party_name', 'Example Textiles Ltd', 'party_type', 'Company', 'roles', '["Buyer","Supplier"]'::jsonb,
         'credit_limit', '300000'));
    assert r ->> 'status' = 'applied' and (r ->> 'version')::int = 2, r::text;
    r := pg_temp.call_as(owner_id, jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', p1, 'base_version', 1,
         'party_name', 'Stale', 'party_type', 'Company', 'roles', '["Buyer"]'::jsonb, 'credit_limit', '300000'));
    assert r ->> 'status' = 'conflict' and (r ->> 'version')::int = 2, r::text;

    -- 5 invalid data -> rejected with reason, stored under the key
    r := pg_temp.call_as(owner_id, jsonb_build_object('client_doc_id', 'aaaaaaaa-0000-0000-0000-000000000002',
         'id', gen_random_uuid(), 'base_version', 0, 'party_name', 'Bad', 'party_type', 'Company', 'roles', '["Pilot"]'::jsonb));
    assert r ->> 'status' = 'rejected', r::text;
    assert (select result ->> 'status' from public.applied_doc
            where client_doc_id = 'aaaaaaaa-0000-0000-0000-000000000002') = 'rejected';
    raise notice 'RPC checks passed';
end $$;

-- 6 RLS: direct writes are refused; reads follow role permission; anon sees nothing
do $$
declare n int;
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000c', true);
    set local role authenticated;
    select count(*) into n from public.party;
    assert n = 2, 'viewer should read parties';
    begin
        insert into public.party (id, party_name, party_type, roles, created_by)
        values (gen_random_uuid(), 'Direct', 'Company', '{Buyer}', gen_random_uuid());
        raise exception 'direct insert should have been refused';
    exception when insufficient_privilege then null;
    end;
    reset role;
    set local role anon;
    begin
        select count(*) into n from public.party;
        raise exception 'anon should not read parties';
    exception when insufficient_privilege then null;
    end;
    begin
        perform public.sf_upsert_party('{}'::jsonb);
        raise exception 'anon should not execute the RPC';
    exception when insufficient_privilege then null;
    end;
    reset role;
    raise notice 'RLS checks passed';
end $$;

-- 7 flags follow the signed-in user's role; no client role may write the permission tables
do $$
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000b', true);
    set local role authenticated;
    assert not private.has_flag('view_salaries'), 'manager must not see salaries';
    assert not private.has_perm('finance.make_payment', 'add'), 'setting cell starts Off';
    begin
        update public.role_permission set can_edit = true where role = 'manager';
        raise exception 'permission update should have been refused';
    exception when insufficient_privilege then null;
    end;
    begin
        update public.role_flag set view_salaries = true;
        raise exception 'flag update should have been refused';
    exception when insufficient_privilege then null;
    end;
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', true);
    assert private.has_flag('view_salaries') and not private.has_flag('nonsense');
    reset role;
    raise notice 'Flag checks passed';
end $$;
