-- P3-04, P3-05 (BR-03, BR-04, BR-87, FIN-E2): party ledger, cash and bank accounts and lines.
-- Lines are append-only and written only by server functions.

create function private.book_is_append_only() returns trigger
language plpgsql set search_path = '' as $$
begin
    raise exception '% is append-only', tg_table_name using errcode = '23001';
end $$;
revoke all on function private.book_is_append_only() from public, anon, authenticated;

create table public.ledger_line (
    id             uuid primary key,
    entry_date     date not null,
    party_id       uuid not null references public.party (id),
    debit          numeric not null check (debit >= 0 and debit < 'Infinity'),
    credit         numeric not null check (credit >= 0 and credit < 'Infinity'),
    source_type    text not null check (source_type in ('bora', 'sizing_bill', 'purchase_bill', 'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return', 'cheque_bounce', 'manual', 'opening')),
    source_id      uuid not null,
    source_no      text not null,
    source_version integer not null default 1 check (source_version > 0),
    reverses_id    uuid unique references public.ledger_line (id),
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
,
    check ((debit > 0) <> (credit > 0))
);
create index ledger_line_party_idx on public.ledger_line (party_id, entry_date);
create index ledger_line_source_idx on public.ledger_line (source_id);
create trigger ledger_line_append_only before update or delete on public.ledger_line
    for each row execute function private.book_is_append_only();
create trigger ledger_line_no_truncate before truncate on public.ledger_line
    for each statement execute function private.book_is_append_only();
create trigger ledger_line_change_id before insert on public.ledger_line
    for each row execute function private.stamp_change_id();
create index ledger_line_change_id_idx on public.ledger_line (change_id);
alter table public.ledger_line enable row level security;
revoke all on public.ledger_line from anon, authenticated;
grant select on public.ledger_line to authenticated;
create policy ledger_line_read on public.ledger_line for select to authenticated
    using ((select private.has_perm('finance.party_ledger', 'view')));

create table public.account (
    id              uuid primary key,
    name            text not null check (length(btrim(name)) > 0),
    type            text not null check (type in ('Cash', 'Bank', 'Mobile wallet')),
    opening_balance numeric not null check (opening_balance > '-Infinity' and opening_balance < 'Infinity'),
    opening_date    date not null,
    active          boolean not null default true,
    version         integer not null default 1,
    change_id       bigint not null default nextval('public.change_seq')
);
create trigger account_change_id before insert or update on public.account
    for each row execute function private.stamp_change_id();
create index account_change_id_idx on public.account (change_id);
alter table public.account enable row level security;
revoke all on public.account from anon, authenticated;
grant select on public.account to authenticated;
create policy account_read on public.account for select to authenticated
    using ((select private.has_perm('masters.accounts', 'view')) or (select private.has_perm('finance.cash_bank_book', 'view')));

create table public.cash_line (
    id             uuid primary key,
    entry_date     date not null,
    account_id     uuid not null references public.account (id),
    money_in       numeric not null check (money_in >= 0 and money_in < 'Infinity'),
    money_out      numeric not null check (money_out >= 0 and money_out < 'Infinity'),
    party_id       uuid references public.party (id),
    source_type    text not null check (source_type in ('payment', 'receipt', 'expense', 'salary', 'wages', 'advance', 'transfer', 'cheque_cleared')),
    source_id      uuid not null,
    source_no      text not null,
    source_version integer not null default 1 check (source_version > 0),
    reverses_id    uuid unique references public.cash_line (id),
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
,
    check ((money_in > 0) <> (money_out > 0))
);
create index cash_line_account_idx on public.cash_line (account_id, entry_date);
create index cash_line_source_idx on public.cash_line (source_id);
create trigger cash_line_append_only before update or delete on public.cash_line
    for each row execute function private.book_is_append_only();
create trigger cash_line_no_truncate before truncate on public.cash_line
    for each statement execute function private.book_is_append_only();
create trigger cash_line_change_id before insert on public.cash_line
    for each row execute function private.stamp_change_id();
create index cash_line_change_id_idx on public.cash_line (change_id);
alter table public.cash_line enable row level security;
revoke all on public.cash_line from anon, authenticated;
grant select on public.cash_line to authenticated;
create policy cash_line_read on public.cash_line for select to authenticated
    using ((select private.has_perm('finance.cash_bank_book', 'view')));
