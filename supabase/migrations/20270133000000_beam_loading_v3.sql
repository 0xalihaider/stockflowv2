-- P6R-13 (PRD Part 6 §2.6, BR-25): weavers by shift recorded on the beam load; a loom takes one beam, a
-- double-beam loom two. With two, Daily Production and Doffing say which beam.
insert into public.field_def (key, required, has_default, flag, system) values
    ('beam_loading.weavers', false, false, null, false),
    ('production.beam_id', false, false, null, false),
    ('doffing.beam_id', false, false, null, false);

drop function private.running(text, date);
create function private.running(p_loom text, p_on date, p_beam text, out loom public.loom, out load_id uuid,
                                out beam_id uuid, out owner text, out owner_party_id uuid, out lot_id uuid,
                                out quality public.quality)
language plpgsql stable set search_path = '' as $$
declare
    v_load    record;
    v_beam    record;
    v_weavers jsonb;
begin
    loom := private.need_loom(p_loom);
    select * into v_load from private.beam_load l
     where l.loom_id = (loom).id and not l.finished and l.beam_id::text = p_beam;
    if not found then
        if (select count(*) from private.beam_load l where l.loom_id = (loom).id and not l.finished) > 1 then
            raise exception 'beam_id: this loom has two beams; choose one';
        end if;
        select * into v_load from private.beam_load l where l.loom_id = (loom).id and not l.finished;
        if not found then
            raise exception 'loom_id: there is no beam on this loom';
        end if;
    end if;
    if p_on < v_load.doc_date then
        raise exception 'date: is before the beam was loaded';
    end if;
    select data -> 'weavers' into v_weavers from public.document where id = v_load.id;
    if v_weavers <> '{}' then   -- the load's weavers, if it records any, stand for the loom's (private.loom_weaver)
        loom.weavers := v_weavers;
    end if;
    select * into v_beam from private.beam b where b.id = v_load.beam_id;
    load_id := v_load.id;
    beam_id := v_beam.id;
    owner := v_beam.owner;
    owner_party_id := v_beam.owner_party_id;
    lot_id := v_beam.lot_id;
    quality := private.need_quality(v_beam.quality_id::text);
end $$;
revoke all on function private.running(text, date, text) from public, anon, authenticated;

create or replace function private.doc_beam_loading(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_loom public.loom;
    v_beam record;
    v_who  jsonb;
    v_bad  text;
begin
    v_loom := private.need_loom(d ->> 'loom_id');
    if (select count(*) from private.beam_load where loom_id = v_loom.id and not finished)
       >= (case when v_loom.double_beam then 2 else 1 end) then
        perform private.block('loom_id', case when v_loom.double_beam then 'this loom already has two beams'
                                              else 'this loom already has a beam' end);
    end if;
    select * into v_beam from private.beam where id = (d ->> 'beam_id')::uuid;
    if not found or v_beam.status <> 'Ready' then
        perform private.block('beam_id', 'the beam is not ready');
    end if;
    perform private.need_employee(d ->> 'fitter_id', 'fitter_id');
    v_bad := private.loom_before(d, null);   -- the same checks as the loom's weavers by shift
    if v_bad is not null then
        perform private.block('weavers', v_bad);
    end if;
    v_who := private.owner_of(v_beam.owner, v_beam.owner_party_id);
    perform private.movement(ctx, 1, 'beam_load', 'beams_ready', -1, 'beam', v_who,
        jsonb_build_object('beam_id', v_beam.id));
    perform private.movement(ctx, 2, 'beam_load', 'on_loom', v_beam.length, 'm', v_who,
        jsonb_build_object('beam_id', v_beam.id, 'loom_id', v_loom.id));
    return private.result(d, null, array['beam:' || v_beam.id], array['load:' || (ctx ->> 'source_id')]);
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
    r := private.running(d ->> 'loom_id', v_on, d ->> 'beam_id');
    v_q := r.quality;
    select hours into v_hours from public.list_item
     where kind = 'shift' and code = private.list_code(ctx, d, 'shift', 'shift');
    if exists (select 1 from public.document where doc_type = 'production' and status = 'active'
               and data ->> 'loom_id' = (r.loom).id::text and doc_date = v_on and data ->> 'shift' = d ->> 'shift'
               and (not (r.loom).double_beam or data ->> 'beam_id' = r.beam_id::text)) then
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
    r := private.running(d ->> 'loom_id', v_on, d ->> 'beam_id');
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
