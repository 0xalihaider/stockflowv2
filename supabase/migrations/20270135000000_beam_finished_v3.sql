-- P6R-16 (PRD Part 6 §2.6; BR-26, INV-12, INV-R3, INV-R4, INV-R6, CC-10, CC-11): Beam Finished v3. The beam end
-- (F-50) goes to Waste or to a reusable BE-yarn lot in the Tana store; bana wastage is judged per beam on doffed
-- meters (F-18); woven cloth that is not doffed blocks it.
-- Keep in step with BeamFinish and Doffing (services/ops/weaving.py).
insert into public.field_def (key, required, has_default, flag, system) values
    ('beam_finish.beam_end', false, false, null, false),
    ('beam_finish.last_than_crosses', false, false, null, false);

insert into public.app_setting (key, value) values
    ('reused_yarn_cost', '"source_lot"');
alter function private.setting_ok(text, jsonb) rename to setting_ok_p6r15;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'reused_yarn_cost' then
        return v in ('"source_lot"'::jsonb, '"zero"'::jsonb);
    end if;
    return private.setting_ok_p6r15(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

-- a BE-yarn lot is a line of its Beam Finished document
create or replace view private.yarn_lot as
select (l.value ->> 'id')::uuid as id, l.value ->> 'lot_no' as lot_no, l.value ->> 'use' as use,
       l.value ->> 'count' as count, (l.value ->> 'lbs_per_bag')::numeric as lbs_per_bag,
       d.data ->> 'owner' as owner, (d.data ->> 'owner_party_id')::uuid as owner_party_id,
       d.data ->> 'order_id' as order_id,
       l.value ->> 'yarn_type' as yarn_type
from public.document d, jsonb_array_elements(d.data -> 'lines') l
where d.doc_type in ('bora_entry', 'beam_finish') and d.status = 'active';

create or replace function private.doc_doffing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    v_self     uuid := (ctx ->> 'source_id')::uuid;
    r          record;
    v_q        public.quality;
    v_load     record;
    v_prev     record;
    v_old_beam record;
    v_saved    jsonb;
    v_part     record;
    v_meters   numeric := private.num(d, 'meters', null, true);
    v_grade    text := private.list_code(ctx, d, 'grade', 'grade', 'A');
    v_check    boolean := private.feature_on('than_weight_check');
    v_weight   numeric;
    v_crimp    numeric;
    v_before   numeric;
    v_prev_id  uuid;
    v_parts    jsonb := '[]';
    v_beams    jsonb := '[]';
    v_row      jsonb;
    v_meters_i numeric;
    v_doffed   numeric;
    v_covered  numeric;
    v_left     numeric;
    v_used     numeric;
    v_posted   numeric;
    v_logged   numeric;
    v_returned numeric := 0;
    v_finish   record;
    v_last     date;
    v_lots     jsonb;
    v_due      jsonb := '{"rows": [], "lots": []}';
    v_taken    jsonb := '[]';
    v_wanted   numeric;
    v_take     numeric;
    v_who      jsonb;
    v_uses     text[];
    n          integer := 1;
begin
    r := private.running(d ->> 'loom_id', v_on, d ->> 'beam_id');
    v_q := r.quality;
    v_crimp := v_q.tana_crimp_pct / 100;
    select data into v_saved from public.document where id = v_self;
    select * into v_load from private.beam_load where id = r.load_id;

    if nullif(d ->> 'prev_beam_id', '') is not null then
        select * into v_prev from (
            select l.id, l.beam_id, f.doc_date as finished_on, max(f.doc_date) over () as latest
              from private.beam_load l
              join public.document f on f.doc_type = 'beam_finish' and f.status = 'active'
                   and f.data ->> 'load_id' = l.id::text
             where l.loom_id = v_load.loom_id and f.doc_date <= v_load.doc_date) x
         where x.finished_on = x.latest and x.beam_id::text = d ->> 'prev_beam_id';
        if not found then
            perform private.block('prev_beam_id', 'is not the beam this loom ran just before');
        end if;
        select * into v_old_beam from private.beam where id = v_prev.beam_id;
        if (v_old_beam.quality_id, v_old_beam.owner, v_old_beam.owner_party_id, private.beam_order(v_old_beam.id))
           is distinct from (v_q.id, r.owner, r.owner_party_id, private.beam_order(r.beam_id)) then
            perform private.block('prev_beam_id', 'has a different quality, owner or order');
        end if;
        if v_saved ->> 'prev_beam_id' is distinct from v_old_beam.id::text and exists (
            select 1 from public.document where doc_type = 'doffing' and status = 'active' and id <> v_self
            and data ->> 'load_id' = r.load_id::text) then
            perform private.block('prev_beam_id', 'the new beam already has a than, so this one does not cross');
        end if;
        v_before := private.num(d, 'prev_meters', null, true);
        if v_before >= v_meters then
            perform private.block('prev_meters', 'must be less than the than''s meters');
        end if;
        v_prev_id := v_prev.id;
        v_parts := jsonb_build_array(jsonb_build_object('load', v_prev.id, 'beam', v_old_beam.id, 'meters', v_before));
    end if;
    v_parts := v_parts || jsonb_build_object('load', r.load_id, 'beam', r.beam_id,
        'meters', v_meters - coalesce(v_before, 0));

    v_who := private.owner_of(r.owner, r.owner_party_id);
    perform private.movement(ctx, 1, 'doffing', 'grey_cloth', v_meters, 'm', v_who,
        jsonb_build_object('than_id', ctx ->> 'source_id', 'quality_id', v_q.id, 'grade', v_grade));

    for v_row in select value from jsonb_array_elements(v_parts) loop
        v_meters_i := (v_row ->> 'meters')::numeric;
        select * into v_part from private.beam where id = (v_row ->> 'beam')::uuid;
        -- what the other thans woven on this load took
        select coalesce(sum((p.value ->> 'meters')::numeric), 0),
               coalesce(sum(greatest(coalesce((p.value ->> 'tana_used')::numeric,
                   round((p.value ->> 'meters')::numeric * (1 + v_crimp), 6))
                   - coalesce((p.value ->> 'tana_posted')::numeric, 0), 0)), 0)
          into v_doffed, v_covered
          from public.document t
         cross join jsonb_array_elements(coalesce(t.data -> 'beams', jsonb_build_array(t.data))) p
         where t.doc_type = 'doffing' and t.status = 'active' and t.id <> v_self
           and p.value ->> 'load_id' = v_row ->> 'load';
        v_left := round(v_part.length / (1 + v_crimp) - v_doffed, 6);
        if v_meters_i > v_left * (1 + private.setting('doffing_over_length_pct')::numeric / 100)
           and private.current_app_role() <> 'owner' then
            perform private.block('meters', 'more than the cloth left on the beam: only the Owner can confirm it');
        end if;
        v_used := round(v_meters_i * (1 + v_crimp), 6);
        v_posted := 0;
        if not private.feature_on('daily_production') or v_row ->> 'load' = v_prev_id::text then
            select coalesce(sum((data ->> 'tana_used')::numeric), 0) into v_logged from public.document
             where doc_type = 'production' and status = 'active' and data ->> 'load_id' = v_row ->> 'load';
            v_posted := greatest(v_used - greatest(v_logged - v_covered, 0), 0);
        end if;
        if v_posted > 0 and v_row ->> 'load' = v_prev_id::text then  -- Beam Finished counted it as the beam end
            select id, data into v_finish from public.document where doc_type = 'beam_finish' and status = 'active'
               and data ->> 'load_id' = v_row ->> 'load';
            v_posted := least(v_posted, (v_finish.data ->> 'meters_left')::numeric);
            v_returned := round(v_posted * v_part.yarn_lbs / v_part.length, 6);
            if jsonb_array_length(coalesce(v_finish.data -> 'lines', '[]')) > 0 then
                v_returned := least(v_returned, greatest(private.stock('tana_store', p_lot => v_finish.id), 0));
                if v_returned <> 0 then
                    n := n + 1;
                    perform private.movement(ctx, n, 'doffing', 'tana_store', -v_returned, 'lbs', v_who,
                        jsonb_build_object('lot_id', v_finish.id));
                end if;
            else
                v_returned := least(v_returned, greatest(coalesce((select sum(quantity) from public.stock_movement
                    where place = 'waste' and waste_source = 'beam_ends'), 0), 0));
                if v_returned <> 0 then
                    n := n + 1;
                    perform private.movement(ctx, n, 'doffing', 'waste', -v_returned, 'lbs', v_who,
                        jsonb_build_object('beam_id', v_part.id, 'waste_source', 'beam_ends'));
                end if;
            end if;
        elsif v_posted > 0 then
            n := n + 1;
            perform private.movement(ctx, n, 'doffing', 'on_loom', -v_posted, 'm', v_who,
                jsonb_build_object('beam_id', r.beam_id, 'loom_id', (r.loom).id));
        end if;
        v_beams := v_beams || jsonb_build_object('load_id', v_row ->> 'load', 'beam_id', v_row ->> 'beam',
            'meters', private.txt(v_meters_i), 'tana_used', private.txt(v_used), 'tana_posted', private.txt(v_posted));
    end loop;

    select max(doc_date) into v_last from public.document
     where doc_type = 'doffing' and status = 'active' and id <> v_self and data ->> 'load_id' = r.load_id::text
       and doc_date <= v_on;
    select coalesce(jsonb_agg(lot order by lot collate "C"), '[]') into v_lots from (
        select distinct data ->> 'bana_lot_id' as lot from public.document
         where doc_type = 'production' and status = 'active'
           and data ->> 'load_id' in (r.load_id::text, v_prev_id::text)
           and data ->> 'bana_lot_id' is not null and doc_date <= v_on and (v_last is null or doc_date >= v_last)) x;

    if private.bana_waste_timing() = 'doffing' then
        v_due := private.bana_waste_due(r.load_id);
        for v_row in select value from jsonb_array_elements(private.bana_on_loom(r.beam_id)) loop
            v_take := least((v_row ->> 'lbs')::numeric,
                coalesce((v_due -> 'held' ->> (v_row ->> 'lot'))::numeric, 0),
                coalesce((select (l ->> 'lbs')::numeric from jsonb_array_elements(v_due -> 'lots') l
                          where l ->> 'lot' = v_row ->> 'lot'), 0));
            if v_take > 0 then
                v_taken := v_taken || jsonb_build_object('lot', v_row ->> 'lot', 'loom', v_row ->> 'loom',
                    'lbs', v_take);
            end if;
        end loop;
    end if;
    -- the bana of this than's cloth is no longer on the loom (BR-28); a finished beam's was cleared with it
    v_wanted := round((v_meters - coalesce(v_before, 0))
        * (v_q.ppi * 39.37 * (v_q.width_in * (1 + v_q.bana_crimp_pct / 100)) / 36 / (840 * v_q.bana_count)), 6);
    for v_row in select value from jsonb_array_elements(private.bana_on_loom(r.beam_id)) loop
        v_take := least((v_row ->> 'lbs')::numeric
            - coalesce((select sum((x ->> 'lbs')::numeric) from jsonb_array_elements(v_taken) x
                        where x ->> 'lot' = v_row ->> 'lot' and x ->> 'loom' = v_row ->> 'loom'), 0), v_wanted);
        if v_take > 0 then
            v_taken := v_taken || jsonb_build_object('lot', v_row ->> 'lot', 'loom', v_row ->> 'loom', 'lbs', v_take);
            v_wanted := v_wanted - v_take;
        end if;
    end loop;
    for v_row in select value from jsonb_array_elements(v_taken) loop
        n := n + 1;
        perform private.movement(ctx, n, 'doffing', 'on_loom_bana', -(v_row ->> 'lbs')::numeric, 'lbs', v_who,
            jsonb_build_object('lot_id', v_row ->> 'lot', 'beam_id', r.beam_id, 'loom_id', v_row ->> 'loom'));
    end loop;
    perform private.post_bana_waste(ctx, n, 'doffing', v_due -> 'lots', v_who);

    select array['load:' || r.load_id] || coalesce(array_agg('prod:' || value), '{}') into v_uses
      from jsonb_array_elements_text(v_due -> 'rows');
    if v_prev_id is not null then
        v_uses := v_uses || array['load:' || v_prev_id, 'finish:' || v_prev_id];
    end if;
    v_weight := private.num(case when v_check then d else coalesce(v_saved, '{}') end, 'weight_kg', 0, false);
    return private.result(d || jsonb_build_object('load_id', r.load_id, 'beam_id', r.beam_id,
            'prev_load_id', v_prev_id, 'prev_beam_id', case when v_prev_id is not null then v_parts -> 0 ->> 'beam' end,
            'prev_meters', private.txt(v_before), 'beams', v_beams, 'quality_id', v_q.id,
            'owner', r.owner, 'owner_party_id', r.owner_party_id, 'tana_lot_id', r.lot_id, 'bana_lot_ids', v_lots,
            'meters', private.txt(v_meters), 'grade', v_grade, 'weight_kg', private.txt(v_weight), 'cost', null,
            'measured_gsm', case when v_weight > 0
                then private.txt(v_weight * 1000 / (v_meters * v_q.width_in * 0.0254)) end,
            'waste_rows', v_due -> 'rows'),
        null, v_uses, array['than:' || (ctx ->> 'source_id')]);
end $$;

create or replace function private.doc_beam_finish(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_load    record;
    v_beam    record;
    v_q       public.quality;
    v_end     text := coalesce(nullif(d ->> 'beam_end', ''), 'waste');
    v_crosses boolean := coalesce((d ->> 'last_than_crosses')::boolean, false);
    v_crimp   numeric;
    v_doffed  numeric;
    v_logged  numeric;
    v_undoffed numeric;
    v_cloth   numeric;
    v_left    numeric;
    v_end_m   numeric;
    v_end_lbs numeric;
    v_per_m   numeric;
    v_lot     record;
    v_cost    numeric;
    v_lot_no  text;
    v_count   text;
    v_name    text;
    i         integer := 1;
    v_lines   jsonb := '[]';
    v_due     jsonb;
    v_old     jsonb;
    v_issued  numeric;
    v_held    boolean;
    v_spare   numeric;
    v_take    numeric;
    v_wasted  numeric := 0;
    v_waste   jsonb := '[]';
    v_who     jsonb;
    n         integer := 0;
    v_on_loom jsonb;
    v_row     jsonb;
    v_entries text[];
begin
    select * into v_load from private.beam_load where id = (d ->> 'load_id')::uuid;
    if not found or v_load.finished then
        perform private.block('load_id', 'this beam is already finished');
    end if;
    if (ctx ->> 'date')::date < v_load.doc_date then
        perform private.block('date', 'is before the beam was loaded');
    end if;
    if v_end not in ('waste', 'reuse') then
        perform private.block('beam_end', 'must be waste or reuse');
    end if;
    select * into v_beam from private.beam where id = v_load.beam_id;
    select * into v_q from public.quality where id = v_beam.quality_id;
    v_crimp := v_q.tana_crimp_pct / 100;
    select coalesce(sum((p.value ->> 'meters')::numeric), 0) into v_doffed
      from public.document t
     cross join jsonb_array_elements(coalesce(t.data -> 'beams', jsonb_build_array(t.data))) p
     where t.doc_type = 'doffing' and t.status = 'active' and p.value ->> 'load_id' = v_load.id::text;
    select coalesce(sum((data ->> 'meters')::numeric), 0) into v_logged from public.document
     where doc_type = 'production' and status = 'active' and data ->> 'load_id' = v_load.id::text;
    v_undoffed := greatest(v_logged - v_doffed, 0);
    if not v_crosses and v_undoffed > v_logged * private.setting('doffing_over_length_pct')::numeric / 100 then
        perform private.block('load_id', 'cloth woven on this beam is not doffed: doff the last than first');
    end if;
    v_cloth := v_doffed + case when v_crosses then v_undoffed else 0 end;

    v_left := private.stock('on_loom', p_beam => v_beam.id);
    v_end_m := round(greatest(v_beam.length - v_cloth * (1 + v_crimp), 0), 6);
    v_end_lbs := round(v_end_m * v_beam.yarn_lbs / v_beam.length, 6);                       -- F-50
    if v_end = 'reuse' and v_end_lbs > 0 then
        select * into v_lot from private.yarn_lot where id = v_beam.lot_id;
        -- the source lot's cost per lb (PD-74); a version 2 lot has only its rate per 10 lbs
        select round(coalesce((l.value ->> 'cost_per_lb')::numeric, (l.value ->> 'rate_per_10')::numeric / 10), 6)
          into v_cost
          from public.document b, jsonb_array_elements(b.data -> 'lines') l
         where b.doc_type in ('bora_entry', 'beam_finish') and b.status = 'active'
           and l.value ->> 'id' = v_beam.lot_id::text;
        if private.setting('reused_yarn_cost') = 'zero' then
            v_cost := 0;
        end if;
        select x.data ->> 'count' into v_count from public.document x, jsonb_array_elements(x.data -> 'beams_in') b
         where x.doc_type in ('sizing_output', 'client_beams') and x.status = 'active'
           and b.value ->> 'id' = v_beam.id::text;
        v_name := 'BE-yarn ' || v_beam.beam_no;
        v_lot_no := v_name;
        while exists (select 1 from private.yarn_lot where lower(lot_no) = lower(v_lot_no)) loop
            i := i + 1;
            v_lot_no := v_name || ' (' || i || ')';
        end loop;
        v_lines := jsonb_build_array(jsonb_build_object('id', ctx ->> 'source_id', 'lot_no', v_lot_no,
            'yarn_type', v_lot.yarn_type, 'count', v_count, 'use', 'Tana', 'bags', '0', 'lbs_per_bag', '0',
            'total_lbs', private.txt(v_end_lbs), 'rate_per_10', null, 'cost_per_lb', private.txt(v_cost)));
    end if;

    -- bana per beam on doffed meters (F-18). The legacy timings (PD-06), and a beam with entries of version 2 whose
    -- bana never sat On loom, keep Daily Production's own figures.
    v_due := private.bana_waste_due(v_load.id);
    v_on_loom := private.bana_on_loom(v_beam.id);
    select coalesce(sum((data ->> 'bana_lbs')::numeric), 0), coalesce(bool_and((data ->> 'bana_held')::boolean is true), true)
      into v_issued, v_held from public.document
     where doc_type = 'production' and status = 'active' and data ->> 'load_id' = v_load.id::text;
    v_per_m := v_q.ppi * 39.37 * (v_q.width_in * (1 + v_q.bana_crimp_pct / 100)) / 36 / (840 * v_q.bana_count);
    if private.bana_waste_timing() <> 'beam_finished' or not v_held then
        v_old := v_due -> 'lots';
        v_wasted := coalesce((select sum((x.value ->> 'lbs')::numeric) from jsonb_array_elements(v_old) x), 0);
    else
        v_old := '[]';
        v_spare := round(greatest(v_issued - v_cloth * v_per_m, 0), 6);
        for v_row in select value from jsonb_array_elements(v_on_loom) loop
            v_take := least(greatest((v_row ->> 'lbs')::numeric, 0), v_spare);
            if v_take > 0 then
                v_waste := v_waste || jsonb_build_object('lot', v_row ->> 'lot', 'loom', v_row ->> 'loom',
                    'lbs', v_take);
                v_spare := v_spare - v_take;
                v_wasted := v_wasted + v_take;
            end if;
        end loop;
    end if;

    v_who := private.owner_of(v_beam.owner, v_beam.owner_party_id);
    -- a than cannot be changed under a finished beam: what was left on the loom has been counted
    select coalesce(array_agg(case doc_type when 'production' then 'prod:' else 'than:' end || id order by id), '{}')
      into v_entries from public.document
     where doc_type in ('production', 'doffing') and status = 'active' and data ->> 'load_id' = v_load.id::text;
    if v_left <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'beam_finished', 'on_loom', -v_left, 'm', v_who,
            jsonb_build_object('beam_id', v_beam.id, 'loom_id', v_load.loom_id));
    end if;
    if jsonb_array_length(v_lines) > 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'beam_finished', 'tana_store', v_end_lbs, 'lbs', v_who,
            jsonb_build_object('lot_id', ctx ->> 'source_id'));
    elsif v_end_lbs <> 0 then
        n := n + 1;
        perform private.movement(ctx, n, 'beam_finished', 'waste', v_end_lbs, 'lbs', v_who,
            jsonb_build_object('beam_id', v_beam.id, 'waste_source', 'beam_ends'));
    end if;
    perform private.post_bana_waste(ctx, n, 'beam_finished', v_old, v_who);
    n := n + jsonb_array_length(v_old);
    for v_row in select value from jsonb_array_elements(v_on_loom) loop   -- what is not waste is in the cloth
        select coalesce(jsonb_agg(x.value), '[]') into v_old from jsonb_array_elements(v_waste) x
         where x.value ->> 'lot' = v_row ->> 'lot' and x.value ->> 'loom' = v_row ->> 'loom';
        perform private.post_bana_waste(ctx, n, 'beam_finished', v_old, v_who);
        n := n + jsonb_array_length(v_old) + 1;
        perform private.movement(ctx, n, 'beam_finished', 'on_loom_bana', -(v_row ->> 'lbs')::numeric, 'lbs', v_who,
            jsonb_build_object('lot_id', v_row ->> 'lot', 'beam_id', v_beam.id, 'loom_id', v_row ->> 'loom'));
    end loop;
    return private.result(d || jsonb_build_object('loom_id', v_load.loom_id, 'beam_id', v_beam.id,
            'beam_end', v_end, 'last_than_crosses', v_crosses, 'meters_left', private.txt(v_end_m),
            'waste_lbs', private.txt(v_end_lbs), 'lines', v_lines, 'owner', v_beam.owner,
            'owner_party_id', v_beam.owner_party_id, 'order_id', private.beam_order(v_beam.id),
            'bana_issued', private.txt(v_issued), 'bana_wasted', private.txt(v_wasted),
            'bana_pct', case when v_issued > 0
                then private.txt(round((v_issued - v_cloth * v_per_m) / v_issued * 100, 6)) end,
            'waste_rows', v_due -> 'rows'),
        null, array['load:' || v_load.id] || v_entries,
        array['finish:' || v_load.id] || case when jsonb_array_length(v_lines) > 0
            then array['lot:' || (ctx ->> 'source_id')] else '{}'::text[] end);
end $$;
