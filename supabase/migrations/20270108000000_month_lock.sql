-- P3-09 (BR-11, FIN-55, FIN-E8): a locked month takes no new rows. The Cost Sheet step (P8-59) locks months.

create table public.month_lock (
    month      date primary key check (extract(day from month) = 1),
    locked     boolean not null,
    locked_by  uuid not null,
    locked_at  timestamptz not null default now(),
    change_id  bigint not null default nextval('public.change_seq')
);
create trigger month_lock_change_id before insert or update on public.month_lock
    for each row execute function private.stamp_change_id();
alter table public.month_lock enable row level security;
create policy month_lock_read on public.month_lock for select to authenticated
    using ((select private.current_app_role()) is not null);
revoke all on public.month_lock from anon, authenticated;
grant select on public.month_lock to authenticated;

-- Locking waits for postings in progress, and postings wait for a lock being set.
create function private.month_lock_guard() returns trigger
language plpgsql set search_path = '' as $$
begin
    perform pg_advisory_xact_lock(hashtext('stockflow.month_lock'));
    return new;
end $$;
create trigger month_lock_exclusive before insert or update on public.month_lock
    for each row execute function private.month_lock_guard();

create function private.check_month_open() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_date date := (to_jsonb(new) ->> tg_argv[0])::date;
begin
    perform pg_advisory_xact_lock_shared(hashtext('stockflow.month_lock'));
    if exists (select 1 from public.month_lock where locked and month = date_trunc('month', v_date)::date) then
        raise exception 'the month % is locked', to_char(v_date, 'YYYY-MM') using errcode = '23514';
    end if;
    if tg_table_name = 'bill_void' and exists (
        select 1 from public.bill b join public.month_lock m on m.month = date_trunc('month', b.bill_date)::date
        where b.id = (to_jsonb(new) ->> 'bill_id')::uuid and m.locked) then
        raise exception 'the month of the bill is locked' using errcode = '23514';
    end if;
    return new;
end $$;
revoke all on function private.month_lock_guard(), private.check_month_open() from public, anon, authenticated;
create trigger stock_movement_month_open before insert on public.stock_movement
    for each row execute function private.check_month_open('move_date');
create trigger ledger_line_month_open before insert on public.ledger_line
    for each row execute function private.check_month_open('entry_date');
create trigger cash_line_month_open before insert on public.cash_line
    for each row execute function private.check_month_open('entry_date');
create trigger bill_month_open before insert on public.bill
    for each row execute function private.check_month_open('bill_date');
create trigger bill_void_month_open before insert on public.bill_void
    for each row execute function private.check_month_open('void_date');
create trigger bill_allocation_month_open before insert on public.bill_allocation
    for each row execute function private.check_month_open('entry_date');
create trigger gatepass_month_open before insert on public.gatepass
    for each row execute function private.check_month_open('pass_date');

create function public.sf_pull_month_locks(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select jsonb_build_object('id', to_char(t.month, 'YYYY-MM'), 'locked', t.locked, 'change_id', t.change_id)
    from public.month_lock t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_month_locks(bigint, integer) from public, anon;
grant execute on function public.sf_pull_month_locks(bigint, integer) to authenticated;
