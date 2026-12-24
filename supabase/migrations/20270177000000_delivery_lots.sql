insert into public.field_def (key, required, has_default, flag, system) values ('job_work_delivery.tax', false, false, null, false)
on conflict (key) do nothing;

-- P7-25, P7-21 (PRD Part 9 §5.5; CC-35, BR-54): Job Work Delivery also takes the client's own cloth that we printed or packed,
-- and the processing charges are the processor bills not yet charged unless an agreed amount is typed.
do $mig$
declare
    s     record;
    v_src text;
begin
    for s in select * from (values
        ('v_than     public.document;',
         $b$v_than     public.document;
    v_lot      record;
    v_place    text;
    v_col      text;
    v_unit     text;
    v_qty      numeric;
    v_owed     numeric;
    v_charged  numeric;
    v_pct      numeric;
    v_tax      numeric;$b$),
        ($a$private.num(d, 'processing_charges', 0, false);$a$, $b$0;$b$),
        ($a$perform private.block('lines', 'than not found');$a$,
         $b$select * into v_lot from private.processed_lot where id = (v_line ->> 'than_id')::uuid;
            if not found or v_lot.owner <> 'client' or v_lot.owner_party_id <> v_party.id
                    or v_lot.order_id <> v_order.id then
                perform private.block('lines', 'choose a than or a lot of this order');
            end if;
            if v_lot.id = any (v_seen) then
                perform private.block('lines', 'the same lot twice');
            end if;
            v_seen := v_seen || v_lot.id;
            v_place := case v_lot.kind when 'fent' then 'fents' else v_lot.kind end;
            v_col := v_lot.kind || '_lot_id';
            v_unit := case v_lot.kind when 'packed' then v_lot.unit else 'm' end;
            execute format('select coalesce(sum(quantity), 0) from public.stock_movement
                             where place = $1 and %I = $2 and owner = ''client''', v_col)
               into v_qty using v_place, v_lot.id;
            if v_qty <= 0 then
                perform private.block('lines', v_lot.lot_no || ' has no cloth in stock');
            end if;
            v_meters := case when v_unit = 'm' then v_qty
                        else round(v_qty * private.meters_per_unit(v_lot.doc_id, v_lot.unit), 6) end;
            v_total := v_total + v_meters;
            v_lines := v_lines || jsonb_build_object('than_id', v_lot.id, 'meters', private.txt(v_meters));
            v_uses := v_uses || (case v_lot.kind when 'printed' then 'plot' when 'packed' then 'klot' else 'flot' end
                                 || ':' || v_lot.id::text);
            n := n + 1;
            perform private.movement(ctx, n, 'delivery', v_place, -v_qty, v_unit, private.owner_of('client', v_party.id),
                jsonb_build_object(v_col, v_lot.id, 'quality_id', v_lot.quality_id, 'grade', v_lot.grade));
            if v_waits then
                n := n + 1;
                perform private.movement(ctx, n, 'delivery', 'sold_awaiting_dispatch', v_qty, v_unit,
                    private.owner_of('client', v_party.id), jsonb_build_object('sale_id', ctx ->> 'source_id',
                        v_col, v_lot.id, 'quality_id', v_lot.quality_id, 'grade', v_lot.grade));
            end if;
            continue;$b$),
        ($a$v_amount := round(coalesce(v_picks, v_total) * v_rate, 6) + v_extra;$a$,
         $b$select coalesce(sum(nullif(r.data ->> 'bill', '')::numeric), 0) into v_owed from public.document r
          where r.doc_type = 'process_receipt' and r.status = 'active'
            and exists (select 1 from jsonb_array_elements(r.data -> 'lots') l where l ->> 'order_id' = v_order.id::text);
        select coalesce(sum(nullif(j.data ->> 'processing_charges', '')::numeric), 0) into v_charged
          from public.document j
         where j.doc_type = 'job_work_delivery' and j.status = 'active' and j.data ->> 'order_id' = v_order.id::text
           and j.id <> (ctx ->> 'source_id')::uuid;
        v_extra := private.num(d, 'processing_charges', greatest(v_owed - v_charged, 0), false);
        v_amount := round(coalesce(v_picks, v_total) * v_rate, 6) + v_extra;
        select coalesce(data ->> 'tax_pct', '0')::numeric into v_pct from public.document
         where id = (ctx ->> 'source_id')::uuid;
        v_pct := coalesce(v_pct, private.setting('sales_tax_pct')::numeric, 0);
        v_tax := round(v_amount * v_pct / 100, 6);
        v_amount := v_amount + v_tax;$b$),
        ($a$'processing_charges', case when v_extra <> 0 then private.txt(v_extra) end,$a$,
         $b$'processing_charges', case when v_extra <> 0 or coalesce(d ->> 'processing_charges', '') <> ''
                                       then private.txt(v_extra) end,
            'tax_pct', case when v_pct <> 0 then private.txt(v_pct) end,
            'tax', case when v_tax <> 0 then private.txt(v_tax) end,$b$)
    ) v(old, new)
    loop
        v_src := pg_get_functiondef('private.doc_job_work_delivery(jsonb,jsonb)'::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception 'private.doc_job_work_delivery is not as expected: %', s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $mig$;
