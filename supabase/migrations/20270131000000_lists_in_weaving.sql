-- MS-07 (BR-88, BR-14, PRD Part 12 §8.7): Daily Production and Doffing take shifts, stop reasons and grades from
-- the Lists master instead of constants and the `shifts` setting; a list keeps at least one active item.
-- The same rules as services/ops/weaving.py and services/masters.py. No saved row changes.

-- the chosen code: an active item, or what the saved version of this entry already holds
create function private.list_code(ctx jsonb, d jsonb, k text, p_kind text, dflt text default null) returns text
language plpgsql stable set search_path = '' as $$
declare
    v_code text := coalesce(nullif(d ->> k, ''), dflt);
begin
    if not exists (select 1 from public.list_item i where i.kind = p_kind and i.code = v_code and (i.active
                   or v_code = (select o.data ->> k from public.document o where o.id = (ctx ->> 'source_id')::uuid)))
    then
        perform private.block(k, 'choose an active item of the list');
    end if;
    return v_code;
end $$;
revoke all on function private.list_code(jsonb, jsonb, text, text, text) from public, anon, authenticated;

create or replace function private.list_item_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_row jsonb := coalesce(old, '{}') || payload;
begin
    if old is null and payload ->> 'code' is distinct from payload ->> 'name' then
        return 'the code of a new list item is its name';
    end if;
    if old is not null and ((v_row ->> 'code') <> (old ->> 'code') or (v_row ->> 'kind') <> (old ->> 'kind')) then
        return 'the code and list of a saved item cannot change';
    end if;
    if old is not null and (old ->> 'active')::boolean and not (v_row ->> 'active')::boolean
       and not exists (select 1 from public.list_item i where i.kind = v_row ->> 'kind' and i.active
                       and i.id <> (payload ->> 'id')::uuid) then
        return 'the last active item of a list cannot be deactivated';
    end if;
    if exists (select 1 from public.list_item i
               where i.kind = v_row ->> 'kind' and i.id <> (payload ->> 'id')::uuid
                 and lower(v_row ->> 'name') in (lower(i.name), lower(i.code))) then
        return v_row ->> 'name' || ' already exists';
    end if;
    return null;
end $$;

create or replace function private.doc_production(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    r          record;
    v_q        public.quality;
    v_hours    numeric;
    v_weaver   text;
    v_meters   numeric := private.num(d, 'meters', null, false);
    v_per_hour numeric;
    v_stop     numeric := private.num(d, 'stop_min', 0, false);
    v_reason   text;
    v_used     numeric;
    v_bana_m   numeric;
    v_expected numeric;
    v_bana     numeric := private.num(d, 'bana_lbs', 0, false);
    v_lot      record;
    v_lot_id   uuid;
    v_entry    boolean := private.bana_waste_timing() = 'entry';
    v_who      jsonb;
    v_at_loom  jsonb;
    n          integer := 0;
begin
    r := private.running(d ->> 'loom_id', v_on);
    v_q := r.quality;
    select hours into v_hours from public.list_item
     where kind = 'shift' and code = private.list_code(ctx, d, 'shift', 'shift');
    if exists (select 1 from public.document where doc_type = 'production' and status = 'active'
               and data ->> 'loom_id' = (r.loom).id::text and doc_date = v_on and data ->> 'shift' = d ->> 'shift') then
        perform private.block('shift', 'this loom already has an entry for this date and shift');
    end if;
    v_weaver := coalesce(nullif(d ->> 'weaver_id', ''), (r.loom).default_weaver_id::text);
    perform private.need_employee(v_weaver, 'weaver_id');
    v_per_hour := (r.loom).rpm * 60 / (v_q.ppi * 39.37);
    if v_meters > round(v_per_hour * v_hours, 6) then
        perform private.block('meters', 'the loom cannot make that many meters in this shift');
    end if;
    if v_stop > v_hours * 60 then
        perform private.block('stop_min', 'is longer than the shift');
    end if;
    if v_stop > 0 then
        v_reason := private.list_code(ctx, d, 'stop_reason', 'stop_reason');
    end if;
    v_used := round(v_meters * (1 + v_q.tana_crimp_pct / 100), 6);
    v_bana_m := v_q.ppi * 39.37 * (v_q.width_in * (1 + v_q.bana_crimp_pct / 100)) / 36 / (840 * v_q.bana_count);
    v_expected := round(v_meters * v_bana_m, 6);
    if v_bana > 0 or nullif(d ->> 'bana_lot_id', '') is not null then
        select * into v_lot from private.yarn_lot where id = (d ->> 'bana_lot_id')::uuid;
        if not found or v_lot.use <> 'Bana' then
            perform private.block('bana_lot_id', 'choose a bana lot');
        end if;
        if v_lot.count::numeric <> v_q.bana_count then
            perform private.block('bana_lot_id', 'the count is not the beam''s bana count');
        end if;
        if (v_lot.owner, v_lot.owner_party_id) is distinct from (r.owner, r.owner_party_id) then
            perform private.block('bana_lot_id', 'the yarn has a different owner from the beam');
        end if;
        if v_bana > private.stock('bana_store', p_lot => v_lot.id) then
            perform private.block('bana_lbs', 'more than the lot balance');
        end if;
        v_lot_id := v_lot.id;
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    if v_bana > 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'production', 'bana_store', -v_bana, 'lbs', v_who,
            jsonb_build_object('lot_id', v_lot_id));
        v_at_loom := jsonb_build_object('lot_id', v_lot_id, 'beam_id', r.beam_id, 'loom_id', (r.loom).id);
        n := n + 1;
        perform private.movement(ctx, n, 'production', 'on_loom_bana', v_bana, 'lbs', v_who, v_at_loom);
    end if;
    if v_used > 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'production', 'on_loom', -v_used, 'm', v_who,
            jsonb_build_object('beam_id', r.beam_id, 'loom_id', (r.loom).id));
    end if;
    if v_entry and v_lot_id is not null and v_bana > v_expected then
        n := n + 1;
        perform private.movement(ctx, n, 'production', 'on_loom_bana', v_expected - v_bana, 'lbs', v_who, v_at_loom);
        perform private.post_bana_waste(ctx, n, 'production',
            jsonb_build_array(jsonb_build_object('lot', v_lot_id, 'lbs', v_bana - v_expected)), v_who);
    end if;
    return private.result(d || jsonb_build_object('hours', private.txt(v_hours), 'load_id', r.load_id,
            'beam_id', r.beam_id, 'quality_id', v_q.id, 'weaver_id', v_weaver, 'meters', private.txt(v_meters),
            'bana_lot_id', v_lot_id, 'bana_lbs', private.txt(v_bana), 'bana_expected', private.txt(v_expected),
            'bana_held', true,
            'stop_min', private.txt(v_stop), 'stop_reason', v_reason,
            'max_meters', private.txt(v_per_hour * v_hours),
            'efficiency', private.txt(v_meters / (v_per_hour * v_hours) * 100),
            'running_efficiency', case when v_stop < v_hours * 60
                then private.txt(v_meters / ((r.loom).rpm * (v_hours * 60 - v_stop) / (v_q.ppi * 39.37)) * 100) end,
            'picks', private.txt(v_meters * case when private.setting('pick_rate_unit') = 'yard' then 1.0936 else 1 end
                                 * v_q.ppi),
            'tana_used', private.txt(v_used),
            'waste_rows', case when v_entry then jsonb_build_array(ctx ->> 'source_id') else '[]' end),
        null, array['load:' || r.load_id, 'lot:' || v_lot_id], array['prod:' || (ctx ->> 'source_id')]);
