-- P1-05: the signed-in user's own role and permissions in one call (the app caches it, PERM-E5).
alter table public.app_user add column must_change_password boolean not null default false;

create function public.sf_my_profile() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare
    v_user public.app_user;
begin
    select * into v_user from public.app_user where user_id = (select auth.uid());
    if v_user.user_id is null then
        return jsonb_build_object('status', 'unknown');
    end if;
    if private.current_app_role() is null then       -- inactive user or retired role
        return jsonb_build_object('status', 'inactive');
    end if;
    return jsonb_build_object(
        'status', 'ok',
        'user_id', v_user.user_id,
        'full_name', v_user.full_name,
        'role', v_user.role,
        'must_change_password', v_user.must_change_password,
        'permissions', coalesce((
            select jsonb_agg(jsonb_build_object('sub_menu', p.sub_menu, 'can_view', p.can_view, 'can_add', p.can_add,
                                                'can_edit', p.can_edit, 'can_cancel', p.can_cancel)
                             order by p.sub_menu)
            from public.role_permission p where p.role = v_user.role), '[]'::jsonb),
        'flags', coalesce((
            select jsonb_agg(f.flag order by f.flag)
            from public.role_flag r
            cross join lateral (values ('override_credit_limit', r.override_credit_limit),
                                       ('view_costs_profit', r.view_costs_profit),
                                       ('view_salaries', r.view_salaries),
                                       ('approve_large_expense', r.approve_large_expense),
                                       ('lock_month', r.lock_month)) as f(flag, held)
            where r.role = v_user.role and f.held), '[]'::jsonb));
end $$;
revoke all on function public.sf_my_profile() from public, anon;
grant execute on function public.sf_my_profile() to authenticated;
