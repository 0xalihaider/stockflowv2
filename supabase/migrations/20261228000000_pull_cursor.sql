-- P2-01: make the pull cursor safe (SYNC-11).
-- change_id used to be taken when the row was written but became visible at commit, so a slow commit could
-- appear BEHIND a cursor that had already moved past it, and no PC would ever pull it. The lock below is held
-- to the end of the transaction, so change_ids become visible in the order they are issued. Writes to synced
-- tables therefore commit one at a time, which is ample for one factory.
-- Attach this trigger to every new synced table. A function that writes several of them must take its own row
-- locks first, so that two transactions cannot wait for each other.

create function private.stamp_change_id() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    perform pg_advisory_xact_lock(hashtext('stockflow.change_seq'));
    new.change_id := nextval('public.change_seq');
    return new;
end;
$$;
revoke all on function private.stamp_change_id() from public, anon, authenticated;

create trigger party_change_id before insert or update on public.party
    for each row execute function private.stamp_change_id();
