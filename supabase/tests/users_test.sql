-- P1-10: only the Owner manages users; there is always an active Owner; every change is audited (PERM-03, PERM-04)
insert into auth.users (id, email) values
    ('00000000-0000-0000-0000-0000000000a7', 'second.owner@x.pk'),
    ('00000000-0000-0000-0000-0000000000b7', 'clerk@x.pk'),
    ('00000000-0000-0000-0000-0000000000c7', 'Dash.Made@x.pk'),
    ('00000000-0000-0000-0000-0000000000d7', 'another@x.pk');
insert into public.app_user (user_id, full_name, role) values
    ('00000000-0000-0000-0000-0000000000a7', 'Second Owner', 'owner'),
    ('00000000-0000-0000-0000-0000000000b7', 'Clerk', 'manager');

do $$
declare
    owner_b constant uuid := '00000000-0000-0000-0000-0000000000a7';
    clerk   constant uuid := '00000000-0000-0000-0000-0000000000b7';
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', clerk::text, true);
    set local role authenticated;
    assert public.sf_admin_list_users() ->> 'status' = 'rejected';
    assert public.sf_admin_set_user_role(clerk, 'owner', 'me') ->> 'status' = 'rejected';
    assert public.sf_admin_set_user_active(owner_b, false, 'x') ->> 'status' = 'rejected';
    assert public.sf_admin_link_user('dash.made@x.pk', 'D', 'dash', 'viewer') ->> 'status' = 'rejected';

    perform set_config('request.jwt.claim.sub', owner_b::text, true);
    r := public.sf_admin_list_users();
    assert r ->> 'status' = 'ok' and jsonb_array_length(r -> 'users') >= 2, r::text;
    assert r -> 'users' @> '[{"email": "clerk@x.pk", "role": "manager"}]'::jsonb, r::text;

    r := public.sf_admin_set_user_role(clerk, 'accountant', '  ');
    assert r ->> 'status' = 'rejected', 'a reason is required: ' || r::text;
    assert public.sf_admin_set_user_role(clerk, 'pilot', 'x') ->> 'status' = 'rejected';
    r := public.sf_admin_set_user_role(clerk, 'accountant', 'now does the books');
    assert r ->> 'status' = 'applied', r::text;

    -- a sign-in created in the Supabase dashboard gets its StockFlow user (EQ-11)
    r := public.sf_admin_link_user('dash.made@X.pk', 'Dash Made', 'Dash1', 'viewer');
    assert r ->> 'status' = 'applied', r::text;
    assert public.sf_admin_link_user('dash.made@x.pk', 'Again', 'dash2', 'viewer') ->> 'status' = 'rejected';
    assert public.sf_admin_link_user('nobody@x.pk', 'N', 'n1', 'viewer') ->> 'status' = 'rejected';
    r := public.sf_admin_link_user('another@x.pk', 'Other', 'DASH1', 'viewer');
    assert r ->> 'status' = 'rejected', 'user names are unique without regard to case: ' || r::text;
    r := public.sf_admin_link_user('another@x.pk', 'Other', 'a@b', 'viewer');
    assert r ->> 'status' = 'rejected', 'a user name is never an email: ' || r::text;
    reset role;
    assert (select detail ->> 'old' from public.audit_log where action = 'Permission change'
            and entity_id = clerk::text) = 'manager';

    -- leave exactly one active Owner, then try to remove them
    update public.app_user set active = false where role = 'owner' and user_id <> owner_b;
    set local role authenticated;
    r := public.sf_admin_set_user_active(owner_b, false, 'leaving');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%Owner%', r::text;
    assert public.sf_admin_set_user_role(owner_b, 'viewer', 'step down') ->> 'status' = 'rejected';
    reset role;
    assert (select active and role = 'owner' from public.app_user where user_id = owner_b);

    update public.app_user set active = true where role = 'owner';
    set local role authenticated;
    r := public.sf_admin_set_user_active(owner_b, false, 'leaving');
    assert r ->> 'status' = 'applied', r::text;
    assert public.sf_admin_list_users() ->> 'status' = 'rejected', 'an inactive Owner has no power';
    reset role;
    assert (select count(*) from public.audit_log where action = 'Edited' and entity_id = owner_b::text) = 1;
    raise notice 'User admin checks passed';
end $$;

-- P1-14: a password reset is Owner only, needs a reason, flags the user and is audited
do $$
declare
    clerk constant uuid := '00000000-0000-0000-0000-0000000000b7';
    r jsonb;
begin
    update public.app_user set must_change_password = false where user_id = clerk;
    set local role authenticated;
    perform set_config('request.jwt.claim.sub', clerk::text, true);
    assert public.sf_admin_password_reset(clerk, 'x') ->> 'status' = 'rejected';
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', true);
    assert public.sf_admin_password_reset(clerk, ' ') ->> 'status' = 'rejected';
    assert public.sf_admin_password_reset(gen_random_uuid(), 'x') ->> 'status' = 'rejected';
    r := public.sf_admin_password_reset(clerk, 'forgot it');
    assert r ->> 'status' = 'applied', r::text;
    reset role;
    assert (select must_change_password from public.app_user where user_id = clerk);
    assert (select detail ->> 'reason' from public.audit_log
            where action = 'Edited' and entity_id = clerk::text and detail ->> 'field' = 'password') = 'forgot it';
    raise notice 'Password reset checks passed';
end $$;

-- P1-18: the PRD "Phone" field is stored with a new user
insert into auth.users (id, email) values ('00000000-0000-0000-0000-0000000000e7', 'phone@x.pk');
do $$
declare r jsonb;
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-00000000000a', true);
    set local role authenticated;
    r := public.sf_admin_link_user('phone@x.pk', 'With Phone', 'phone1', 'viewer', ' 0300-1234567 ');
    assert r ->> 'status' = 'applied', r::text;
    assert public.sf_admin_list_users() -> 'users' @> '[{"user_name": "phone1", "phone": "0300-1234567"}]'::jsonb;
    reset role;
    raise notice 'User phone checks passed';
end $$;
