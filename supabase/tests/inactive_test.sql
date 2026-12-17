-- P2-17: who may no longer work. Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000a1'), ('eeeeeeee-0000-0000-0000-0000000000b1');
insert into public.app_user (user_id, full_name, role, active) values
    ('eeeeeeee-0000-0000-0000-0000000000a1', 'Here', 'viewer', true),
    ('eeeeeeee-0000-0000-0000-0000000000b1', 'Gone', 'manager', false);
do $$
declare r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000a1', true);
    set local role authenticated;
    r := public.sf_inactive_users(array['eeeeeeee-0000-0000-0000-0000000000a1',
                                        'eeeeeeee-0000-0000-0000-0000000000b1']::uuid[]);
    assert r = '{"status": "ok", "inactive": ["eeeeeeee-0000-0000-0000-0000000000b1"]}'::jsonb, r::text;
    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000b1', true);
    r := public.sf_inactive_users(array['eeeeeeee-0000-0000-0000-0000000000a1']::uuid[]);
    assert r ->> 'status' = 'rejected', 'an inactive user was answered';
    reset role;
    raise notice 'Inactive user checks passed';
end $$;
rollback;
