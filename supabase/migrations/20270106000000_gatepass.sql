-- P3-07 (BR-70, BR-72, INV-08): gatepasses and what happens to them later. No stock moves here.

create table public.gatepass (
    id             uuid primary key,
    gatepass_no    text not null,
    direction      text not null check (direction in ('inward', 'outward')),
    pass_date      date not null,
    pass_time      time,
    party_id       uuid references public.party (id),
    source_type    text,
    source_id      uuid,
    source_no      text,
    items          text,
    package_count  text,
    quantity       numeric,
    unit           text,
    vehicle_no     text,
    driver_name    text,
    driver_phone   text,
    returnable     boolean not null,
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
);
create index gatepass_source_idx on public.gatepass (source_id);
create trigger gatepass_append_only before update or delete on public.gatepass
    for each row execute function private.book_is_append_only();
create trigger gatepass_no_truncate before truncate on public.gatepass
    for each statement execute function private.book_is_append_only();
create trigger gatepass_change_id before insert on public.gatepass
    for each row execute function private.stamp_change_id();
create index gatepass_change_id_idx on public.gatepass (change_id);
alter table public.gatepass enable row level security;
revoke all on public.gatepass from anon, authenticated;
grant select on public.gatepass to authenticated;
create policy gatepass_read on public.gatepass for select to authenticated
    using ((select private.has_perm('gate.inward', 'view')) or (select private.has_perm('gate.outward', 'view')) or (select private.has_perm('gate.register', 'view')));

create table public.gatepass_event (
    id             uuid primary key,
    gatepass_id    uuid not null references public.gatepass (id),
    kind           text not null check (kind in ('returned', 'left_gate', 'voided')),
    at             timestamptz not null,
    source_id      uuid,
    reason         text,
    created_by     uuid not null,
    created_at     timestamptz not null default now(),
    change_id      bigint not null default nextval('public.change_seq')
);
create index gatepass_event_pass_idx on public.gatepass_event (gatepass_id, kind);
create trigger gatepass_event_append_only before update or delete on public.gatepass_event
    for each row execute function private.book_is_append_only();
create trigger gatepass_event_no_truncate before truncate on public.gatepass_event
    for each statement execute function private.book_is_append_only();
create trigger gatepass_event_change_id before insert on public.gatepass_event
    for each row execute function private.stamp_change_id();
create index gatepass_event_change_id_idx on public.gatepass_event (change_id);
alter table public.gatepass_event enable row level security;
revoke all on public.gatepass_event from anon, authenticated;
grant select on public.gatepass_event to authenticated;
create policy gatepass_event_read on public.gatepass_event for select to authenticated
    using ((select private.has_perm('gate.inward', 'view')) or (select private.has_perm('gate.outward', 'view')) or (select private.has_perm('gate.register', 'view')));
