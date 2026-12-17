-- P1-12 (PRD Part 12 §9.2, PERM-02, PERM-12, BR-10): copy a role and tick permissions. Owner only.
-- The Owner role itself cannot be changed, so the factory cannot lock itself out.

create function public.sf_admin_list_roles() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    return jsonb_build_object('status', 'ok', 'roles', (
        select jsonb_agg(jsonb_build_object(
                   'role', r.role, 'name', r.name, 'built_in', r.built_in,
                   'permissions', coalesce((
                       select jsonb_agg(jsonb_build_object('sub_menu', p.sub_menu, 'can_view', p.can_view,
                              'can_add', p.can_add, 'can_edit', p.can_edit, 'can_cancel', p.can_cancel,
                              'is_setting', p.is_setting))
                       from public.role_permission p where p.role = r.role), '[]'::jsonb),
                   'flags', coalesce((select to_jsonb(f) - 'role' from public.role_flag f where f.role = r.role),
                                     '{}'::jsonb))
               order by r.built_in desc, r.name)
        from public.app_role r where r.active));
end $$;

create function public.sf_admin_copy_role(p_from text, p_name text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
    v_name    text := btrim(p_name);
    v_role    text := btrim(regexp_replace(lower(btrim(p_name)), '[^a-z0-9]+', '_', 'g'), '_');
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    if not exists (select 1 from public.app_role r where r.role = p_from and r.active) then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such role to copy');
    end if;
    if coalesce(v_role, '') !~ '^[a-z][a-z0-9_]{1,39}$' then
        return jsonb_build_object('status', 'rejected', 'reason', 'name: 2 to 40 characters, starting with a letter');
    end if;
    insert into public.app_role (role, name, copied_from) values (v_role, v_name, p_from);
    insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel)
    select v_role, p.sub_menu, p.can_view, p.can_add, p.can_edit, p.can_cancel
    from public.role_permission p where p.role = p_from;
    insert into public.role_flag (role, override_credit_limit, view_costs_profit, view_salaries,
                                  approve_large_expense, lock_month)
    select v_role, f.override_credit_limit, f.view_costs_profit, f.view_salaries, f.approve_large_expense, f.lock_month
    from public.role_flag f where f.role = p_from;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Permission change', 'app_role', v_role,
            jsonb_build_object('copied_from', p_from, 'name', v_name));
    return jsonb_build_object('status', 'applied', 'role', v_role);
exception when unique_violation then
    return jsonb_build_object('status', 'rejected', 'reason', 'a role with this name already exists');
end $$;

-- p_rows: [{sub_menu, can_view, can_add, can_edit, can_cancel}] (only those given change); p_flags: {flag: bool}
create function public.sf_admin_set_permissions(p_role text, p_rows jsonb, p_flags jsonb, p_reason text)
returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
    v_old     jsonb;
    v_old_f   jsonb;
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    if p_role = 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'the Owner role cannot be changed');
    end if;
    perform 1 from public.app_role r where r.role = p_role and r.active for update;
    if not found then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such role');
    end if;
    if exists (select 1 from jsonb_to_recordset(p_rows) as x(sub_menu text)
               where not exists (select 1 from public.permission_item i where i.sub_menu = x.sub_menu))
       or exists (select 1 from jsonb_object_keys(p_flags) k where k not in (
               'override_credit_limit', 'view_costs_profit', 'view_salaries', 'approve_large_expense', 'lock_month'))
    then
        return jsonb_build_object('status', 'rejected', 'reason', 'unknown permission');
    end if;

    select coalesce(jsonb_agg(to_jsonb(p) - 'role' - 'is_setting' order by p.sub_menu), '[]'::jsonb) into v_old
    from public.role_permission p
    where p.role = p_role and p.sub_menu in (select x.sub_menu from jsonb_to_recordset(p_rows) as x(sub_menu text));
    select to_jsonb(f) - 'role' into v_old_f from public.role_flag f where f.role = p_role;

    insert into public.role_permission as p (role, sub_menu, can_view, can_add, can_edit, can_cancel)
    select p_role, x.sub_menu, x.can_view, x.can_add, x.can_edit, x.can_cancel
    from jsonb_to_recordset(p_rows)
        as x(sub_menu text, can_view boolean, can_add boolean, can_edit boolean, can_cancel boolean)
    on conflict (role, sub_menu) do update
        set can_view = excluded.can_view, can_add = excluded.can_add,
            can_edit = excluded.can_edit, can_cancel = excluded.can_cancel;

    insert into public.role_flag (role) values (p_role) on conflict (role) do nothing;
    update public.role_flag f set
        override_credit_limit = coalesce((p_flags ->> 'override_credit_limit')::boolean, f.override_credit_limit),
        view_costs_profit     = coalesce((p_flags ->> 'view_costs_profit')::boolean, f.view_costs_profit),
        view_salaries         = coalesce((p_flags ->> 'view_salaries')::boolean, f.view_salaries),
        approve_large_expense = coalesce((p_flags ->> 'approve_large_expense')::boolean, f.approve_large_expense),
        lock_month            = coalesce((p_flags ->> 'lock_month')::boolean, f.lock_month)
    where f.role = p_role;

    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Permission change', 'app_role', p_role,
            jsonb_build_object('old', v_old, 'new', p_rows, 'old_flags', v_old_f, 'new_flags', p_flags,
                               'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
exception when not_null_violation or invalid_text_representation then
    return jsonb_build_object('status', 'rejected', 'reason', 'every permission needs true or false');
end $$;

revoke all on function public.sf_admin_list_roles(), public.sf_admin_copy_role(text, text),
                       public.sf_admin_set_permissions(text, jsonb, jsonb, text) from public, anon;
grant execute on function public.sf_admin_list_roles(), public.sf_admin_copy_role(text, text),
                          public.sf_admin_set_permissions(text, jsonb, jsonb, text) to authenticated;