end $$;

create or replace function private.doc_doffing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on     date := (ctx ->> 'date')::date;
    r        record;
    v_q      public.quality;
    v_meters numeric := private.num(d, 'meters', null, true);
    v_grade  text := private.list_code(ctx, d, 'grade', 'grade', 'A');
    v_weight numeric := private.num(d, 'weight_kg', 0, false);
    v_last   date;
    v_lots   jsonb;
    v_due    jsonb := '{"rows": [], "lots": []}';
    v_who    jsonb;
    v_uses   text[];
    v_row    jsonb;
    v_take   numeric;
    n        integer := 1;
begin
    r := private.running(d ->> 'loom_id', v_on);
    v_q := r.quality;
    select max(doc_date) into v_last from public.document
     where doc_type = 'doffing' and status = 'active' and data ->> 'load_id' = r.load_id::text and doc_date <= v_on;
    select coalesce(jsonb_agg(lot order by lot collate "C"), '[]') into v_lots from (
        select distinct data ->> 'bana_lot_id' as lot from public.document
         where doc_type = 'production' and status = 'active' and data ->> 'load_id' = r.load_id::text
           and data ->> 'bana_lot_id' is not null and doc_date <= v_on and (v_last is null or doc_date >= v_last)) x;
    if private.bana_waste_timing() = 'doffing' then
        v_due := private.bana_waste_due(r.load_id);
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    perform private.movement(ctx, 1, 'doffing', 'grey_cloth', v_meters, 'm', v_who,
        jsonb_build_object('than_id', ctx ->> 'source_id', 'quality_id', v_q.id, 'grade', v_grade));
    for v_row in select value from jsonb_array_elements(private.bana_on_loom(r.beam_id)) loop
        v_take := least((v_row ->> 'lbs')::numeric,
            coalesce((v_due -> 'held' ->> (v_row ->> 'lot'))::numeric, 0),
            coalesce((select (l ->> 'lbs')::numeric from jsonb_array_elements(v_due -> 'lots') l
                      where l ->> 'lot' = v_row ->> 'lot'), 0));
        if v_take > 0 then
            n := n + 1;
            perform private.movement(ctx, n, 'doffing', 'on_loom_bana', -v_take, 'lbs', v_who,
                jsonb_build_object('lot_id', v_row ->> 'lot', 'beam_id', r.beam_id, 'loom_id', v_row ->> 'loom'));
        end if;
    end loop;
    perform private.post_bana_waste(ctx, n, 'doffing', v_due -> 'lots', v_who);
    select array['load:' || r.load_id] || coalesce(array_agg('prod:' || value), '{}') into v_uses
      from jsonb_array_elements_text(v_due -> 'rows');
    return private.result(d || jsonb_build_object('load_id', r.load_id, 'beam_id', r.beam_id, 'quality_id', v_q.id,
            'owner', r.owner, 'owner_party_id', r.owner_party_id, 'tana_lot_id', r.lot_id, 'bana_lot_ids', v_lots,
            'meters', private.txt(v_meters), 'grade', v_grade, 'weight_kg', private.txt(v_weight), 'cost', null,
            'measured_gsm', case when v_weight > 0
                then private.txt(v_weight * 1000 / (v_meters * v_q.width_in * 0.0254)) end,
            'waste_rows', v_due -> 'rows'),
        null, v_uses, array['than:' || (ctx ->> 'source_id')]);
end $$;
