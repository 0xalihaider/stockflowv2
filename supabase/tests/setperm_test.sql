-- P1-12: the Owner copies a role and ticks permissions; audited; the Owner role cannot be changed
insert into auth.users (id) values ('00000000-0000-0000-0000-0000000000a8'), ('00000000-0000-0000-0000-0000000000b8');
insert into public.app_user (user_id, full_name, role) values
    ('00000000-0000-0000-0000-0000000000a8', 'Boss', 'owner'),
    ('00000000-0000-0000-0000-0000000000b8', 'Staff', 'manager');

do $$
declare
    boss  constant text := '00000000-0000-0000-0000-0000000000a8';
    staff constant text := '00000000-0000-0000-0000-0000000000b8';
    pay   constant jsonb := '[{"sub_menu": "finance.make_payment", "can_view": true, "can_add": true,
                               "can_edit": false, "can_cancel": false}]';
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', staff, true);
    set local role authenticated;
    assert public.sf_admin_list_roles() ->> 'status' = 'rejected';
    assert public.sf_admin_copy_role('viewer', 'Mine') ->> 'status' = 'rejected';
    assert public.sf_admin_set_permissions('manager', pay, '{}', 'x') ->> 'status' = 'rejected';

    perform set_config('request.jwt.claim.sub', boss, true);
    r := public.sf_admin_copy_role('viewer', 'Gate Guard 2');
    assert r ->> 'status' = 'applied' and r ->> 'role' = 'gate_guard_2', r::text;
    assert public.sf_admin_copy_role('viewer', 'Gate Guard 2') ->> 'status' = 'rejected';
    assert public.sf_admin_copy_role('pilot', 'X') ->> 'status' = 'rejected';
    assert public.sf_admin_copy_role('viewer', '  !!  ') ->> 'status' = 'rejected';
    reset role;
    assert (select count(*) from public.role_permission where role = 'gate_guard_2')
         = (select count(*) from public.permission_item);
    assert (select copied_from from public.app_role where role = 'gate_guard_2') = 'viewer';

    set local role authenticated;
    assert public.sf_admin_set_permissions('owner', pay, '{}', 'x') ->> 'status' = 'rejected';
    assert public.sf_admin_set_permissions('manager', pay, '{}', ' ') ->> 'status' = 'rejected';
    assert public.sf_admin_set_permissions('manager',
        '[{"sub_menu": "nope", "can_view": true, "can_add": false, "can_edit": false, "can_cancel": false}]',
        '{}', 'x') ->> 'status' = 'rejected';
    assert public.sf_admin_set_permissions('manager', '[]', '{"fly": true}', 'x') ->> 'status' = 'rejected';
    r := public.sf_admin_set_permissions('manager', pay, '{"view_salaries": true}', 'owner allows payments');
    assert r ->> 'status' = 'applied', r::text;
    perform set_config('request.jwt.claim.sub', staff, true);
    assert private.has_perm('finance.make_payment', 'add') and private.has_flag('view_salaries');
    reset role;
    assert (select detail -> 'old' -> 0 ->> 'can_add' from public.audit_log
            where action = 'Permission change' and entity = 'app_role' and entity_id = 'manager') = 'false';

    perform set_config('request.jwt.claim.sub', boss, true);
    set local role authenticated;
    r := public.sf_admin_list_roles();
    assert r ->> 'status' = 'ok' and r -> 'roles' @> '[{"role": "gate_guard_2", "built_in": false}]', r::text;
    reset role;
    raise notice 'Role permission checks passed';
end $$;

-- P1-13: the first-run question about "(setting)" cells is asked until the Owner has answered it
do $$
begin
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000b8', true);
    set local role authenticated;
    assert public.sf_admin_setup_state() ->> 'status' = 'rejected';
    assert public.sf_admin_finish_setup() ->> 'status' = 'rejected';
    perform set_config('request.jwt.claim.sub', '00000000-0000-0000-0000-0000000000a8', true);
    assert public.sf_admin_setup_state() = '{"status": "ok", "done": false}'::jsonb;
    assert public.sf_admin_finish_setup() ->> 'status' = 'applied';
    assert public.sf_admin_finish_setup() ->> 'status' = 'applied';
    assert public.sf_admin_setup_state() = '{"status": "ok", "done": true}'::jsonb;
    reset role;
    raise notice 'Setup state checks passed';
end $$;
