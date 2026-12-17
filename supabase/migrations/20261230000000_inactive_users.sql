-- P2-17: lets an online PC learn which of its own past users may no longer work, so that it can remove their
-- offline sign-in (SYNC-20, PERM-04). It answers only about ids the caller already holds.
create function public.sf_inactive_users(p_ids uuid[]) returns jsonb
language plpgsql stable security definer set search_path = '' as $$
begin
    if private.current_app_role() is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'not signed in or inactive user');
    end if;
    return jsonb_build_object('status', 'ok', 'inactive', coalesce((
        select jsonb_agg(asked.id)
        from unnest(p_ids[1:200]) as asked(id)
        left join public.app_user u on u.user_id = asked.id
        where u.user_id is null or not u.active), '[]'::jsonb));
end $$;
revoke all on function public.sf_inactive_users(uuid[]) from public, anon;
grant execute on function public.sf_inactive_users(uuid[]) to authenticated;
