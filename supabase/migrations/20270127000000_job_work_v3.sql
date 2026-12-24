-- P6R-18 (PRD Part 6 §2.10, Part 4 §4.3; BR-05, BR-30, INV-R7, PD-70): Job Work Orders v3. A per-meter basis and
-- "Processing by us allowed?", no close while the client's yarn or cloth is still here, and the Job work guard.
-- Keep in step with JobOrder, JobWorkDelivery, queries.job_held and domain/features.py.

create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_beams' then 'job_work'
    end
$$;

-- BR-05: with Job work off no entry may post client stock. A cancel's reversal lines still post.
create function private.check_client_stock() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    if not private.feature_on('job_work') then
        raise exception 'FEATURE: job_work is switched off in Feature Control';
    end if;
    return new;
end $$;
revoke all on function private.check_client_stock() from public, anon, authenticated;
create trigger client_stock_needs_job_work before insert on public.stock_movement
    for each row when (new.owner = 'client' and new.reverses_id is null)
    execute function private.check_client_stock();

-- (yarn lbs, woven cloth m) of the client still with us
create function private.job_held(p_order uuid, out yarn numeric, out cloth numeric)
language sql stable security definer set search_path = '' as $$
    with beams as (
        select b.id, b.length, b.yarn_lbs, b.status
          from public.document d
         cross join jsonb_array_elements(d.data -> 'beams_in') x
          join private.beam b on b.id = (x.value ->> 'id')::uuid
         where d.doc_type in ('sizing_output', 'client_beams') and d.status = 'active'
           and d.data ->> 'order_id' = p_order::text
    )
    select round(
        coalesce((select sum(m.quantity) from public.stock_movement m
                   where m.place in ('tana_store', 'bana_store', 'at_sizing')
                     and m.lot_id in (select l.id from private.yarn_lot l where l.order_id = p_order::text)), 0)
        + coalesce((select sum(m.quantity) from public.stock_movement m
                     where m.place = 'on_loom_bana' and m.beam_id in (select id from beams)), 0)
        + coalesce((select sum(case b.status
                when 'Ready' then b.yarn_lbs
                when 'On loom' then greatest(coalesce((select sum(m.quantity) from public.stock_movement m
                        where m.place = 'on_loom' and m.beam_id = b.id), 0), 0) * b.yarn_lbs / b.length
                else 0 end) from beams b), 0), 6),
        coalesce((select sum(m.quantity) from public.stock_movement m
                   where m.place = 'grey_cloth' and m.owner = 'client' and m.than_id in (
                       select t.id from public.document t
                        where t.doc_type = 'doffing' and t.status = 'active'
                          and (t.data ->> 'beam_id')::uuid in (select id from beams))), 0)
$$;
revoke all on function private.job_held(uuid) from public, anon, authenticated;

create or replace function private.doc_job_order(ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_quality public.quality;
    v_closed  boolean := coalesce((d ->> 'closed')::boolean, false);
    v_held    record;
begin
    v_party := private.need_party(d ->> 'party_id', array['Job Work Client']);
    v_quality := private.need_quality(d ->> 'quality_id');
    if p_old is not null and exists (
        select 1 from public.document o, jsonb_array_elements_text(o.uses) u
        where o.status = 'active' and u = 'order:' || (ctx ->> 'source_id'))
       and (p_old ->> 'party_id', p_old ->> 'quality_id') is distinct from (v_party.id::text, v_quality.id::text) then
        perform private.block('party_id', 'yarn or cloth is already recorded on this order');
    end if;
    if v_closed and not coalesce((p_old ->> 'closed')::boolean, false) then  -- BR-30
        select * into v_held from private.job_held((ctx ->> 'source_id')::uuid);
        if v_held.yarn > 0 or v_held.cloth > 0 then
            perform private.block('closed', 'the order still holds ' || private.txt(v_held.yarn)
                || ' lbs of the client''s yarn and ' || private.txt(v_held.cloth) || ' m of cloth not delivered');
        end if;
    end if;
    return private.result(d || jsonb_build_object('meters', private.txt(private.num(d, 'meters', null, true)),
            'rate', private.txt(private.num(d, 'rate', null, false)),
            'wastage_pct', private.txt(private.num(d, 'wastage_pct', private.setting('wastage_pct')::numeric, false)),
            'rate_basis', private.one_of(d, 'rate_basis', array['pick_meter', 'pick_yard', 'meter'],
                                         'pick_' || private.setting('pick_rate_unit')),
            'processing_allowed', coalesce((d ->> 'processing_allowed')::boolean, false),
            'closed', v_closed),
        v_party.id, '{}', array['order:' || (ctx ->> 'source_id')]);
end $$;

create or replace function private.doc_job_work_delivery(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order    public.document;
    v_party    public.party;
    v_quality  public.quality;
    v_rate     numeric;
    v_basis    text;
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
    v_basis := coalesce(nullif(v_order.data ->> 'rate_basis', ''), 'pick_' || private.setting('pick_rate_unit'));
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
    if v_basis <> 'meter' then  -- PD-70: per meter is meters x rate
        v_picks := v_total * case v_basis when 'pick_yard' then 1.0936 else 1 end * v_quality.ppi;
    end if;
    v_amount := round(coalesce(v_picks, v_total) * v_rate, 6);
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
            'rate_basis', v_basis,
            'amount', private.txt(v_amount), 'credit_days', v_days::integer, 'due_date', v_due,
            'vehicle_no', coalesce(d ->> 'vehicle_no', ''), 'notes', coalesce(d ->> 'notes', ''),
            'gatepass_no', d ->> 'gatepass_no'),
        v_party.id, v_uses, '{}');
end $$;
