-- OP-14 and OP-15 (PRD v3 Part 6 §2.10, Part 18; BR-30, BR-36, INV-R2 to R4, INV-R14, CC-15, CC-22): the Client Yarn
-- Return as a document of sf_save_document, nothing new on a closed Job Work Order, and the Operations integrity
-- checks. Keep in step with services/ops/client_return.py, services/reconciliation.py and local migration 0051.

alter table public.stock_movement
    drop constraint stock_movement_source_type_check,
    add constraint stock_movement_source_type_check check (source_type in ('bora', 'purchase_return', 'sizing_in',
        'sizing_out', 'beam_receipt', 'beam_load', 'beam_transfer', 'beam_finished', 'production', 'bana_issue',
        'doffing', 'process_issue', 'process_receipt', 'inhouse_packing', 'unpack', 'regrade', 'split', 'use_change',
        'sale', 'dispatch', 'return', 'delivery', 'waste_disposal', 'adjustment', 'opening', 'waste_sale',
        'client_return'));

insert into public.field_def (key, required, has_default, flag, system) values
    ('client_yarn_return.doc_no', false, false, null, true),
    ('client_yarn_return.date', false, false, null, true),
    ('client_yarn_return.status', false, false, null, true),
    ('client_yarn_return.created_by', false, false, null, true),
    ('client_yarn_return.order_id', true, false, null, false),
    ('client_yarn_return.party_id', false, false, null, false),
    ('client_yarn_return.lot_id', true, false, null, false),
    ('client_yarn_return.lbs', true, false, null, false),
    ('client_yarn_return.return_reason', true, false, null, false),
    ('client_yarn_return.vehicle_no', false, false, null, false);

create or replace function private.need_order(p_order text, p_owner text, p_party uuid) returns void
language plpgsql stable set search_path = '' as $$
declare
    v_order public.document;
begin
    if p_order is null then
        return;
    end if;
    select * into v_order from public.document
     where id = p_order::uuid and doc_type = 'job_order' and status = 'active'
       and party_id = p_party and p_owner = 'client';
    if not found then
        raise exception 'order_id: is not this client''s order';
    end if;
    if coalesce((v_order.data ->> 'closed')::boolean, false) then  -- BR-30
        perform private.block('order_id', v_order.doc_no || ' is closed');
    end if;
end $$;

create function private.open_order(p_order text, p_field text) returns public.document
language plpgsql stable security definer set search_path = '' as $$
declare
    v_order public.document;
begin
    select * into v_order from public.document
     where id = nullif(p_order, '')::uuid and doc_type = 'job_order' and status = 'active';
    if not found then
        perform private.block(p_field, 'not found');
    end if;
    if coalesce((v_order.data ->> 'closed')::boolean, false) then
        perform private.block(p_field, v_order.doc_no || ' is closed');
    end if;
    return v_order;
end $$;

