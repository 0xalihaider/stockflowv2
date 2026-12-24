-- PF-21 (PRD Part 14 §10.1; Part 4 §4.4 rule 3; BR-18): a user's Linked Employee and Language.
-- A NULL language or help order = follow the Setting (label_language, help_order).
alter table public.app_user
    add column label_language text check (label_language in ('en', 'ur', 'both')),
    add column help_order     text check (help_order in ('en_first', 'ur_first')),
    add constraint app_user_linked_employee_fkey foreign key (linked_employee) references public.employee (id);

create function public.sf_admin_set_user_profile(p_user_id uuid, p_linked_employee uuid, p_label_language text,
                                                 p_help_order text, p_reason text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
    v_old     public.app_user;
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    select * into v_old from public.app_user where user_id = p_user_id for update;
    if v_old.user_id is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such user');
    end if;
    if p_linked_employee is not null
       and not exists (select 1 from public.employee e where e.id = p_linked_employee) then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such employee');
    end if;
    if p_label_language not in ('en', 'ur', 'both') or p_help_order not in ('en_first', 'ur_first') then
        return jsonb_build_object('status', 'rejected', 'reason', 'unknown language or help order');
    end if;
    update public.app_user
       set linked_employee = p_linked_employee, label_language = p_label_language, help_order = p_help_order
     where user_id = p_user_id;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Edited', 'app_user', p_user_id::text,
            jsonb_build_object(
                'old', jsonb_build_object('linked_employee', v_old.linked_employee,
                                          'label_language', v_old.label_language, 'help_order', v_old.help_order),
                'new', jsonb_build_object('linked_employee', p_linked_employee,
                                          'label_language', p_label_language, 'help_order', p_help_order),
                'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
end $$;
revoke all on function public.sf_admin_set_user_profile(uuid, uuid, text, text, text) from public, anon;
grant execute on function public.sf_admin_set_user_profile(uuid, uuid, text, text, text) to authenticated;

-- same functions as before, with the new columns (grants are kept by "create or replace")
create or replace function public.sf_admin_list_users() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    return jsonb_build_object('status', 'ok', 'users', coalesce((
        select jsonb_agg(jsonb_build_object('user_id', u.user_id, 'user_name', u.user_name, 'full_name', u.full_name,
                                            'email', a.email, 'phone', u.phone, 'role', u.role, 'active', u.active,
                                            'last_login_at', u.last_login_at,
                                            'linked_employee', u.linked_employee,
                                            'label_language', u.label_language, 'help_order', u.help_order)
                         order by lower(u.full_name), u.user_id)
        from public.app_user u left join auth.users a on a.id = u.user_id), '[]'::jsonb),
        'roles', (select jsonb_agg(jsonb_build_object('role', r.role, 'name', r.name) order by r.built_in desc, r.name)
                  from public.app_role r where r.active),
        'employees', coalesce((
            select jsonb_agg(jsonb_build_object('id', e.id, 'code', e.employee_code, 'name', e.name)
                             order by lower(e.name), e.id)
            from public.employee e
            where e.active or exists (select 1 from public.app_user u where u.linked_employee = e.id)), '[]'::jsonb));
end $$;

create or replace function public.sf_my_profile() returns jsonb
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
        'label_language', coalesce(v_user.label_language,
            (select s.value #>> '{}' from public.app_setting s where s.key = 'label_language'), 'en'),
        'help_order', coalesce(v_user.help_order,
            (select s.value #>> '{}' from public.app_setting s where s.key = 'help_order'), 'en_first'),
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
                                       ('lock_month', r.lock_month),
                                       ('approve_advance', r.approve_advance),
                                       ('manage_features', r.manage_features),
                                       ('manage_fields', r.manage_fields),
                                       ('edit_field_help', r.edit_field_help)) as f(flag, held)
            where r.role = v_user.role and f.held), '[]'::jsonb));
end $$;
