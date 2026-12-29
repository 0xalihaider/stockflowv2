-- SEC-02: the 5-try limit of name-sign-in is claimed before the password is checked, under a lock on the name, so
-- parallel requests and several function instances cannot all pass it. A sign-in that works gives its claim back.
create table private.login_attempt (
    id   bigint generated always as identity primary key,
    name text not null,
    at   timestamptz not null default now()
);
create index login_attempt_name_idx on private.login_attempt (name, at);

-- The claim's id, or null when the name has had 5 tries in the last 15 minutes
create function public.sf_claim_name_login(identifier text) returns bigint
language plpgsql security definer set search_path = '' as $$
declare
    v_name text := lower(left(btrim(identifier), 120));
    v_id   bigint;
begin
    perform pg_advisory_xact_lock(hashtextextended('name-login:' || v_name, 0));
    delete from private.login_attempt where at < now() - interval '15 minutes';
    if (select count(*) from private.login_attempt a where a.name = v_name) >= 5 then
        return null;
    end if;
    insert into private.login_attempt (name) values (v_name) returning id into v_id;
    return v_id;
end $$;

create function public.sf_release_name_login(ticket bigint) returns void
language sql security definer set search_path = '' as $$
    delete from private.login_attempt where id = ticket
$$;

revoke all on function public.sf_claim_name_login(text), public.sf_release_name_login(bigint)
    from public, anon, authenticated;
grant execute on function public.sf_claim_name_login(text), public.sf_release_name_login(bigint) to service_role;
