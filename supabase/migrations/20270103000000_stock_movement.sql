-- P3-03 (PRD Part 3 §3.4, Part 6 §3.7, INV-01 to INV-04, INV-E3): every change of stock.
-- Append-only. Rows are written only by server posting functions (P3-08); clients may only read.
-- Lots, beams, thans, qualities and looms get their foreign keys in the migrations that create them.

create table public.stock_movement (
    id              uuid primary key,
    move_date       date not null,
    place           text not null,
    lot_id          uuid,
    beam_id         uuid,
    than_id         uuid,
    quality_id      uuid,
    grade           text,
    loom_id         uuid,
    sizing_party_id uuid references public.party (id),
    sizing_input_id uuid,
    waste_source    text check (waste_source in ('sizing', 'bana', 'beam_ends')),
    owner           text not null check (owner in ('own', 'client')),
    owner_party_id  uuid references public.party (id),
    quantity        numeric not null check (quantity <> 0 and quantity < 'Infinity' and quantity > '-Infinity'),
    unit            text not null,
    source_type     text not null check (source_type in ('bora', 'sizing_in', 'sizing_out', 'beam_load',
                        'beam_finished', 'production', 'doffing', 'sale', 'return', 'delivery', 'waste_sale',
                        'adjustment')),
    source_id       uuid not null,
    source_no       text not null,
    source_version  integer not null default 1 check (source_version > 0),
    reverses_id     uuid unique references public.stock_movement (id),
    created_by      uuid not null,
    created_at      timestamptz not null default now(),
    change_id       bigint not null default nextval('public.change_seq'),
    check ((owner = 'client') = (owner_party_id is not null)),
    check (case place
        when 'tana_store' then unit = 'lbs' and lot_id is not null
        when 'bana_store' then unit = 'lbs' and lot_id is not null
        when 'at_sizing' then unit = 'lbs' and lot_id is not null and sizing_party_id is not null
                              and sizing_input_id is not null
        when 'beams_ready' then unit in ('beam', 'm') and beam_id is not null
        when 'on_loom' then unit = 'm' and beam_id is not null and loom_id is not null
        when 'grey_cloth' then unit = 'm' and than_id is not null and quality_id is not null and grade is not null
        when 'waste' then unit = 'lbs' and waste_source is not null
        else false end)
);
create index stock_movement_lot_idx on public.stock_movement (lot_id, place);
create index stock_movement_beam_idx on public.stock_movement (beam_id, place);
create index stock_movement_than_idx on public.stock_movement (than_id);
create index stock_movement_source_idx on public.stock_movement (source_id);
create index stock_movement_date_idx on public.stock_movement (move_date);
create index stock_movement_change_id_idx on public.stock_movement (change_id);

create function private.stock_movement_is_append_only() returns trigger
language plpgsql set search_path = '' as $$
begin
    raise exception 'stock movements are append-only' using errcode = '23001';
end $$;
revoke all on function private.stock_movement_is_append_only() from public, anon, authenticated;
create trigger stock_movement_append_only before update or delete on public.stock_movement
    for each row execute function private.stock_movement_is_append_only();
create trigger stock_movement_no_truncate before truncate on public.stock_movement
    for each statement execute function private.stock_movement_is_append_only();
create trigger stock_movement_change_id before insert on public.stock_movement
    for each row execute function private.stamp_change_id();

alter table public.stock_movement enable row level security;
create policy stock_movement_read on public.stock_movement for select to authenticated
    using ((select private.has_perm('inventory.movement_history', 'view')));
revoke all on public.stock_movement from anon, authenticated;
grant select on public.stock_movement to authenticated;
