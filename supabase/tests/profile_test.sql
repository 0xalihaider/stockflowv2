-- P1-05: what a signed-in user learns about themselves, and nobody else
insert into auth.users values ('00000000-0000-0000-0000-0000000000a5'), ('00000000-0000-0000-0000-0000000000b5'),
                              ('00000000-0000-0000-0000-0000000000c5');
insert into public.app_user (user_id, full_name, role, active) values
    ('00000000-0000-0000-0000-0000000000a5', 'Acc', 'accountant', true),
    ('00000000-0000-0000-0000-0000000000b5', 'Gone', 'manager', false);

do $$
declare r jsonb;
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000a5', true);
    set local role authenticated;
    r := public.sf_my_profile();
    assert r ->> 'status' = 'ok' and r ->> 'role' = 'accountant' and r ->> 'full_name' = 'Acc', r::text;
    assert jsonb_array_length(r -> 'permissions') = (select count(*) from public.permission_item), r::text;
    assert r -> 'flags' = '["view_costs_profit", "view_salaries"]'::jsonb, r::text;
    assert (r ->> 'must_change_password')::boolean = false, r::text;

    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000b5', true);
    r := public.sf_my_profile();
    assert r = '{"status": "inactive"}'::jsonb, r::text;

    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000c5', true);
    r := public.sf_my_profile();
    assert r = '{"status": "unknown"}'::jsonb, r::text;
    reset role;

    set local role anon;
    begin
        perform public.sf_my_profile();
        raise exception 'anon should not be able to call sf_my_profile';
    exception when insufficient_privilege then null;
    end;
    reset role;
    raise notice 'Profile checks passed';
end $$;

-- P1-08: only your own "change password" flag can be cleared
update public.app_user set must_change_password = true
where user_id in ('00000000-0000-0000-0000-0000000000a5', '00000000-0000-0000-0000-0000000000b5');
do $$
declare r jsonb;
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000a5', true);
    set local role authenticated;
    assert (public.sf_my_profile() ->> 'must_change_password')::boolean;
    assert public.sf_password_changed() ->> 'status' = 'rejected', 'cleared without a new password (SEC-01)';
    reset role;
    update auth.users set encrypted_password = 'chosen' where id = '00000000-0000-0000-0000-0000000000a5';
    set local role authenticated;
    r := public.sf_password_changed();
    assert r ->> 'status' = 'ok', r::text;
    assert not (public.sf_my_profile() ->> 'must_change_password')::boolean;
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000b5', true);
    r := public.sf_password_changed();
    assert r ->> 'status' = 'rejected', 'an inactive user changes nothing: ' || r::text;
    reset role;
    assert (select must_change_password from public.app_user
            where user_id = '00000000-0000-0000-0000-0000000000b5');
    assert (select count(*) from public.audit_log where action = 'password_changed') = 1;
    raise notice 'Password flag checks passed';
end $$;
