-- MS-05 (BR-84, PRD Part 12 §8.3): a loom records Double beam? and Weavers by shift.
-- weavers is {"<shift code>": ["<employee id>", ...]}. null = saved before this: default_weaver_id (kept, no longer
-- written by the app) stands for the first shift.
alter table public.loom
    add column double_beam boolean not null default false,
    add column weavers jsonb;

insert into public.field_def (key, required, has_default, flag, system) values
    ('loom.double_beam', false, false, null, false),
    ('loom.double_beam_text', false, false, null, false),
    ('loom.weavers', false, false, null, false),
    ('loom.weaver_names', false, false, null, false);

create function private.loom_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_shift record;
begin
    if coalesce(jsonb_typeof(payload -> 'weavers'), 'null') = 'null' then
        return null;
    end if;
    if jsonb_typeof(payload -> 'weavers') <> 'object' then
        return 'weavers must be listed by shift';
    end if;
    for v_shift in select * from jsonb_each(payload -> 'weavers') loop
        if not exists (select 1 from public.list_item i where i.kind = 'shift' and i.code = v_shift.key) then
            return 'weavers: no such shift';
        end if;
        if jsonb_typeof(v_shift.value) <> 'array' then
            return 'weavers must be a list for each shift';
        end if;
        if exists (select 1 from jsonb_array_elements_text(v_shift.value) w
                   where not exists (select 1 from public.employee e where e.id::text = w)) then
            return 'weavers: weaver not found';
        end if;
    end loop;
    return null;
end $$;

-- who is put on a production row of this shift unless someone else is chosen (as masters.weaver_for in the app)
create function private.loom_weaver(p_loom public.loom, p_shift text) returns text
language sql stable security definer set search_path = '' as $$
    select case
        when p_loom.weavers is not null then p_loom.weavers -> p_shift ->> 0
        when p_shift = (select code from public.list_item where kind = 'shift' and active order by sort_no, name limit 1)
            then p_loom.default_weaver_id::text
    end
$$;

revoke all on function private.loom_before(jsonb, jsonb), private.loom_weaver(public.loom, text)
    from public, anon, authenticated;

create or replace function public.sf_upsert_loom(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('loom', 'masters.looms', array['loom_no', 'loom_type', 'width_in', 'double_beam',
        'rpm', 'hall', 'default_weaver_id', 'weavers', 'efficiency_target', 'active'], null, 'loom_before', null,
        payload)
$$;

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
    v_weaver := coalesce(nullif(d ->> 'weaver_id', ''), private.loom_weaver(r.loom, d ->> 'shift'));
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
