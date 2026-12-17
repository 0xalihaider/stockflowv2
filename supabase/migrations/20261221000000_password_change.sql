-- P1-08 (PERM-04): the Owner sets a password, the user changes it at first login. The password itself is changed
-- through Supabase Auth; this clears the caller's own flag afterwards.
create function public.sf_password_changed() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
begin
    if private.current_app_role() is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'not signed in or inactive user');
    end if;
    update public.app_user set must_change_password = false where user_id = v_uid;
    insert into public.audit_log (user_id, action, entity, entity_id) values (v_uid, 'password_changed', 'app_user', v_uid::text);
    return jsonb_build_object('status', 'ok');
end $$;
revoke all on function public.sf_password_changed() from public, anon;
grant execute on function public.sf_password_changed() to authenticated;
