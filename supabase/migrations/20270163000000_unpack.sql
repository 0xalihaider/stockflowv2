-- PC-12 (PRD v3 Part 7 §3.4; BR-65, INV-15): Unpack / Repack, a document of sf_save_document.
-- Keep in step with services/ops/unpack.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('unpack.doc_no', false, false, null, true),
    ('unpack.date', false, false, null, true),
    ('unpack.status', false, false, null, true),
    ('unpack.created_by', false, false, null, true),
    ('unpack.lot_id', true, false, null, false),
    ('unpack.units', true, false, null, false),
    ('unpack.unpack_reason', true, false, null, false),
    ('unpack.repack', false, false, null, false),
    ('unpack.piece_length_m', false, false, null, false),
    ('unpack.pieces', false, false, null, false),
    ('unpack.fents', false, false, null, false),
    ('unpack.material_cost', false, false, null, false),
    ('unpack.employee_id', false, false, null, false),
    ('unpack.notes', false, false, null, false),
    ('unpack.lot_no', false, false, null, false),
    ('unpack.unit', false, false, null, false),
    ('unpack.meters', false, false, null, false),
    ('unpack.quality_id', false, false, null, false),
    ('unpack.owner', false, false, null, false),
    ('unpack.loss', false, false, null, false),
    ('unpack.cost_per_unit', false, false, null, false),
    ('unpack.cost_per_meter', false, false, null, false);

create function private.meters_per_unit(p_doc uuid, p_unit text) returns numeric
language plpgsql stable security definer set search_path = '' as $$
declare
    v_data jsonb;
    v_spec public.packing_spec;
begin
    select data into v_data from public.document where id = p_doc;
    if nullif(v_data ->> 'piece_length_m', '') is not null then
        return (v_data ->> 'piece_length_m')::numeric
            * coalesce(nullif(v_data ->> 'pieces_per_unit', '')::numeric, 1);
    end if;
    select * into v_spec from public.packing_spec where id = nullif(v_data ->> 'packing_spec_id', '')::uuid;
    if not found then
        perform private.block('packing_spec_id', 'choose the packing spec: it says how long a piece is');
    end if;
    return v_spec.piece_length_m
        * case when p_unit <> 'pcs' then v_spec.pieces_per_pack else 1 end
        * case when p_unit in ('carton', 'bale') then coalesce(v_spec.packs_per_carton, 1) else 1 end;
end $$;

