-- P6R-04 (PRD v3 Part 3 §3.4, Part 7 §7.0, Part 8 §4.5, §4.10; ADR-0004 §4): more stock places, items, units,
-- waste types, source types and the grade Fent. Only constraints are widened; no saved row changes.

alter table public.stock_movement
    add column printed_lot_id     uuid,                              -- PL-
    add column packed_lot_id      uuid,                              -- PK-
    add column fent_lot_id        uuid,
    add column design_id          uuid,
    add column processor_party_id uuid references public.party (id), -- at processor (ADR-0004 §4.2)
    add column issue_id           uuid,                              -- the Process Issue
    add column input_stage        text check (input_stage in ('grey', 'printed')),
    add column sale_id            uuid;                              -- invoice, delivery or other sale

alter table public.stock_movement
    drop constraint stock_movement_waste_source_check,
    drop constraint stock_movement_source_type_check,
    drop constraint stock_movement_check1,                           -- the place list of 20270103
    add constraint stock_movement_waste_source_check check (waste_source in ('sizing', 'bana', 'beam_ends', 'loom_sweep', 'processing_loss', 'cloth_cut')),
    add constraint stock_movement_source_type_check check (source_type in ('bora', 'purchase_return', 'sizing_in', 'sizing_out', 'beam_receipt', 'beam_load',
        'beam_transfer', 'beam_finished', 'production', 'bana_issue', 'doffing', 'process_issue',
        'process_receipt', 'inhouse_packing', 'unpack', 'regrade', 'split', 'use_change', 'sale',
        'dispatch', 'return', 'delivery', 'waste_disposal', 'adjustment', 'opening', 'waste_sale')),
    add constraint stock_movement_place_check check (CASE place
        WHEN 'tana_store' THEN unit = 'lbs' AND lot_id IS NOT NULL
        WHEN 'bana_store' THEN unit = 'lbs' AND lot_id IS NOT NULL
        WHEN 'at_sizing' THEN unit = 'lbs' AND lot_id IS NOT NULL AND sizing_party_id IS NOT NULL
                              AND sizing_input_id IS NOT NULL
        WHEN 'beams_ready' THEN unit IN ('beam', 'm') AND beam_id IS NOT NULL
        WHEN 'on_loom' THEN unit = 'm' AND beam_id IS NOT NULL AND loom_id IS NOT NULL
        WHEN 'on_loom_bana' THEN unit = 'lbs' AND lot_id IS NOT NULL AND beam_id IS NOT NULL
                              AND loom_id IS NOT NULL
        WHEN 'grey_cloth' THEN unit = 'm' AND than_id IS NOT NULL AND quality_id IS NOT NULL AND grade IS NOT NULL
        WHEN 'at_processor' THEN unit = 'm' AND processor_party_id IS NOT NULL AND issue_id IS NOT NULL
                              AND input_stage IS NOT NULL AND coalesce(than_id, printed_lot_id) IS NOT NULL
        WHEN 'printed' THEN unit = 'm' AND printed_lot_id IS NOT NULL AND grade IS NOT NULL
        WHEN 'packed' THEN unit IN ('pcs', 'pack', 'carton', 'bale') AND packed_lot_id IS NOT NULL
        WHEN 'fents' THEN unit = 'm' AND fent_lot_id IS NOT NULL AND quality_id IS NOT NULL
        WHEN 'sold_awaiting_dispatch' THEN unit IN ('m', 'pcs', 'pack', 'carton', 'bale', 'lbs')
                              AND sale_id IS NOT NULL
                              AND (coalesce(than_id, printed_lot_id, packed_lot_id, fent_lot_id, lot_id) IS NOT NULL
                                   OR waste_source IS NOT NULL)
        WHEN 'waste' THEN unit = 'lbs' AND waste_source IS NOT NULL
        ELSE false END);

create index stock_movement_printed_lot_idx on public.stock_movement (printed_lot_id);
create index stock_movement_packed_lot_idx on public.stock_movement (packed_lot_id);
create index stock_movement_fent_lot_idx on public.stock_movement (fent_lot_id);
create index stock_movement_processor_party_idx on public.stock_movement (processor_party_id);
create index stock_movement_issue_idx on public.stock_movement (issue_id);
create index stock_movement_sale_idx on public.stock_movement (sale_id);

-- grade Fent (Part 6 §2.8)
create or replace function private.doc_doffing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on     date := (ctx ->> 'date')::date;
    r        record;
    v_q      public.quality;
    v_meters numeric := private.num(d, 'meters', null, true);
    v_grade  text := private.one_of(d, 'grade', array['A', 'B', 'Rag', 'Fent'], 'A');
    v_weight numeric := private.num(d, 'weight_kg', 0, false);
    v_last   date;
    v_lots   jsonb;
    v_due    jsonb := '{"rows": [], "lots": []}';
    v_who    jsonb;
    v_uses   text[];
begin
    r := private.running(d ->> 'loom_id', v_on);
    v_q := r.quality;
    select max(doc_date) into v_last from public.document
     where doc_type = 'doffing' and status = 'active' and data ->> 'load_id' = r.load_id::text and doc_date <= v_on;
    select coalesce(jsonb_agg(lot order by lot collate "C"), '[]') into v_lots from (
        select distinct data ->> 'bana_lot_id' as lot from public.document
         where doc_type = 'production' and status = 'active' and data ->> 'load_id' = r.load_id::text
           and data ->> 'bana_lot_id' is not null and doc_date <= v_on and (v_last is null or doc_date >= v_last)) x;
    if private.setting('bana_wastage_posting') = 'doffing' then
        v_due := private.bana_waste_due(r.load_id);
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    perform private.movement(ctx, 1, 'doffing', 'grey_cloth', v_meters, 'm', v_who,
        jsonb_build_object('than_id', ctx ->> 'source_id', 'quality_id', v_q.id, 'grade', v_grade));
    perform private.post_bana_waste(ctx, 1, 'doffing', v_due -> 'lots', v_who);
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

-- INV-05 backstop, now also per processed lot, issue and sale
create or replace function private.check_not_negative(p_source uuid) returns void
language plpgsql security definer set search_path = '' as $$
begin
    if exists (
        select 1 from (select distinct place, lot_id, beam_id, than_id, sizing_input_id, waste_source, owner, unit,
                              printed_lot_id, packed_lot_id, fent_lot_id, issue_id, sale_id
                       from public.stock_movement where source_id = p_source and place <> 'on_loom') t
        where (select sum(m.quantity) from public.stock_movement m where m.place = t.place
               and m.lot_id is not distinct from t.lot_id and m.beam_id is not distinct from t.beam_id
               and m.than_id is not distinct from t.than_id
               and m.printed_lot_id is not distinct from t.printed_lot_id
               and m.packed_lot_id is not distinct from t.packed_lot_id
               and m.fent_lot_id is not distinct from t.fent_lot_id
               and m.issue_id is not distinct from t.issue_id and m.sale_id is not distinct from t.sale_id
               and m.sizing_input_id is not distinct from t.sizing_input_id
               and m.waste_source is not distinct from t.waste_source and m.owner = t.owner and m.unit = t.unit) < 0)
    then
        raise exception 'stock: this would leave less than nothing' using errcode = '23514';
    end if;
end $$;
