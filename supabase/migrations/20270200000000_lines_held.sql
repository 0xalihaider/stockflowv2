-- SYNC-03 for every role: a Manager's or Accountant's PC is not sent every book line (PD-91), so it could not tell a
-- line the server never made from one it may not see. It asks which of its own line ids exist. Only ids are answered,
-- never a figure; ids come from random entry ids, so they cannot be guessed.
-- A refusal is an error, never an empty answer: the PC reads "not listed" as "the server does not have it".
create function public.sf_lines_held(ids uuid[]) returns table (id uuid)
language plpgsql stable security definer set search_path = '' as $$
begin
    if private.current_app_role() is null then
        raise insufficient_privilege using message = 'not an active user';
    end if;
    if cardinality(ids) > 500 then
        raise exception 'at most 500 ids at once';
    end if;
    return query
    select w.id from unnest(ids) as w(id)
    where exists (select 1 from public.stock_movement b where b.id = w.id)
        or exists (select 1 from public.ledger_line b where b.id = w.id)
        or exists (select 1 from public.cash_line b where b.id = w.id)
        or exists (select 1 from public.worker_line b where b.id = w.id)
        or exists (select 1 from public.bill b where b.id = w.id)
        or exists (select 1 from public.bill_allocation b where b.id = w.id);
end $$;
revoke all on function public.sf_lines_held(uuid[]) from public, anon;
grant execute on function public.sf_lines_held(uuid[]) to authenticated;
