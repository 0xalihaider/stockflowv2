-- P7-17 (brought forward to close P5-43): Job Work Delivery and the conversion bill (PRD Part 7 §4.3, F-19, F-21).
-- Keep in step with JobWorkDelivery in src/stockflow/services/ops/inventory.py (tests/test_parity_sql.py).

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
        when 'job_work_delivery' then 'sales.job_work_delivery'
    end
$$;


create function private.doc_job_work_delivery(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order    public.document;
    v_party    public.party;
    v_quality  public.quality;
    v_rate     numeric;
    v_unit     text := private.setting('pick_rate_unit');
    v_line     jsonb;
    v_than     public.document;
    v_meters   numeric;
    v_total    numeric := 0;
    v_lines    jsonb := '[]';
    v_uses     text[];
    v_seen     uuid[] := '{}';
    v_picks    numeric;
    v_amount   numeric;
    v_days     numeric;
    v_due      date;
    n          integer := 0;
begin
    select * into v_order from public.document
     where id = (d ->> 'order_id')::uuid and doc_type = 'job_order' and status = 'active';
    if not found then
        perform private.block('order_id', 'not found');
    end if;
    if coalesce((v_order.data ->> 'closed')::boolean, false) then
        perform private.block('order_id', 'is closed');
    end if;
    v_party := private.need_party(v_order.party_id::text, array['Job Work Client']);
    v_quality := private.need_quality(v_order.data ->> 'quality_id');
    v_rate := coalesce(nullif(v_order.data ->> 'rate', '')::numeric, 0);
    if v_rate <= 0 then
        perform private.block('order_id', 'has no conversion rate');
    end if;
    v_uses := array['order:' || v_order.id::text];
    for v_line in select * from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        select * into v_than from public.document
         where id = (v_line ->> 'than_id')::uuid and doc_type = 'doffing' and status = 'active';
        if not found then
            perform private.block('lines', 'than not found');
        end if;
        if v_than.id = any (v_seen) then
            perform private.block('lines', 'the same than twice');
        end if;
        v_seen := v_seen || v_than.id;
        if v_than.data ->> 'owner' <> 'client' or (v_than.data ->> 'owner_party_id')::uuid <> v_party.id then
            perform private.block('lines', v_than.doc_no || ' is not this client''s cloth');
        end if;
        if (v_than.data ->> 'quality_id')::uuid <> v_quality.id then
            perform private.block('lines', v_than.doc_no || ' is a different quality from the order');
        end if;
        select coalesce(sum(quantity), 0) into v_meters from public.stock_movement
         where place = 'grey_cloth' and than_id = v_than.id and owner = 'client';
        if v_meters <= 0 then
            perform private.block('lines', v_than.doc_no || ' has no cloth in stock');
        end if;
        n := n + 1;
        v_total := v_total + v_meters;
        v_lines := v_lines || jsonb_build_object('than_id', v_than.id, 'meters', private.txt(v_meters));
        v_uses := v_uses || ('than:' || v_than.id::text);
        perform private.movement(ctx, n, 'delivery', 'grey_cloth', -v_meters, 'm',
                                 private.owner_of('client', v_party.id),
                                 jsonb_build_object('than_id', v_than.id, 'quality_id', v_quality.id,
                                                    'grade', v_than.data ->> 'grade'));
    end loop;
    if n = 0 then
        perform private.block('lines', 'add at least one than');
    end if;
    v_picks := v_total * case v_unit when 'yard' then 1.0936 else 1 end * v_quality.ppi;
    v_amount := round(v_picks * v_rate, 6);
    v_days := private.num(d, 'credit_days', v_party.credit_days, false);
    v_due := (ctx ->> 'date')::date + v_days::integer;
    perform private.post_bill(ctx, 1, jsonb_build_object('source_type', 'job_work_delivery', 'direction', 'receivable',
        'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_amount));
    perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'conversion_bill', 'party_id', v_party.id,
        'debit', v_amount, 'credit', 0));
    perform private.post_gatepass(ctx, 1, jsonb_build_object('direction', 'outward', 'party_id', v_party.id,
        'gatepass_no', d ->> 'gatepass_no', 'source_type', 'job_work_delivery', 'items', 'Grey cloth',
        'quantity', v_total, 'unit', 'm', 'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'returnable', false));
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'order_id', v_order.id, 'party_id', v_party.id,
            'quality_id', v_quality.id, 'lines', v_lines, 'meters', private.txt(v_total),
            'ppi', private.txt(v_quality.ppi), 'picks', private.txt(v_picks), 'rate', private.txt(v_rate),
            'amount', private.txt(v_amount), 'credit_days', v_days::integer, 'due_date', v_due,
            'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'notes', coalesce(d ->> 'notes', ''),
            'gatepass_no', d ->> 'gatepass_no'),
        v_party.id, v_uses, '{}');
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
        when 'job_work_delivery' then return private.doc_job_work_delivery(ctx, d);
    end case;
end $$;


revoke all on function private.doc_job_work_delivery(jsonb, jsonb),
    private.apply_document(text, jsonb, jsonb, jsonb) from public, anon, authenticated;
