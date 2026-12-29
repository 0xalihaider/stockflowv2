-- SEC-01: a temporary password is forced to change by the database, not only by the app (PERM-04).
-- SEC-07: the role and permission tables are read by active users only.
--
-- While `must_change_password` is set, private.current_app_role() answers nothing, so every permission check, policy
-- and posting function refuses. Only the functions needed to sign in and change the password ask active_role().
-- The flag clears only after auth.users shows a password change made after the temporary one was set.

alter table public.app_user
    add column password_reset_pending boolean not null default false,  -- the Owner's temporary password is coming
    add column own_password_set boolean not null default false;       -- the user has chosen one since

create function private.active_role() returns text
language sql stable security definer set search_path = '' as $$
    select u.role from public.app_user u
    join public.app_role r on r.role = u.role and r.active
    where u.user_id = (select auth.uid()) and u.active
$$;
revoke all on function private.active_role() from public, anon, authenticated;

create or replace function private.current_app_role() returns text
language sql stable security definer set search_path = '' as $$
    select u.role from public.app_user u
    join public.app_role r on r.role = u.role and r.active
    where u.user_id = (select auth.uid()) and u.active and not u.must_change_password
$$;

-- admin-users calls sf_admin_password_reset first and sets the password after it: the first change is the Owner's
create function private.note_password_change() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    update public.app_user
       set own_password_set = not password_reset_pending, password_reset_pending = false
     where user_id = new.id and must_change_password;
    return new;
end $$;
revoke all on function private.note_password_change() from public, anon, authenticated;
create trigger stockflow_password_changed after update of encrypted_password on auth.users
    for each row when (old.encrypted_password is distinct from new.encrypted_password)
    execute function private.note_password_change();

create or replace function public.sf_password_changed() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
begin
    if private.active_role() is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'not signed in or inactive user');
    end if;
    if exists (select 1 from public.app_user u
               where u.user_id = v_uid and u.must_change_password and not u.own_password_set) then
        return jsonb_build_object('status', 'rejected', 'reason', 'choose a new password first');
    end if;
    update public.app_user set must_change_password = false where user_id = v_uid;
    insert into public.audit_log (user_id, action, entity, entity_id) values (v_uid, 'password_changed', 'app_user', v_uid::text);
    return jsonb_build_object('status', 'ok');
end $$;

create or replace function public.sf_record_login() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
begin
    if private.active_role() is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'not signed in or inactive user');
    end if;
    update public.app_user set last_login_at = now() where user_id = v_uid;
    insert into public.audit_log (user_id, action, entity, entity_id) values (v_uid, 'Login', 'app_user', v_uid::text);
    return jsonb_build_object('status', 'ok');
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
    if private.active_role() is null then            -- inactive user or retired role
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

create or replace function public.sf_admin_password_reset(p_user_id uuid, p_reason text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    update public.app_user
       set must_change_password = true, password_reset_pending = true, own_password_set = false
     where user_id = p_user_id;
    if not found then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such user');
    end if;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Edited', 'app_user', p_user_id::text,
            jsonb_build_object('field', 'password', 'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
end $$;

alter policy permission_item_read on public.permission_item using ((select private.current_app_role()) is not null);
alter policy role_permission_read on public.role_permission using ((select private.current_app_role()) is not null);
alter policy app_role_read on public.app_role using ((select private.current_app_role()) is not null);
alter policy role_flag_read on public.role_flag using ((select private.current_app_role()) is not null);
