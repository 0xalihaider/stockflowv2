-- BUG-12: the User Name limiter counted rows that anyone holding the publishable key could write, so it could be
-- filled to lock a name out, or to stop counting. It now counts only rows the name-sign-in Edge Function writes.
-- Apply this before deploying the new name-sign-in function.
create function public.sf_record_failed_name_login(identifier text) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_name text := lower(left(btrim(identifier), 120));
begin
    -- a real user name is always counted; made-up names share a cap of 100 rows an hour
    if coalesce(v_name, '') <> ''
       and (select count(*) from public.audit_log a where a.action = 'Failed login' and a.detail ->> 'via' = 'name-sign-in'
                and a.at > now() - interval '15 minutes' and a.entity_id = v_name) < 5
       and (exists (select 1 from public.app_user u where lower(u.user_name) = v_name)
            or (select count(*) from public.audit_log a where a.action = 'Failed login'
                    and a.detail ->> 'via' = 'name-sign-in' and a.at > now() - interval '1 hour') < 100) then
        insert into public.audit_log (action, entity, entity_id, detail)
        values ('Failed login', 'app_user', v_name, '{"via": "name-sign-in"}');
    end if;
end $$;

revoke all on function public.sf_record_failed_name_login(text) from public, anon, authenticated;
grant execute on function public.sf_record_failed_name_login(text) to service_role;
