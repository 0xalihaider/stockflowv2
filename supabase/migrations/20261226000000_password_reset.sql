-- P1-14 (PERM-03, PERM-04): the database side of a password reset. The admin-users Edge Function calls this as
-- the Owner and only then changes the password with its server-held key.
create function public.sf_admin_password_reset(p_user_id uuid, p_reason text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    update public.app_user set must_change_password = true where user_id = p_user_id;
    if not found then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such user');
    end if;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Edited', 'app_user', p_user_id::text,
            jsonb_build_object('field', 'password', 'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
end $$;
revoke all on function public.sf_admin_password_reset(uuid, text) from public, anon;
grant execute on function public.sf_admin_password_reset(uuid, text) to authenticated;
