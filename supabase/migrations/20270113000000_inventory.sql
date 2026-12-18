-- P6-13 to P6-21 (ADR-0003): Waste Sale and Stock Adjustment, as document types of sf_save_document.
-- Keep in step with src/stockflow/services/ops/inventory.py (tests/test_parity_sql.py).

create or replace function private.doc_menu(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'bora_entry' then 'operations.bora_entry'
        when 'sizing_input' then 'operations.sizing_input'
        when 'sizing_output' then 'operations.sizing_output'
        when 'client_beams' then 'operations.sizing_output'
        when 'beam_loading' then 'operations.beam_loading'
        when 'beam_finish' then 'operations.beam_loading'
        when 'loom_state' then 'operations.beam_loading'
        when 'production' then 'operations.daily_production'
        when 'doffing' then 'operations.doffing'
        when 'job_order' then 'operations.job_work_orders'
        when 'payment' then 'finance.make_payment'
        when 'waste_sale' then 'inventory.waste'
        when 'stock_adjustment' then 'inventory.stock_adjustment'
    end
$$;

-- our own waste in stock, one row per (source, lot, beam): first source and oldest first (the app uses this order)
create function private.waste_groups(p_source text default null)
returns table (source text, lot_id uuid, beam_id uuid, lbs numeric, first_date date)
language sql stable security definer set search_path = '' as $$
    select m.waste_source, m.lot_id, m.beam_id, sum(m.quantity), min(m.move_date)
    from public.stock_movement m
    where m.place = 'waste' and m.owner = 'own' and (p_source is null or m.waste_source = p_source)
    group by m.waste_source, m.lot_id, m.beam_id
    having sum(m.quantity) > 0
    order by array_position(array['sizing', 'bana', 'beam_ends'], m.waste_source), min(m.move_date),
             coalesce(m.lot_id::text, '') collate "C", coalesce(m.beam_id::text, '') collate "C"
$$;

create function private.waste_keys(p_lot uuid, p_beam uuid, p_source text) returns jsonb
language sql immutable set search_path = '' as $$
    select jsonb_strip_nulls(jsonb_build_object('lot_id', p_lot, 'beam_id', p_beam)) ||
           jsonb_build_object('waste_source', p_source)
$$;

-- Waste Sale (PRD Part 6 §3.5) ---------------------------------------------------------------------------------------
create function private.doc_waste_sale(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party    public.party;
    v_weight   numeric := private.num(d, 'weight', null, true);
    v_rate     numeric := private.num(d, 'rate', null, true);
    v_amount   numeric := round(v_weight * v_rate, 6);
    v_on       date := (ctx ->> 'date')::date;
    v_stock    numeric;
    v_g        record;
    v_left     numeric := v_weight;
    v_take     numeric;
    v_sources  jsonb := '[]';
    v_days     numeric;
    v_due      date;
    v_recv     numeric;
    v_account  uuid;
    v_bill     uuid;
    v_who      jsonb := private.owner_of('own', null);
    n          integer := 0;
begin
    v_party := private.need_party(d ->> 'party_id', null);
    select coalesce(sum(lbs), 0) into v_stock from private.waste_groups();
    if v_weight > v_stock then
        perform private.block('weight', 'more than the waste in stock');
    end if;
    for v_g in select * from private.waste_groups() loop
        v_take := least(v_left, v_g.lbs);
        if v_take > 0 then
            n := n + 1;
            v_sources := v_sources || jsonb_build_object('source', v_g.source, 'lot_id', v_g.lot_id,
                'beam_id', v_g.beam_id, 'lbs', private.txt(v_take));
            perform private.movement(ctx, n, 'waste_sale', 'waste', -v_take, 'lbs', v_who,
                                     private.waste_keys(v_g.lot_id, v_g.beam_id, v_g.source));
            v_left := v_left - v_take;
        end if;
    end loop;
    v_days := private.num(d, 'credit_days', v_party.credit_days, false);
    v_due := v_on + v_days::integer;
    v_recv := private.num(d, 'received_now', 0, false);
    if v_recv > v_amount then
        perform private.block('received_now', 'cannot be more than the sale');
    end if;
    if v_recv > 0 then
        select id into v_account from public.account where id = (d ->> 'received_into')::uuid and active;
        if v_account is null then
            perform private.block('received_into', 'choose an active account');
        end if;
    end if;
    v_bill := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'waste_sale', 'direction', 'receivable',
        'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_amount));
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'waste_sale', 'party_id', v_party.id,
        'debit', v_amount, 'credit', 0));
    if v_recv > 0 then
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'receipt', 'account_id', v_account,
            'money_in', v_recv, 'money_out', 0, 'party_id', v_party.id));
        perform private.post_ledger(ctx, 2, jsonb_build_object('source_type', 'receipt', 'party_id', v_party.id,
            'debit', 0, 'credit', v_recv));
        perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'receipt', 'bill_id', v_bill,
            'amount', v_recv));
    end if;
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'outward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'waste_sale', 'items', 'Waste', 'quantity', v_weight,
        'unit', 'lbs', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'returnable', false));

    return private.result(d || jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id,
            'weight', private.txt(v_weight), 'rate', private.txt(v_rate), 'amount', private.txt(v_amount),
            'sources', v_sources, 'credit_days', v_days::integer, 'due_date', v_due,
            'received_now', private.txt(v_recv), 'received_into', v_account,
            'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'notes', coalesce(d ->> 'notes', '')),
        v_party.id, '{}', '{}');
end $$;

-- Stock Adjustment (PRD Part 6 §3.6) -----------------------------------------------------------------------------------
create function private.doc_stock_adjustment(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_place    text := private.one_of(d, 'place', array['tana_store', 'bana_store', 'grey_cloth', 'waste']);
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
        if v_lot.use <> v_use then
            perform private.block('lot_id', 'is not a lot of this store');
        end if;
        v_keys := jsonb_build_object('lot_id', v_lot.id);
        v_owner := v_lot.owner;
        v_party := v_lot.owner_party_id;
        select coalesce(sum(quantity), 0) into v_system from public.stock_movement
         where place = v_place and lot_id = v_lot.id and owner = v_owner;
    elsif v_place = 'grey_cloth' then
        select * into v_than from public.document
         where id = (d ->> 'than_id')::uuid and doc_type = 'doffing' and status = 'active';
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
            'system', private.txt(v_system), 'counted', private.txt(v_counted), 'difference', private.txt(v_diff),
            'adjust_reason', v_reason),
        null, '{}', '{}');
end $$;

create or replace function private.apply_document(p_type text, ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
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
    end case;
end $$;

-- helpers are for the document functions only
revoke all on function private.waste_groups(text), private.waste_keys(uuid, uuid, text),
    private.doc_waste_sale(jsonb, jsonb), private.doc_stock_adjustment(jsonb, jsonb),
    private.apply_document(text, jsonb, jsonb, jsonb) from public, anon, authenticated;
