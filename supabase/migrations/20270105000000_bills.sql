-- P3-06 (FIN-04, FIN-05, FIN-E4, FIN-E5): bills, invoices and allocations. Paid and Status are derived.

create table public.bill (
    id             uuid primary key,
    direction      text not null check (direction in ('payable', 'receivable')),
    party_id       uuid not null references public.party (id),
    bill_no        text not null,
    bill_date      date not null,
    due_date       date not null,
    total          numeric not null check (total > 0 and total < 'Infinity'),
    source_type    text not null check (source_type in ('bora', 'sizing_out', 'purchase', 'expense', 'sales_invoice', 'job_work_delivery', 'waste_sale')),
    source_id      uuid not null,
    source_no      text not null,
    source_version integer not null default 1 check (source_version > 0),
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
);
create index bill_party_idx on public.bill (party_id, bill_date);
create index bill_source_idx on public.bill (source_id);
create trigger bill_append_only before update or delete on public.bill
    for each row execute function private.book_is_append_only();
create trigger bill_no_truncate before truncate on public.bill
    for each statement execute function private.book_is_append_only();
create trigger bill_change_id before insert on public.bill
    for each row execute function private.stamp_change_id();
create index bill_change_id_idx on public.bill (change_id);
alter table public.bill enable row level security;
revoke all on public.bill from anon, authenticated;
grant select on public.bill to authenticated;
create policy bill_read on public.bill for select to authenticated
    using ((direction = 'payable' and (select private.has_perm('finance.payables', 'view')))
        or (direction = 'receivable' and (select private.has_perm('finance.receivables', 'view'))));

create table public.bill_void (
    id             uuid primary key,
    bill_id        uuid not null unique references public.bill (id),
    void_date      date not null,
    reason         text not null check (length(btrim(reason)) > 0),
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
);
create trigger bill_void_append_only before update or delete on public.bill_void
    for each row execute function private.book_is_append_only();
create trigger bill_void_no_truncate before truncate on public.bill_void
    for each statement execute function private.book_is_append_only();
create trigger bill_void_change_id before insert on public.bill_void
    for each row execute function private.stamp_change_id();
create index bill_void_change_id_idx on public.bill_void (change_id);
alter table public.bill_void enable row level security;
revoke all on public.bill_void from anon, authenticated;
grant select on public.bill_void to authenticated;
create policy bill_void_read on public.bill_void for select to authenticated
    using (exists (select 1 from public.bill b where b.id = bill_id));

create table public.bill_allocation (
    id             uuid primary key,
    bill_id        uuid not null references public.bill (id),
    amount         numeric not null check (amount <> 0 and amount < 'Infinity' and amount > '-Infinity'),
    entry_date     date not null,
    source_type    text not null check (source_type in ('payment', 'receipt', 'sales_return', 'advance')),
    source_id      uuid not null,
    source_no      text not null,
    source_version integer not null default 1 check (source_version > 0),
    reverses_id    uuid unique references public.bill_allocation (id),
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
);
create index bill_allocation_bill_idx on public.bill_allocation (bill_id);
create index bill_allocation_source_idx on public.bill_allocation (source_id);
create trigger bill_allocation_append_only before update or delete on public.bill_allocation
    for each row execute function private.book_is_append_only();
create trigger bill_allocation_no_truncate before truncate on public.bill_allocation
    for each statement execute function private.book_is_append_only();
create trigger bill_allocation_change_id before insert on public.bill_allocation
    for each row execute function private.stamp_change_id();
create index bill_allocation_change_id_idx on public.bill_allocation (change_id);
alter table public.bill_allocation enable row level security;
revoke all on public.bill_allocation from anon, authenticated;
grant select on public.bill_allocation to authenticated;
create policy bill_allocation_read on public.bill_allocation for select to authenticated
    using (exists (select 1 from public.bill b where b.id = bill_id));

-- FIN-E5: the bill row is locked before its allocations are added up, whoever inserts.
create function private.check_allocation() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_total numeric;
    v_paid  numeric;
begin
    select total into v_total from public.bill where id = new.bill_id for update;
    select coalesce(sum(amount), 0) + new.amount into v_paid
      from public.bill_allocation where bill_id = new.bill_id;
    if v_paid < 0 or v_paid > v_total then
        raise exception 'allocation exceeds the bill balance' using errcode = '23514';
    end if;
    if new.amount > 0 and exists (select 1 from public.bill_void where bill_id = new.bill_id) then
        raise exception 'the bill is cancelled' using errcode = '23514';
    end if;
    return new;
end $$;
revoke all on function private.check_allocation() from public, anon, authenticated;
create trigger bill_allocation_check before insert on public.bill_allocation
    for each row execute function private.check_allocation();

-- Overdue depends on today, so the reader works it out from due_date and balance.
create view public.bill_status with (security_invoker = true) as
select b.id, b.direction, b.party_id, b.bill_no, b.bill_date, b.due_date, b.total, p.paid,
       case when v.bill_id is null then b.total - p.paid else 0 end as balance,
       case when v.bill_id is not null then 'Cancelled' when p.paid = 0 then 'Unpaid'
            when p.paid < b.total then 'Partly Paid' else 'Paid' end as status
from public.bill b
left join public.bill_void v on v.bill_id = b.id
cross join lateral (select coalesce(sum(a.amount), 0) as paid from public.bill_allocation a where a.bill_id = b.id) p;
revoke all on public.bill_status from anon, authenticated;
grant select on public.bill_status to authenticated;
