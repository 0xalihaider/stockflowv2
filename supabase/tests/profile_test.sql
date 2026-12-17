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
