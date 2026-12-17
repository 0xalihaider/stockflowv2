-- P1-09 (PRD Part 12 §9.3, BR-10, PERM-10, PERM-11): Login and Failed login; the log is append-only.
alter table public.app_user add column last_login_at timestamptz;

create function private.audit_is_append_only() returns trigger
language plpgsql set search_path = '' as $$
begin
    raise exception 'the audit log cannot be changed or deleted' using errcode = '23001';
end $$;
create trigger audit_log_append_only before update or delete on public.audit_log
    for each row execute function private.audit_is_append_only();
create trigger audit_log_no_truncate before truncate on public.audit_log
    for each statement execute function private.audit_is_append_only();

create index audit_log_failed_login_idx on public.audit_log (at, entity_id) where action = 'Failed login';
create policy audit_log_read on public.audit_log for select to authenticated
    using ((select private.has_perm('admin.audit_log', 'view')));
grant select on public.audit_log to authenticated;

create function public.sf_record_login() returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
begin
    if private.current_app_role() is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'not signed in or inactive user');
    end if;
    update public.app_user set last_login_at = now() where user_id = v_uid;
    insert into public.audit_log (user_id, action, entity, entity_id) values (v_uid, 'Login', 'app_user', v_uid::text);
    return jsonb_build_object('status', 'ok');
end $$;

-- Callable without a session, so it accepts only a name and limits how much it will record:
-- five rows per name in 15 minutes and 100 rows an hour in total.
create function public.sf_record_failed_login(identifier text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_name text := lower(left(btrim(identifier), 120));
begin
    if coalesce(v_name, '') <> ''
       and (select count(*) from public.audit_log a where a.action = 'Failed login'
                and a.at > now() - interval '15 minutes' and a.entity_id = v_name) < 5
       and (select count(*) from public.audit_log a where a.action = 'Failed login'
                and a.at > now() - interval '1 hour') < 100 then
        insert into public.audit_log (action, entity, entity_id) values ('Failed login', 'app_user', v_name);
    end if;
    return jsonb_build_object('status', 'ok');     -- never says whether the name exists
end $$;

revoke all on function public.sf_record_login() from public, anon;
grant execute on function public.sf_record_login() to authenticated;
revoke all on function public.sf_record_failed_login(text) from public;
grant execute on function public.sf_record_failed_login(text) to anon, authenticated;
revoke all on function private.audit_is_append_only() from public, anon, authenticated;
