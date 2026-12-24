-- P6R-12 (PRD v3 Part 6 §2.4; BR-24, BR-37, F-08, CC-05, CC-06, PD-75): Sizing Output closes itself when every ordered
-- beam is in, and may claim the unreturned yarn by debit note.
create or replace function private.doc_sizing_output(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order    record;
    v_party    public.party;
    v_on       date := (ctx ->> 'date')::date;
    v_beams    jsonb;
    v_close    boolean;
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
    v_claimed  boolean := coalesce((d ->> 'claim_unreturned')::boolean, false);
    v_claim    numeric := 0;
    v_claim_expected numeric;
    v_value    numeric := 0;
    v_cost     numeric;
    v_received integer;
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
    select coalesce(sum((value ->> 'yarn_lbs')::numeric), 0) into v_in from jsonb_array_elements(v_beams);
    select coalesce(sum((select coalesce(sum((b.value ->> 'yarn_lbs')::numeric), 0)
                         from jsonb_array_elements(o.data -> 'beams_in') b) + (o.data ->> 'returned')::numeric), 0),
           array_agg('so:' || o.id), coalesce(sum(jsonb_array_length(o.data -> 'beams_in')), 0)
      into v_before, v_earlier, v_received
      from public.document o
     where o.doc_type = 'sizing_output' and o.status = 'active' and o.data ->> 'input_id' = v_order.id::text;
    -- not said: closed when every ordered beam is in (BR-24)
    v_close := coalesce((d ->> 'close')::boolean, v_received + jsonb_array_length(v_beams)
        >= (select (data ->> 'beams')::numeric from public.document where id = v_order.id));
    if jsonb_array_length(v_beams) = 0 and not v_close then
        perform private.block('beams_in', 'add a beam, or close the order');
    end if;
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
    -- CC-06, PD-75: unreturned yarn may be claimed, by default at what its lots cost
    if v_claimed then
        if v_waste = 0 then
            perform private.block('claim_unreturned',
                                  'there is no unreturned yarn to claim: close the order with wastage');
        end if;
        for i in 1 .. cardinality(v_lots) loop
            continue when v_wasted[i] = 0;
            select coalesce((l.value ->> 'cost_per_lb')::numeric, (l.value ->> 'rate_per_10')::numeric / 10)
              into v_cost from public.document b, jsonb_array_elements(b.data -> 'lines') l
             where b.doc_type = 'bora_entry' and b.status = 'active' and l.value ->> 'id' = v_lots[i];
            v_value := v_value + v_wasted[i] * v_cost;  -- null when a lot has no cost
        end loop;
        v_claim_expected := round(v_value, 6);
        if coalesce(nullif(d ->> 'claim_amount', '')::numeric, 0) = 0 and coalesce(v_claim_expected, 0) = 0 then
            perform private.block('claim_amount', 'type the amount to claim');
        end if;
        v_claim := private.num(d, 'claim_amount', v_claim_expected, true);
    end if;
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
        perform private.apply_advances(ctx, v_party.id, v_bill_id, v_claim);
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
            'claim_unreturned', v_claimed, 'claim_expected', private.txt(v_claim_expected),
            'claim_amount', private.txt(v_claim), 'bill', private.txt(v_bill), 'due_date', v_due, 'lot_id', v_order.lot_id,
            'quality_id', v_order.quality_id, 'count', v_order.count, 'owner', v_order.owner,
            'owner_party_id', v_order.owner_party_id, 'order_id', v_order.order_id),
        v_party.id, v_uses, v_creates);
end $$;

create or replace function private.doc_debit_note(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party  uuid := (d ->> 'party_id')::uuid;
    v_amount numeric := private.num(d, 'amount', null, true);
    v_take   numeric;
begin
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'debit_note', 'party_id', v_party,
        'debit', v_amount, 'credit', 0));
    -- no bill (closed with nothing to bill): all of it is an advance; least() would ignore the null
    v_take := case when d ->> 'bill_id' is null then 0
                   else least(v_amount, private.bill_balance((d ->> 'bill_id')::uuid)) end;
    if v_take > 0 then
        perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'debit_note',
            'bill_id', d ->> 'bill_id', 'amount', v_take));
    end if;
    return private.result(d || jsonb_build_object('date', ctx ->> 'date', 'amount', private.txt(v_amount)),
        v_party, '{}', '{}');
end $$;

create or replace function private.apply_document(p_type text, ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    -- sf_save_document makes a debit note or a Paid Now payment from these: only the types that check them may send them
    if p_type <> 'sizing_output' then
        d := d - 'claim_amount';  -- bora_entry works its own out
    end if;
    if p_type <> 'bora_entry' then
        d := d - 'paid_now';
    end if;
    case p_type  -- never build a function name from input
        when 'bora_entry' then return private.doc_bora_entry(ctx, d);
        when 'payment' then return private.doc_payment(ctx, d);
        when 'sizing_input' then return private.doc_sizing_input(ctx, d);
        when 'sizing_output' then return private.doc_sizing_output(ctx, d);
        when 'client_beams' then return private.doc_client_beams(ctx, d);
        when 'beam_loading' then return private.doc_beam_loading(ctx, d);
        when 'beam_finish' then return private.doc_beam_finish(ctx, d);
        when 'production' then return private.doc_production(ctx, d);
        when 'doffing' then return private.doc_doffing(ctx, d);
        when 'loom_state' then return private.doc_loom_state(ctx, d);
        when 'job_order' then return private.doc_job_order(ctx, d, p_old);
        when 'waste_sale' then return private.doc_waste_sale(ctx, d);
        when 'stock_adjustment' then return private.doc_stock_adjustment(ctx, d);
        when 'job_work_delivery' then return private.doc_job_work_delivery(ctx, d);
    end case;
end $$;

-- PERM-E3: the value of the yarn is a cost
update public.app_setting set value = value || '["claim_expected"]'::jsonb
 where key = 'cost_fields' and not value ? 'claim_expected';