create function private.doc_client_yarn_return(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_order  public.document;
    v_lot    record;
    v_lbs    numeric;
    v_have   numeric;
    v_left   numeric;
    v_take   numeric;
    v_who    jsonb;
    v_reason text := btrim(coalesce(d ->> 'return_reason', ''));
    v_place  text;
    n        integer := 0;
begin
    v_order := private.open_order(d ->> 'order_id', 'order_id');
    select * into v_lot from private.yarn_lot
     where id = nullif(d ->> 'lot_id', '')::uuid and order_id = v_order.id::text;
    if not found then
        perform private.block('lot_id', 'choose a yarn lot of this Job Work Order');
    end if;
    v_lbs := private.num(d, 'lbs', null, true);
    select coalesce(sum(quantity), 0) into v_have from public.stock_movement
     where place in ('tana_store', 'bana_store') and lot_id = v_lot.id and owner = 'client';
    if v_lbs > v_have then
        perform private.block('lbs', format('only %s lbs of lot %s are in store', private.txt(v_have), v_lot.lot_no));
    end if;
    if v_reason = '' then
        perform private.block('return_reason', 'required');
    end if;

    v_who := private.owner_of('client', v_order.party_id);
    v_left := v_lbs;
    foreach v_place in array case v_lot.use when 'Tana' then array['tana_store', 'bana_store']
                                            else array['bana_store', 'tana_store'] end loop
        select least(v_left, coalesce(sum(quantity), 0)) into v_take from public.stock_movement
         where place = v_place and lot_id = v_lot.id and owner = 'client';
        if v_take > 0 then
            n := n + 1;
            perform private.movement(ctx, n, 'client_return', v_place, -v_take, 'lbs', v_who,
                                     jsonb_build_object('lot_id', v_lot.id));
            v_left := v_left - v_take;
        end if;
    end loop;

    return private.result(jsonb_build_object('date', ctx ->> 'date', 'order_id', v_order.id,
            'party_id', v_order.party_id, 'lot_id', v_lot.id, 'lot_no', v_lot.lot_no, 'lbs', private.txt(v_lbs),
            'return_reason', v_reason, 'vehicle_no', btrim(coalesce(d ->> 'vehicle_no', ''))),
        v_order.party_id, array['lot:' || v_lot.id, 'order:' || v_order.id], '{}');
end $$;

-- INV-R2: yarn sent = yarn in beams + returned + wastage, and nothing is left at the sizing unit
create function private.check_sizing_closed() returns jsonb
language sql stable set search_path = '' as $$
    with s as (
        select o.id, i.doc_no, o.weight::numeric as sent,
               coalesce((select sum((select coalesce(sum((b.value ->> 'yarn_lbs')::numeric), 0)
                                       from jsonb_array_elements(r.data -> 'beams_in') b)
                                    + (r.data ->> 'returned')::numeric + coalesce((r.data ->> 'wastage')::numeric, 0))
                           from public.document r
                          where r.doc_type = 'sizing_output' and r.status = 'active'
                            and r.data ->> 'input_id' = o.id::text), 0) as received,
               coalesce((select sum(m.quantity) from public.stock_movement m
                          where m.place = 'at_sizing' and m.sizing_input_id = o.id), 0) as at_unit
          from private.sizing_order o join public.document i on i.id = o.id
         where o.closed)
    select coalesce(jsonb_agg(private.finding('INV-R2',
        format('%s: yarn sent is not yarn in beams, returned and wastage', doc_no),
        private.records('document', id::text, doc_no),
        format('sent %s lbs, accounted %s lbs, %s lbs at sizing', sent, received, at_unit), sent - received)), '[]')
      from s where sent <> received or at_unit <> 0
$$;

-- INV-R3: no bana is left on a finished beam
create function private.check_bana_beam() returns jsonb
language sql stable set search_path = '' as $$
    with s as (
        select m.beam_id, sum(m.quantity) as total from public.stock_movement m
         where m.place = 'on_loom_bana' and m.beam_id in (select l.beam_id from private.beam_load l where l.finished)
         group by m.beam_id having sum(m.quantity) <> 0)
    select coalesce(jsonb_agg(private.finding('INV-R3',
        format('beam %s: bana issued is not bana in the cloth and wastage', coalesce(private.beam_no(beam_id),
                                                                                   beam_id::text)),
        private.records('beam', beam_id::text, private.beam_no(beam_id)),
        format('%s lbs left', total), total)), '[]')
      from s
$$;

-- INV-R4: the whole length of a finished beam went onto the loom and left it
create function private.check_finished_beam() returns jsonb
language sql stable set search_path = '' as $$
    with s as (
        select l.beam_id, b.beam_no, b.length::numeric as length,
               coalesce((select sum(m.quantity) from public.stock_movement m
                          where m.place = 'on_loom' and m.source_type = 'beam_load' and m.beam_id = l.beam_id), 0)
                   as loaded,
               coalesce((select sum(m.quantity) from public.stock_movement m
                          where m.place = 'on_loom' and m.beam_id = l.beam_id), 0) as remaining
          from private.beam_load l join private.beam b on b.id = l.beam_id
         where l.finished)
    select coalesce(jsonb_agg(private.finding('INV-R4',
        format('beam %s: its length is not all tana used and beam end', beam_no),
        private.records('beam', beam_id::text, beam_no),
        format('length %s m, loaded %s m, %s m left', length, loaded, remaining),
        loaded - length - remaining)), '[]')
      from s where loaded <> length or remaining <> 0
$$;

-- INV-R14, CC-15
create function private.check_doffing_production() returns jsonb
language sql stable set search_path = '' as $$
    select coalesce(jsonb_agg(private.finding('INV-R14',
        format('%s: %s has a doffing but no production entry', t.doc_no, l.loom_no),
        private.records('document', t.id::text, t.doc_no))), '[]')
      from public.document t
      left join public.loom l on l.id = (t.data ->> 'loom_id')::uuid
     where private.feature_on('daily_production') and t.doc_type = 'doffing' and t.status = 'active'
       and not exists (
        select 1 from public.document p
         where p.doc_type = 'production' and p.status = 'active'
           and p.data ->> 'load_id' in (t.data ->> 'load_id', t.data ->> 'prev_load_id')
           and p.doc_date <= t.doc_date
           and p.doc_date >= coalesce((select max(x.doc_date) from public.document x
                                        where x.doc_type = 'doffing' and x.status = 'active'
                                          and x.data ->> 'load_id' = t.data ->> 'load_id'
                                          and x.doc_date < t.doc_date), '-infinity'::date))
$$;

insert into private.integrity_check (position, key, title, fields, fn) values
    (12, 'sizing_closed', 'Closed sizing orders add up',
     array['movement_history.quantity', 'yarn_stock.balance', 'beam_stock.meters_left', 'grey_cloth_stock.meters',
           'waste_stock.balance', 'sizing_output.wastage'], 'check_sizing_closed'),
    (13, 'bana_beam', 'Bana of finished beams is used up',
     array['movement_history.quantity', 'yarn_stock.balance', 'beam_stock.meters_left', 'grey_cloth_stock.meters',
           'waste_stock.balance'], 'check_bana_beam'),
    (14, 'finished_beam', 'Finished beams add up', array['beam_stock.length', 'beam_stock.meters_left'],
     'check_finished_beam'),
    (15, 'doffing_production', 'Doffing has Daily Production', '{}', 'check_doffing_production');

revoke all on function private.need_order(text, text, uuid), private.open_order(text, text),
    private.doc_client_yarn_return(jsonb, jsonb), private.check_sizing_closed(), private.check_bana_beam(),
    private.check_finished_beam(), private.check_doffing_production() from public, anon, authenticated;

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'client_yarn_return' then 'operations.job_work_orders'$b$),
        ('private.doc_feature(text)', $a$case p_type$a$,
         $b$case p_type
        when 'client_yarn_return' then 'job_work'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'direct_beam' then return private.doc_direct_beam(ctx, d);$a$,
         $b$when 'client_yarn_return' then return private.doc_client_yarn_return(ctx, d);
        when 'direct_beam' then return private.doc_direct_beam(ctx, d);$b$),
        -- the yarn comes back: a closed order would hold it
        ('public.sf_save_document(jsonb)', $a$perform private.check_not_negative(v_id);$a$,
         $b$perform private.check_not_negative(v_id);
        if v_type = 'client_yarn_return' and v_action = 'cancel' then
            perform private.open_order(v_old.data ->> 'order_id', 'entry');
        end if;$b$),
        ('private.check_stock_sources()', $a$array['bora', 'purchase_return',$a$,
         $b$array['bora', 'purchase_return', 'client_return',$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
