-- Client feedback, 30 Dec 2026: Yarn Types come from the Lists master (they were fixed in four places), and each
-- one says whether a Bora Entry line of that type needs a typed Lot Number.
alter table public.list_item add column lot_no_required boolean not null default false;
alter table public.list_item add constraint list_item_lot_no_required_check
    check (not lot_no_required or kind = 'yarn_type');

insert into public.field_def (key, required, has_default, flag, system) values
    ('list_item.lot_no_required', false, false, null, false);

create or replace function public.sf_upsert_list_item(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('list_item', 'masters.lists', array['kind', 'code', 'name', 'hours', 'sale_rate_pct',
        'disposal_action', 'lot_no_required', 'active'], null, 'list_item_before', null, payload)
$$;

-- a quality takes any item of the list; only a changed value is checked, so saved rows stay valid
alter table public.quality drop constraint quality_tana_yarn_type_check;
alter table public.quality drop constraint quality_bana_yarn_type_check;

create function private.quality_yarn_types() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_type text;
begin
    foreach v_type in array array[
        case when tg_op = 'INSERT' or new.tana_yarn_type is distinct from old.tana_yarn_type then new.tana_yarn_type end,
        case when tg_op = 'INSERT' or new.bana_yarn_type is distinct from old.bana_yarn_type then new.bana_yarn_type end]
    loop
        if v_type is not null and not exists (select 1 from public.list_item
                                              where kind = 'yarn_type' and lower(code) = lower(v_type)) then
            raise exception using errcode = 'check_violation', message = v_type || ' is not in the Yarn Type list';
        end if;
    end loop;
    return new;
end $$;
create trigger quality_yarn_types before insert or update on public.quality
    for each row execute function private.quality_yarn_types();

-- one Bora Entry line: the type is in the list (active or not: it may have been entered offline before it was
-- switched off), and where the type needs a Lot Number the person typed one. "Typed" must be said: an app from before
-- this rule assigns a number by itself and says nothing, so it cannot save such a line (the minimum version for it).
create function private.check_bora_yarn(line jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_needed boolean;
begin
    select bool_or(i.lot_no_required) into v_needed from public.list_item i
    where i.kind = 'yarn_type' and lower(i.code) = lower(line ->> 'yarn_type');
    if v_needed is null then
        perform private.block('yarn_type', 'choose from the Yarn Type list');
    elsif v_needed and (btrim(coalesce(line ->> 'lot_no', '')) = '' or line ->> 'lot_no_auto' = 'true') then
        perform private.block('lot_no', 'Lot Number is required for the selected Yarn Type.');
    elsif v_needed and line ->> 'lot_no_auto' is distinct from 'false' then
        perform private.block('lot_no', 'Lot Number is required for the selected Yarn Type. Update StockFlow on this '
                              || 'PC, then enter it again.');
    end if;
end $$;
revoke all on function private.quality_yarn_types(), private.check_bora_yarn(jsonb) from public, anon, authenticated;

do $$
declare
    v_def text := pg_get_functiondef('private.doc_bora_entry(jsonb, jsonb)'::regprocedure);
    v_pair text[];
begin
    foreach v_pair slice 1 in array array[
        ['v_lot_no := btrim(', 'perform private.check_bora_yarn(v_line);
        v_lot_no := btrim('],
        ['v_lines := v_lines || jsonb_build_object(', 'v_lines := v_lines || (jsonb_build_object('],
        ['private.one_of(v_line, ''yarn_type'', array[''Cotton'', ''PC'', ''Polyester'', ''Other''])',
         'v_line ->> ''yarn_type'''],
        ['''amount'', private.txt(v_amount));',
         '''amount'', private.txt(v_amount))
            || case when v_line ? ''lot_no_auto''
                    then jsonb_build_object(''lot_no_auto'', v_line -> ''lot_no_auto'') else ''{}''::jsonb end);']]
    loop
        if position(v_pair[1] in v_def) = 0 then
            raise exception 'doc_bora_entry no longer holds: %', v_pair[1];
        end if;
        v_def := replace(v_def, v_pair[1], v_pair[2]);
    end loop;
    execute v_def;
end $$;
