-- P1-10 (PRD Part 12 §9.1, PERM-03, PERM-04, BR-07): the Owner manages users. Users are never deleted.
alter table public.app_user
    add column user_name        text check (user_name ~ '^[^@[:space:]]{2,40}$'),  -- PD-21; '@' would be an email
    add column phone            text,
    add column linked_employee  uuid;            -- FK added with the Employees master (P4)
create unique index app_user_user_name_key on public.app_user (lower(user_name));
-- the email is not copied here: auth.users is its only home

-- returns null when the change may go ahead, else why not
create function private.owner_change_refusal(p_reason text) returns text
language plpgsql security definer set search_path = '' as $$
begin
    if coalesce(private.current_app_role(), '') <> 'owner' then
        return 'PERM: only the Owner manages users';
    end if;
    if p_reason is not null and btrim(p_reason) = '' then
        return 'a reason is required';
    end if;
    return null;
end $$;

-- true when p_user is the only active Owner. Locks the Owner rows, so two Owners cannot remove each other at once.
create function private.is_last_owner(p_user uuid) returns boolean
language plpgsql security definer set search_path = '' as $$
declare
    v_owners uuid[];
begin
    select array_agg(o.user_id) into v_owners
    from (select user_id from public.app_user where role = 'owner' and active order by user_id for update) o;
    return v_owners = array[p_user];
end $$;

create function public.sf_admin_list_users() returns jsonb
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
                                            'last_login_at', u.last_login_at)
                         order by lower(u.full_name), u.user_id)
        from public.app_user u left join auth.users a on a.id = u.user_id), '[]'::jsonb),
        'roles', (select jsonb_agg(jsonb_build_object('role', r.role, 'name', r.name) order by r.built_in desc, r.name)
                  from public.app_role r where r.active));
end $$;

create function public.sf_admin_set_user_role(p_user_id uuid, p_role text, p_reason text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
    v_old     text;
    v_last    boolean;
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    if not exists (select 1 from public.app_role r where r.role = p_role and r.active) then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such role');
    end if;
    v_last := private.is_last_owner(p_user_id);
    select role into v_old from public.app_user where user_id = p_user_id for update;
    if v_old is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such user');
    end if;
    if v_last and p_role <> 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'there must always be an active Owner');
    end if;
    update public.app_user set role = p_role where user_id = p_user_id;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Permission change', 'app_user', p_user_id::text,
            jsonb_build_object('old', v_old, 'new', p_role, 'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
end $$;

create function public.sf_admin_set_user_active(p_user_id uuid, p_active boolean, p_reason text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
    v_old     boolean;
    v_last    boolean;
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    v_last := private.is_last_owner(p_user_id);
    select active into v_old from public.app_user where user_id = p_user_id for update;
    if v_old is null or p_active is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such user');
    end if;
    if v_last and not p_active then
        return jsonb_build_object('status', 'rejected', 'reason', 'there must always be an active Owner');
    end if;
    update public.app_user set active = p_active where user_id = p_user_id;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Edited', 'app_user', p_user_id::text,
            jsonb_build_object('field', 'active', 'old', v_old, 'new', p_active, 'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
end $$;

create function public.sf_admin_link_user(p_email text, p_full_name text, p_user_name text, p_role text)
returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
    v_id      uuid;
    v_email   text;
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    select a.id, a.email into v_id, v_email from auth.users a where lower(a.email) = lower(btrim(p_email));
    if v_id is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'no sign-in with this email');
    end if;
    if exists (select 1 from public.app_user u where u.user_id = v_id) then
        return jsonb_build_object('status', 'rejected', 'reason', 'this sign-in already has a user');
    end if;
    if not exists (select 1 from public.app_role r where r.role = p_role and r.active) then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such role');
    end if;
    if coalesce(btrim(p_full_name), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'full name is required');
    end if;
    insert into public.app_user (user_id, full_name, role, user_name, must_change_password)
    values (v_id, btrim(p_full_name), p_role, nullif(btrim(p_user_name), ''), true);
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Created', 'app_user', v_id::text,
            jsonb_build_object('email', v_email, 'role', p_role));
    return jsonb_build_object('status', 'applied', 'user_id', v_id);
exception
    when unique_violation then
        return jsonb_build_object('status', 'rejected', 'reason', 'this user name is taken');
    when check_violation then
        return jsonb_build_object('status', 'rejected', 'reason', 'user name: 2 to 40 characters, no spaces or @');
end $$;

revoke all on function private.owner_change_refusal(text), private.is_last_owner(uuid) from public, anon, authenticated;
revoke all on function public.sf_admin_list_users(), public.sf_admin_set_user_role(uuid, text, text),
                       public.sf_admin_set_user_active(uuid, boolean, text),
                       public.sf_admin_link_user(text, text, text, text) from public, anon;
grant execute on function public.sf_admin_list_users(), public.sf_admin_set_user_role(uuid, text, text),
                          public.sf_admin_set_user_active(uuid, boolean, text),
                          public.sf_admin_link_user(text, text, text, text) to authenticated;
