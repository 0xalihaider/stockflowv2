-- P6R-11 (PRD Part 6 §2.3, CC-04): Sizing Input takes several lots of one count, yarn type and owner; Sizing Output
-- returns and wastes yarn lot by lot.
create or replace view private.yarn_lot as
select (l.value ->> 'id')::uuid as id, l.value ->> 'lot_no' as lot_no, l.value ->> 'use' as use,
       l.value ->> 'count' as count, (l.value ->> 'lbs_per_bag')::numeric as lbs_per_bag,
       d.data ->> 'owner' as owner, (d.data ->> 'owner_party_id')::uuid as owner_party_id,
       d.data ->> 'order_id' as order_id,
       l.value ->> 'yarn_type' as yarn_type
from public.document d, jsonb_array_elements(d.data -> 'lines') l
where d.doc_type = 'bora_entry' and d.status = 'active';

create or replace function private.doc_sizing_input(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_lot     record;
    v_first   record;
    v_line    jsonb;
    v_lines   jsonb := '[]';
    v_bags    numeric;
    v_lbs     numeric;
    v_total   numeric := 0;
    v_total_bags numeric := 0;
    v_ids     text[] := '{}';
    v_numbers text[] := '{}';
    v_orders  text[] := '{}';
    n         integer := 0;
    v_quality public.quality;
    v_weight  numeric;
    v_ends    numeric;
    v_length  numeric;
    v_beams   numeric;
    v_rate    numeric;
    v_basis   text;
    v_needed  numeric;
    v_order   text;
    v_who     jsonb;
begin
    v_party := private.need_party(d ->> 'party_id', array['Sizing Unit']);
    -- CC-04: several lots of one count, yarn type and owner. A version 2 entry has one lot in the header.
    for v_line in
        select value from jsonb_array_elements(case when jsonb_array_length(coalesce(d -> 'lines', '[]')) > 0
            then d -> 'lines' when d ->> 'lot_id' is not null then jsonb_build_array(d) else '[]' end)
    loop
        select * into v_lot from private.yarn_lot where id = (v_line ->> 'lot_id')::uuid;
        if not found or v_lot.use <> 'Tana' then
            perform private.block('lot_id', 'choose a tana lot');
        end if;
        if v_lot.id::text = any (v_ids) then
            perform private.block('lot_id', 'a lot is entered twice');
        end if;
        if cardinality(v_ids) = 0 then
            v_first := v_lot;
        elsif (v_lot.count::numeric, v_lot.yarn_type, v_lot.owner, v_lot.owner_party_id)
              is distinct from (v_first.count::numeric, v_first.yarn_type, v_first.owner, v_first.owner_party_id) then
            perform private.block('lot_id', 'the lots must have the same count, yarn type and owner');
        end if;
        v_bags := private.num(v_line, 'bags', 0, false);
        v_lbs := private.num(v_line, 'weight', v_bags * v_lot.lbs_per_bag, true);
        if v_lbs > private.stock('tana_store', p_lot => v_lot.id) then
            perform private.block('weight', 'more than the lot balance');
        end if;
        v_ids := v_ids || v_lot.id::text;
        v_numbers := v_numbers || v_lot.lot_no;
        if nullif(v_lot.order_id, '') is not null and not v_lot.order_id = any (v_orders) then
            v_orders := v_orders || v_lot.order_id;
        end if;
        v_total := v_total + v_lbs;
        v_total_bags := v_total_bags + v_bags;
        v_lines := v_lines || jsonb_build_object('lot_id', v_lot.id, 'bags', private.txt(v_bags),
                                                 'weight', private.txt(v_lbs));
    end loop;
    if cardinality(v_ids) = 0 then
        perform private.block('lot_id', 'add a yarn lot');
    end if;
    v_lot := v_first;
    v_weight := v_total;
    v_quality := private.need_quality(d ->> 'quality_id');
    v_ends := private.num(d, 'ends', v_quality.epi * v_quality.width_in, true);
    v_length := private.num(d, 'beam_length', null, true);
    v_beams := private.num(d, 'beams', null, true);
    if v_beams <> trunc(v_beams) then
        perform private.block('beams', 'a whole number');
    end if;
    v_basis := private.one_of(d, 'rate_basis', array['beam', 'lb'], 'beam');
    v_rate := private.num(d, 'rate', coalesce(v_party.default_rate, 0), false);
    v_needed := round(v_ends * v_length * 1.0936 / (840 * v_lot.count::numeric) * v_beams, 6);
    v_order := coalesce(nullif(d ->> 'order_id', ''), case when cardinality(v_orders) = 1 then v_orders[1] end);
    perform private.need_order(v_order, v_lot.owner, v_lot.owner_party_id);
    v_who := private.owner_of(v_lot.owner, v_lot.owner_party_id);
    for v_line in select value from jsonb_array_elements(v_lines) loop
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_in', 'tana_store', -(v_line ->> 'weight')::numeric, 'lbs', v_who,
            jsonb_build_object('lot_id', v_line ->> 'lot_id'));
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_in', 'at_sizing', (v_line ->> 'weight')::numeric, 'lbs', v_who,
            jsonb_build_object('lot_id', v_line ->> 'lot_id', 'sizing_party_id', v_party.id,
                               'sizing_input_id', ctx ->> 'source_id'));
    end loop;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'outward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'sizing_input', 'items', 'Tana yarn lot ' || array_to_string(v_numbers, ', '),
        'quantity', v_weight, 'unit', 'lbs', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''),
        'driver_name', coalesce(d ->> 'driver_name', ''), 'returnable', true));
    return private.result(d || jsonb_build_object('lot_id', v_lot.id, 'lines', v_lines, 'bags', private.txt(v_total_bags),
            'yarn_type', v_lot.yarn_type, 'count', v_lot.count, 'owner', v_lot.owner,
            'owner_party_id', v_lot.owner_party_id, 'order_id', v_order, 'weight', private.txt(v_weight),
            'ends', private.txt(v_ends), 'beam_length', private.txt(v_length), 'beams', private.txt(v_beams),
            'yarn_needed', private.txt(v_needed), 'spare', private.txt(v_weight - v_needed),
            'rate', private.txt(v_rate), 'rate_basis', v_basis,
            'expected_bill', private.txt(v_rate * case v_basis when 'beam' then v_beams else v_weight end),
            'expected_cloth', private.txt(v_length / (1 + v_quality.tana_crimp_pct / 100))),
        v_party.id, array(select 'lot:' || x from unnest(v_ids) x) || ('order:' || v_order), array['si:' || (ctx ->> 'source_id')]);
