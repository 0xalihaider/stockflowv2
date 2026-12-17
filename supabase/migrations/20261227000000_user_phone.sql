-- P1-18 (PRD Part 12 §9.1 "Email / Phone"): store the phone when a user is added. p_phone is optional, so calls
-- with four arguments keep working.
drop function public.sf_admin_link_user(text, text, text, text);
create function public.sf_admin_link_user(p_email text, p_full_name text, p_user_name text, p_role text,
                                          p_phone text default '')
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
    insert into public.app_user (user_id, full_name, role, user_name, phone, must_change_password)
    values (v_id, btrim(p_full_name), p_role, nullif(btrim(p_user_name), ''), nullif(btrim(p_phone), ''), true);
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
revoke all on function public.sf_admin_link_user(text, text, text, text, text) from public, anon;
grant execute on function public.sf_admin_link_user(text, text, text, text, text) to authenticated;
