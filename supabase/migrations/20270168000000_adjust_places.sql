-- IV-15 (PRD v3 Part 8 §4.8; BR-41, INV-06): Stock Adjustment also at Printed, Packed, Fents and At processor.
-- Keep in step with services/ops/inventory.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('stock_adjustment.processed_lot_id', false, false, null, false),
    ('stock_adjustment.issue_id', false, false, null, false),
    ('stock_adjustment.item_id', false, false, null, false)
on conflict (key) do nothing;

create or replace function private.doc_stock_adjustment(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_place    text := private.one_of(d, 'place', array['tana_store', 'bana_store', 'grey_cloth', 'waste',
        'printed', 'packed', 'fents', 'at_processor']);
    v_reason   text := btrim(coalesce(d ->> 'adjust_reason', ''));
    v_counted  numeric := private.num(d, 'counted', null, false);
    v_lot      private.yarn_lot;
    v_than     public.document;
    v_source   text;
    v_use      text;
    v_owner    text := 'own';
    v_party    uuid;
    v_keys     jsonb;
    v_unit     text := 'lbs';
    v_system   numeric;
    v_diff     numeric;
    v_g        record;
    v_left     numeric;
    v_take     numeric;
    n          integer := 0;
    v_plot     record;
    v_move     public.stock_movement;
    v_item     uuid;
begin
    if v_reason = '' then
        perform private.block('adjust_reason', 'required');
    end if;
    if v_place in ('tana_store', 'bana_store') then
        select * into v_lot from private.yarn_lot where id = (d ->> 'lot_id')::uuid;
        if not found then
            perform private.block('lot_id', 'not found');
        end if;
        v_use := case v_place when 'tana_store' then 'Tana' else 'Bana' end;
        if not private.lot_used_as(v_lot.id, v_use) then
            perform private.block('lot_id', 'is not a lot of this store');
        end if;
        v_keys := jsonb_build_object('lot_id', v_lot.id);
        v_owner := v_lot.owner;
        v_party := v_lot.owner_party_id;
        select coalesce(sum(quantity), 0) into v_system from public.stock_movement
         where place = v_place and lot_id = v_lot.id and owner = v_owner;
    elsif v_place = 'grey_cloth' then
        select * into v_than from private.than_docs where id = (d ->> 'than_id')::uuid and status = 'active';
        if not found then
            perform private.block('than_id', 'not found');
        end if;
        v_keys := jsonb_build_object('than_id', v_than.id, 'quality_id', v_than.data ->> 'quality_id',
                                     'grade', v_than.data ->> 'grade');
        v_owner := v_than.data ->> 'owner';
        v_party := (v_than.data ->> 'owner_party_id')::uuid;
        v_unit := 'm';
        select coalesce(sum(quantity), 0) into v_system from public.stock_movement
         where place = v_place and than_id = v_than.id and quality_id = (v_than.data ->> 'quality_id')::uuid
           and owner = v_owner;
    elsif v_place in ('printed', 'packed', 'fents') then
        select * into v_plot from private.processed_lot where id = (d ->> 'processed_lot_id')::uuid;
        if not found or v_plot.kind <> (case v_place when 'fents' then 'fent' else v_place end) then
            perform private.block('processed_lot_id', 'is not a lot of ' || v_place);
        end if;
        v_keys := jsonb_strip_nulls(jsonb_build_object(v_plot.kind || '_lot_id', v_plot.id,
            'quality_id', v_plot.quality_id, 'grade', v_plot.grade, 'design_id', v_plot.design_id));
        v_owner := v_plot.owner;
        v_party := v_plot.owner_party_id;
        v_unit := v_plot.unit;
        select coalesce(sum(quantity), 0) into v_system from public.stock_movement
         where place = v_place and coalesce(printed_lot_id, packed_lot_id, fent_lot_id) = v_plot.id
           and owner = v_owner;
    elsif v_place = 'at_processor' then  -- after agreeing a statement with the processor
        v_item := (d ->> 'item_id')::uuid;
        select * into v_move from public.stock_movement
         where place = 'at_processor' and issue_id = (d ->> 'issue_id')::uuid
           and coalesce(than_id, printed_lot_id) = v_item order by created_at, id limit 1;
        if not found then
            perform private.block('item_id', 'was not sent on that issue');
        end if;
        v_keys := jsonb_strip_nulls(jsonb_build_object('than_id', v_move.than_id,
            'printed_lot_id', v_move.printed_lot_id, 'issue_id', v_move.issue_id, 'quality_id', v_move.quality_id,
            'grade', v_move.grade, 'processor_party_id', v_move.processor_party_id,
            'input_stage', v_move.input_stage));
        v_owner := v_move.owner;
        v_party := v_move.owner_party_id;
        v_unit := 'm';
        select coalesce(sum(quantity), 0) into v_system from public.stock_movement
         where place = 'at_processor' and issue_id = v_move.issue_id
           and coalesce(than_id, printed_lot_id) = v_item and owner = v_owner;
    else
        v_source := private.one_of(d, 'waste_source', array['sizing', 'bana', 'beam_ends']);
        v_keys := jsonb_build_object('waste_source', v_source);
        select coalesce(sum(lbs), 0) into v_system from private.waste_groups(v_source);
    end if;
    v_diff := round(v_counted - v_system, 6);
    if v_diff = 0 then
        perform private.block('counted', 'is the same as the system quantity; nothing to adjust');
    end if;
    if v_place = 'waste' and v_diff < 0 then  -- out of the groups, in the order a sale uses
        v_left := -v_diff;
        for v_g in select * from private.waste_groups(v_source) loop
            v_take := least(v_left, v_g.lbs);
            if v_take > 0 then
                n := n + 1;
                perform private.movement(ctx, n, 'adjustment', 'waste', -v_take, 'lbs', private.owner_of('own', null),
                                         private.waste_keys(v_g.lot_id, v_g.beam_id, v_g.source));
                v_left := v_left - v_take;
            end if;
        end loop;
    else
        perform private.movement(ctx, 1, 'adjustment', v_place, v_diff, v_unit, private.owner_of(v_owner, v_party),
                                 v_keys);
    end if;
    return private.result(d || jsonb_build_object('date', ctx ->> 'date', 'place', v_place,
            'lot_id', v_keys -> 'lot_id', 'than_id', v_keys -> 'than_id', 'waste_source', v_keys -> 'waste_source',
            'processed_lot_id', coalesce(v_keys -> 'printed_lot_id', v_keys -> 'packed_lot_id',
                                         v_keys -> 'fent_lot_id'), 'issue_id', v_keys -> 'issue_id',
            'system', private.txt(v_system), 'counted', private.txt(v_counted), 'difference', private.txt(v_diff),
            'adjust_reason', v_reason),
        null, '{}', '{}');
end $$;