end $$;

create or replace function private.doc_sizing_output(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order    record;
    v_party    public.party;
    v_on       date := (ctx ->> 'date')::date;
    v_beams    jsonb;
    v_close    boolean := coalesce((d ->> 'close')::boolean, true);
    v_returned numeric := private.num(d, 'returned', 0, false);
    v_in       numeric;
    v_before   numeric;
    v_waste    numeric := 0;
    v_expected numeric;
    v_bill     numeric;
    v_due      date;
    v_bill_id  uuid;
    v_who      jsonb;
    v_beam     jsonb;
    v_uses     text[];
    v_creates  text[];
    v_earlier  text[];
    v_lots     text[];
    v_left     numeric[];
    v_gone     numeric[];
    v_back     numeric[];
    v_wasted   numeric[];
    v_amount   numeric;
    v_part     numeric;
    k          integer;
    i          integer;
    n          integer := 0;
begin
    select * into v_order from private.sizing_order where id = (d ->> 'input_id')::uuid;
    if not found or v_order.closed then
        perform private.block('input_id', 'the sizing order is closed or does not exist');
    end if;
    v_party := private.need_party(v_order.party_id::text, null);
    v_beams := private.beam_rows(d -> 'beams_in', v_order.ends::numeric, v_order.count::numeric);
    if jsonb_array_length(v_beams) = 0 and not v_close then
        perform private.block('beams_in', 'add a beam, or close the order');
    end if;
    select coalesce(sum((value ->> 'yarn_lbs')::numeric), 0) into v_in from jsonb_array_elements(v_beams);
    select coalesce(sum((select coalesce(sum((b.value ->> 'yarn_lbs')::numeric), 0)
                         from jsonb_array_elements(o.data -> 'beams_in') b) + (o.data ->> 'returned')::numeric), 0),
           array_agg('so:' || o.id)
      into v_before, v_earlier
      from public.document o
     where o.doc_type = 'sizing_output' and o.status = 'active' and o.data ->> 'input_id' = v_order.id::text;
    if v_before + v_in + v_returned > v_order.weight then
        perform private.block('returned', 'yarn in beams and returned is more than was sent');
    end if;
    if v_close then
        v_waste := v_order.weight - v_before - v_in - v_returned;
    end if;
    v_expected := round(v_order.rate * case v_order.rate_basis when 'beam' then jsonb_array_length(v_beams)
                                        else v_in + v_returned + v_waste end, 6);
    v_bill := private.num(d, 'bill', v_expected, false);
    v_due := coalesce(nullif(d ->> 'due_date', '')::date, v_on + v_party.credit_days);
    v_who := private.owner_of(v_order.owner, v_order.owner_party_id);

    -- the lots of the order, first line first: the beams, then the return, then the wastage take from them
    select coalesce(array_agg(l.value ->> 'lot_id' order by l.ordinality), array[v_order.lot_id::text]) into v_lots
      from public.document s, jsonb_array_elements(s.data -> 'lines') with ordinality l
     where s.id = v_order.id;
    for i in 1 .. cardinality(v_lots) loop
        select coalesce(sum(m.quantity), 0) into v_amount from public.stock_movement m
         where m.place = 'at_sizing' and m.lot_id = v_lots[i]::uuid and m.sizing_input_id = v_order.id;
        v_left[i] := v_amount;
        v_gone[i] := 0; v_back[i] := 0; v_wasted[i] := 0;
    end loop;
    for k in 1 .. 3 loop
        v_amount := case k when 1 then v_in when 2 then v_returned else v_waste end;
        for i in 1 .. cardinality(v_lots) loop
            v_part := case when i = cardinality(v_lots) then v_amount else least(v_amount, v_left[i]) end;
            v_left[i] := v_left[i] - v_part;
            v_gone[i] := v_gone[i] + v_part;
            if k = 2 then v_back[i] := v_part; elsif k = 3 then v_wasted[i] := v_part; end if;
            v_amount := v_amount - v_part;
        end loop;
    end loop;
    for i in 1 .. cardinality(v_lots) loop
        if v_gone[i] <> 0 then
            n := n + 1;
            perform private.movement(ctx, n, 'sizing_out', 'at_sizing', -v_gone[i], 'lbs', v_who,
                jsonb_build_object('lot_id', v_lots[i], 'sizing_party_id', v_party.id,
                                   'sizing_input_id', v_order.id));
        end if;
    end loop;
    v_creates := array['so:' || (ctx ->> 'source_id')];
    for v_beam in select value from jsonb_array_elements(v_beams) loop
        n := n + 1;
        perform private.movement(ctx, n, 'sizing_out', 'beams_ready', 1, 'beam', v_who,
            jsonb_build_object('beam_id', v_beam ->> 'id'));
        v_creates := v_creates || ('beam:' || (v_beam ->> 'id'));
    end loop;
    for i in 1 .. cardinality(v_lots) loop
        if v_back[i] <> 0 then
            n := n + 1;
            perform private.movement(ctx, n, 'sizing_out', 'tana_store', v_back[i], 'lbs', v_who,
                jsonb_build_object('lot_id', v_lots[i]));
        end if;
    end loop;
    for i in 1 .. cardinality(v_lots) loop
        if v_wasted[i] <> 0 then
            n := n + 1;
            perform private.movement(ctx, n, 'sizing_out', 'waste', v_wasted[i], 'lbs', v_who,
                jsonb_build_object('lot_id', v_lots[i], 'waste_source', 'sizing'));
        end if;
    end loop;
    if v_bill > 0 then
        v_bill_id := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'sizing_out', 'direction', 'payable',
            'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_bill));
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'sizing_bill', 'party_id', v_party.id,
            'debit', 0, 'credit', v_bill));
        perform private.apply_advances(ctx, v_party.id, v_bill_id);
    end if;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'inward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'sizing_output', 'items', 'Sized beams',
        'package_count', jsonb_array_length(v_beams)::text, 'vehicle_no', coalesce(d ->> 'vehicle_no', ''),
        'returnable', false));

    v_uses := array['si:' || v_order.id, 'lot:' || v_order.lot_id, 'order:' || v_order.order_id];
    if v_close and v_earlier is not null then
        v_uses := v_uses || v_earlier;
    end if;
    return private.result(d || jsonb_build_object('party_id', v_party.id, 'beams_in', v_beams,
            'returned', private.txt(v_returned), 'close', v_close, 'wastage', private.txt(v_waste),
            'wastage_pct', private.txt(v_waste / v_order.weight * 100), 'expected_bill', private.txt(v_expected),
            'bill', private.txt(v_bill), 'due_date', v_due, 'lot_id', v_order.lot_id,
            'quality_id', v_order.quality_id, 'count', v_order.count, 'owner', v_order.owner,
            'owner_party_id', v_order.owner_party_id, 'order_id', v_order.order_id),
        v_party.id, v_uses, v_creates);
end $$;