create function private.doc_unpack(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    v_id       uuid := (ctx ->> 'source_id')::uuid;
    v_lot      record;
    v_reason   text := btrim(coalesce(d ->> 'unpack_reason', ''));
    v_units    numeric;
    v_have     numeric;
    v_per      numeric;
    v_meters   numeric;
    v_cost     numeric;
    v_repack   boolean := coalesce((d ->> 'repack')::boolean, false);
    v_length   numeric := 0;
    v_pieces   numeric := 0;
    v_fents    numeric := 0;
    v_material numeric := 0;
    v_loss     numeric := 0;
    v_out_m    numeric;
    v_per_m    numeric;
    v_line     jsonb;
    v_packers  jsonb := '[]';
    v_packed   numeric := 0;
    v_worker   uuid;
    v_who_is   record;
    v_rate     numeric;
    v_qty      numeric;
    v_wanted   jsonb := '[]';
    v_returns  jsonb := '[]';
    v_left     numeric;
    v_part     numeric;
    v_than     public.document;
    v_given    jsonb := coalesce(d -> 'lots', '[]');
    v_lots     jsonb := '[]';
    v_kept     jsonb;
    v_name     text;
    v_made     text[];
    v_who      jsonb;
    v_uses     text[];
    v_creates  text[] := '{}';
    n          integer := 0;
begin
    select * into v_lot from private.processed_lot
     where id = nullif(d ->> 'lot_id', '')::uuid and kind = 'packed';
    if not found then
        perform private.block('lot_id', 'choose a packed lot');
    end if;
    if v_lot.doc_date > v_on then
        perform private.block('date', format('is before %s was made', v_lot.lot_no));
    end if;
    if v_reason = '' then
        perform private.block('unpack_reason', 'required');
    end if;
    v_units := private.num(d, 'units', null, true);
    if v_units <> trunc(v_units) then
        perform private.block('units', 'whole numbers only');
    end if;
    select coalesce(sum(quantity), 0) into v_have from public.stock_movement
     where place = 'packed' and packed_lot_id = v_lot.id and owner = v_lot.owner;
    if v_units > v_have then
        perform private.block('units', format('%s has only %s %s', v_lot.lot_no, private.txt(v_have), v_lot.unit));
    end if;
    v_per := private.meters_per_unit(v_lot.doc_id, v_lot.unit);
    v_meters := round(v_units * v_per, 6);
    v_cost := round(v_lot.cost_per_unit * v_units, 6);
    v_uses := array['klot:' || v_lot.id];

    if v_repack then
        v_length := private.num(d, 'piece_length_m', null, true);
        v_pieces := private.num(d, 'pieces', 0, false);
        if v_pieces <> trunc(v_pieces) then
            perform private.block('pieces', 'whole numbers only');
        end if;
        v_fents := private.num(d, 'fents', 0, false);
        v_material := private.num(d, 'material_cost', 0, false);
        v_out_m := round(v_pieces * v_length, 6) + v_fents;
        if v_out_m = 0 then
            perform private.block('pieces', 'enter the pieces packed or the fents');
        end if;
        v_loss := v_meters - v_out_m;
        if v_loss < 0 then
            perform private.block('pieces', format('the pieces and fents need more than the %s m opened',
                private.txt(v_meters)));
        end if;
        v_per_m := round((v_cost + v_material) / v_out_m, 6);
        for v_line in select value from jsonb_array_elements(coalesce(d -> 'packers', '[]')) loop
            v_worker := nullif(v_line ->> 'employee_id', '')::uuid;
            if not exists (select 1 from public.employee where id = v_worker and active) then
                perform private.block('packers', 'choose an active employee');
            end if;
            if exists (select 1 from jsonb_array_elements(v_packers) x
                        where x.value ->> 'employee_id' = v_worker::text) then
                perform private.block('packers', 'a worker is listed twice');
            end if;
            v_qty := private.num(v_line, 'pieces', null, true);
            if v_qty <> trunc(v_qty) then
                perform private.block('packers', 'whole numbers only');
            end if;
            v_packed := v_packed + v_qty;
            v_packers := v_packers || jsonb_build_object('employee_id', v_worker, 'pieces', private.txt(v_qty));
            if private.feature_on('contract_pay') then
                select * into v_who_is from private.contract_worker(v_worker, v_on);
                if found and coalesce(v_who_is.basis, 'piece') = 'piece' then
                    v_rate := private.worker_rate(v_worker, v_who_is.job, 'piece', v_on, v_lot.quality_id, null, null);
                    if v_rate is null and v_who_is.basis = 'piece' then
                        perform private.no_rate('packers', v_who_is.name, v_who_is.job, v_on, v_lot.quality_id, null);
                    end if;
                    if v_rate is not null then
                        v_wanted := v_wanted || jsonb_build_object('employee_id', v_worker,
                            'amount', round(v_qty * v_rate, 6), 'quantity', v_qty, 'rate', v_rate);
                    end if;
                end if;
            end if;
        end loop;
        if v_packed > v_pieces then
            perform private.block('packers', format('the packers have %s pieces, only %s were packed',
                private.txt(v_packed), private.txt(v_pieces)));
        end if;
        v_made := array['packed', 'fent'];
    else
        v_per_m := round(v_cost / v_meters, 6);
        if v_lot.design_id is not null
           or (select doc_type from public.document where id = v_lot.doc_id) <> 'inhouse_packing'
           or exists (select 1 from jsonb_array_elements(v_lot.sources) x where not x.value ? 'than_id') then
            v_made := array['printed'];
        else  -- packed straight from grey: the meters go back to the thans they came from
            v_made := '{}';
            v_left := v_meters;
            for v_line in select value from jsonb_array_elements(v_lot.sources) loop
                select v_left, (v_line ->> 'meters')::numeric - coalesce(sum((r.value ->> 'meters')::numeric), 0)
                  into v_left, v_part
                  from public.document o, jsonb_array_elements(coalesce(o.data -> 'returns', '[]')) r
                 where o.doc_type = 'unpack' and o.status = 'active' and o.id <> v_id
                   and o.data ->> 'lot_id' = v_lot.id::text and r.value ->> 'than_id' = v_line ->> 'than_id';
                v_part := least(v_left, v_part);
                if v_part > 0 then
                    select * into v_than from public.document
                     where id = (v_line ->> 'than_id')::uuid and doc_type = 'doffing' and status = 'active';
                    if not found then
                        perform private.block('lot_id', 'a than of this lot is no longer there');
                    end if;
                    v_returns := v_returns || jsonb_build_object('than_id', v_than.id, 'meters', private.txt(v_part),
                        'quality_id', v_than.data ->> 'quality_id', 'grade', v_than.data ->> 'grade');
                    v_uses := v_uses || ('than:' || v_than.id);
                    v_left := v_left - v_part;
                end if;
            end loop;
            if v_left > 0 then
                perform private.block('units', 'more meters than the lot took from its thans');
            end if;
        end if;
    end if;

    foreach v_name in array v_made loop
        v_qty := case v_name when 'printed' then v_meters when 'packed' then v_pieces else v_fents end;
        continue when v_qty = 0;
        select value into v_kept from jsonb_array_elements(v_given) where value ->> 'kind' = v_name;
        if v_kept ->> 'id' is null or coalesce(v_kept ->> 'lot_no', '') = '' then
            perform private.block('units', 'the lot has no number; save the entry again');
        end if;
        if exists (select 1 from private.processed_lot p
                    where lower(p.lot_no) = lower(v_kept ->> 'lot_no') or p.id = (v_kept ->> 'id')::uuid) then
            perform private.block('units', format('lot %s is already used', v_kept ->> 'lot_no'));
        end if;
        v_lots := v_lots || jsonb_build_object('id', v_kept ->> 'id', 'lot_no', v_kept ->> 'lot_no', 'kind', v_name,
            'quality_id', v_lot.quality_id, 'design_id', v_lot.design_id,
            'colour_way', coalesce(v_lot.colour_way, ''),
            'grade', case v_name when 'printed' then v_lot.grade when 'packed' then 'A' else 'Fent' end,
            'owner', v_lot.owner, 'owner_party_id', v_lot.owner_party_id, 'order_id', v_lot.order_id,
            'quantity', private.txt(v_qty), 'unit', case v_name when 'packed' then 'pcs' else 'm' end,
            'cost_per_unit', private.txt(case v_name when 'packed' then round(v_per_m * v_length, 6)
                                         else v_per_m end),
            'sources', jsonb_build_array(jsonb_build_object('packed_lot_id', v_lot.id,
                                                            'meters', private.txt(v_meters))));
        v_creates := v_creates || (case v_name when 'printed' then 'plot:' when 'packed' then 'klot:'
                                   else 'flot:' end || (v_kept ->> 'id'));
    end loop;

    v_who := private.owner_of(v_lot.owner, v_lot.owner_party_id);
    n := n + 1;
    perform private.movement(ctx, n, 'unpack', 'packed', -v_units, v_lot.unit, v_who,
        jsonb_strip_nulls(jsonb_build_object('packed_lot_id', v_lot.id, 'quality_id', v_lot.quality_id,
            'grade', v_lot.grade, 'design_id', v_lot.design_id)));
    for v_line in select value from jsonb_array_elements(v_returns) loop
        n := n + 1;
        perform private.movement(ctx, n, 'unpack', 'grey_cloth', (v_line ->> 'meters')::numeric, 'm', v_who,
            jsonb_build_object('than_id', v_line ->> 'than_id', 'quality_id', v_line ->> 'quality_id',
                'grade', v_line ->> 'grade'));
    end loop;
    for v_kept in select value from jsonb_array_elements(v_lots) loop
        n := n + 1;
        perform private.movement(ctx, n, 'unpack',
            case v_kept ->> 'kind' when 'fent' then 'fents' else v_kept ->> 'kind' end,
            (v_kept ->> 'quantity')::numeric, v_kept ->> 'unit', v_who,
            jsonb_strip_nulls(jsonb_build_object((v_kept ->> 'kind') || '_lot_id', v_kept ->> 'id',
                'quality_id', v_kept ->> 'quality_id', 'grade', v_kept ->> 'grade',
                'design_id', v_kept ->> 'design_id')));
    end loop;
    if v_repack and private.feature_on('contract_pay') then
        perform private.settle_earnings(ctx, 0, 'unpack', v_id, ctx ->> 'source_no', v_wanted);
    end if;

    return private.result(
        jsonb_build_object('date', ctx ->> 'date', 'lot_id', v_lot.id, 'lot_no', v_lot.lot_no,
            'units', private.txt(v_units), 'unit', v_lot.unit, 'meters', private.txt(v_meters),
            'repack', v_repack, 'unpack_reason', v_reason,
            'piece_length_m', case when v_repack then private.txt(v_length) end,
            'pieces', private.txt(v_pieces), 'fents', private.txt(v_fents),
            'material_cost', private.txt(v_material), 'loss', private.txt(v_loss),
            'cost_per_meter', private.txt(v_per_m),
            'cost_per_unit', case when v_repack then private.txt(v_per_m * v_length) end,
            'packers', v_packers, 'notes', btrim(coalesce(d ->> 'notes', '')), 'quality_id', v_lot.quality_id,
            'owner', v_lot.owner, 'owner_party_id', v_lot.owner_party_id, 'returns', v_returns, 'lots', v_lots),
        null, v_uses, v_creates);
end $$;

revoke all on function private.meters_per_unit(uuid, text), private.doc_unpack(jsonb, jsonb)
    from public, anon, authenticated;

create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_yarn_return' then 'job_work'
        when 'process_issue' then 'processing'
        when 'process_receipt' then 'processing'
        when 'inhouse_packing' then 'in_house_packing'
        when 'unpack' then 'processing'
        when 'client_beams' then 'job_work'
        when 'direct_beam' then 'direct_beam_receipt'
        when 'waste_sale' then 'legacy_waste_sale'
        when 'earning_adjustment' then 'contract_pay'
        when 'attendance' then 'attendance_register'
        when 'contract_sheet' then 'contract_pay'
    end
$$;

do $$
declare
    s record;
    f record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'unpack' then 'processing.unpack'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'unpack' then return private.doc_unpack(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
    -- INV-R5: processing and packing move grey cloth too
    v_src := pg_get_functiondef('private.check_stock_sources()'::regprocedure);
    execute replace(v_src, $a$array['doffing', 'sale', 'return', 'delivery', 'adjustment']),$a$,
        $b$array['doffing', 'sale', 'return', 'delivery', 'adjustment', 'process_issue', 'process_receipt',
               'inhouse_packing', 'unpack']),$b$);
    for f in select p.oid from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace
              where ns.nspname in ('private', 'public') and p.prokind = 'f'
                and p.prosrc like '%''production'', ''inhouse_packing'')%' loop
        execute replace(pg_get_functiondef(f.oid), $a$'production', 'inhouse_packing')$a$,
                        $b$'production', 'inhouse_packing', 'unpack')$b$);
    end loop;
end $$;
