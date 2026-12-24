-- PC-10 (PRD v3 Part 7 §3.3; BR-64, FIN-63, INV-15): In-house Packing (IP-), a document of sf_save_document.
-- Keep in step with services/ops/packing.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('inhouse_packing.doc_no', false, false, null, true),
    ('inhouse_packing.date', false, false, null, true),
    ('inhouse_packing.status', false, false, null, true),
    ('inhouse_packing.created_by', false, false, null, true),
    ('inhouse_packing.item_id', true, false, null, false),
    ('inhouse_packing.meters', true, true, null, false),
    ('inhouse_packing.packing_spec_id', false, false, null, false),
    ('inhouse_packing.piece_length_m', true, true, null, false),
    ('inhouse_packing.pieces_per_pack', true, true, null, false),
    ('inhouse_packing.pieces', false, false, null, false),
    ('inhouse_packing.output_unit', false, false, null, false),
    ('inhouse_packing.pieces_per_unit', false, false, null, false),
    ('inhouse_packing.fents', true, true, null, false),
    ('inhouse_packing.material_cost', false, false, null, false),
    ('inhouse_packing.employee_id', false, false, null, false),
    ('inhouse_packing.carton_nos', false, false, null, false),
    ('inhouse_packing.notes', false, false, null, false),
    ('inhouse_packing.item_no', false, false, null, false),
    ('inhouse_packing.stage', false, false, null, false),
    ('inhouse_packing.quality_id', false, false, null, false),
    ('inhouse_packing.grade', false, false, null, false),
    ('inhouse_packing.owner', false, false, null, false),
    ('inhouse_packing.meters_used', false, false, null, false),
    ('inhouse_packing.loss', false, false, null, false),
    ('inhouse_packing.cost', false, false, null, false),
    ('inhouse_packing.cloth_cost', false, false, null, false),
    ('inhouse_packing.cost_per_unit', false, false, null, false),
    ('inhouse_packing.cost_per_meter', false, false, null, false);

update public.app_setting set value = value || '["material_cost"]'::jsonb
 where key = 'cost_fields' and not value ? 'material_cost';

create function private.doc_inhouse_packing(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on        date := (ctx ->> 'date')::date;
    v_id        uuid := (ctx ->> 'source_id')::uuid;
    v_spec      public.packing_spec;
    v_than      public.document;
    v_order     public.document;
    v_lot       record;
    v_line      jsonb;
    v_lines     jsonb := '[]';
    v_item      uuid;
    v_stage     text;
    v_no        text;
    v_made      date;
    v_quality   uuid;
    v_grade     text;
    v_owner     text;
    v_owner_party uuid;
    v_design    uuid;
    v_colour    text;
    v_order_id  text;
    v_have      numeric;
    v_qty       numeric;
    v_cost      numeric;
    v_kind      jsonb;   -- quality, owner, design and colour way: one per entry
    v_first     jsonb;
    v_uses      text[] := '{}';
    v_creates   text[] := '{}';
    v_length    numeric;
    v_per_pack  numeric;
    v_out_unit  text := coalesce(nullif(d ->> 'output_unit', ''), 'pcs');
    v_per_unit  numeric := 1;
    v_units     numeric;
    v_pieces    numeric := private.num(d, 'pieces', 0, false);
    v_fents     numeric := private.num(d, 'fents', 0, false);
    v_material  numeric := private.num(d, 'material_cost', 0, false);
    v_consumed  numeric := 0;
    v_used      numeric;
    v_out_m     numeric;
    v_loss      numeric;
    v_cloth     numeric := 0;
    v_known     boolean := true;
    v_per_m     numeric;
    v_packers   jsonb := '[]';
    v_packed    numeric := 0;
    v_worker    uuid;
    v_who_is    record;
    v_rate      numeric;
    v_wanted    jsonb := '[]';
    v_given     jsonb := coalesce(d -> 'lots', '[]');
    v_lots      jsonb := '[]';
    v_kept      jsonb;
    v_sources   jsonb;
    v_name      text;
    v_who       jsonb;
    n           integer := 0;
begin
    if nullif(d ->> 'packing_spec_id', '') is not null then
        select * into v_spec from public.packing_spec where id = (d ->> 'packing_spec_id')::uuid and active;
        if not found then
            perform private.block('packing_spec_id', 'choose an active packing spec');
        end if;
    end if;
    v_length := private.num(d, 'piece_length_m', v_spec.piece_length_m, true);
    v_per_pack := private.num(d, 'pieces_per_pack', coalesce(v_spec.pieces_per_pack, 1), true);
    if v_pieces <> trunc(v_pieces) or v_per_pack <> trunc(v_per_pack) then
        perform private.block('pieces', 'whole numbers only');
    end if;
    if v_out_unit <> 'pcs' then
        if v_out_unit not in ('pack', 'carton', 'bale') then
            perform private.block('output_unit', 'choose pieces, packs, cartons or bales');
        end if;
        if not private.feature_on('multi_unit_packed') then
            perform private.block('output_unit', 'Multi-unit packed goods is switched off');
        end if;
        v_per_unit := v_per_pack;
        if v_out_unit <> 'pack' then
            if coalesce(v_spec.packs_per_carton, 0) = 0 then
                perform private.block('packing_spec_id',
                    'choose a packing spec that says how many packs a carton holds');
            end if;
            v_per_unit := v_per_pack * v_spec.packs_per_carton;
        end if;
    end if;
    v_units := v_pieces / v_per_unit;
    if v_units <> trunc(v_units) then
        perform private.block('pieces', format('do not make whole %s: %s pieces each', v_out_unit,
            private.txt(v_per_unit)));
    end if;

    for v_line in select value from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        v_item := nullif(v_line ->> 'item_id', '')::uuid;
        if v_item is null then
            perform private.block('item_id', 'choose a than or a printed lot');
        end if;
        if exists (select 1 from jsonb_array_elements(v_lines) x where x.value ->> 'item_id' = v_item::text) then
            perform private.block('item_id', 'is on the list twice');
        end if;
        v_order_id := null;
        v_design := null;
        v_colour := '';
        v_cost := null;
        select * into v_than from public.document where id = v_item and doc_type = 'doffing' and status = 'active';
        if found then
            v_stage := 'Grey';
            v_no := v_than.doc_no;
            v_made := v_than.doc_date;
            v_quality := (v_than.data ->> 'quality_id')::uuid;
            v_grade := v_than.data ->> 'grade';
            v_owner := v_than.data ->> 'owner';
            v_owner_party := (v_than.data ->> 'owner_party_id')::uuid;
            v_cost := (v_than.data ->> 'cost')::numeric;
            select coalesce(sum(quantity), 0) into v_have from public.stock_movement
             where place = 'grey_cloth' and than_id = v_item and owner = v_owner;
            if v_owner = 'client' then
                select x.data ->> 'order_id' into v_order_id
                  from public.document x, jsonb_array_elements(x.data -> 'beams_in') b
                 where x.doc_type in ('sizing_output', 'client_beams', 'direct_beam') and x.status = 'active'
                   and b.value ->> 'id' = v_than.data ->> 'beam_id';
            end if;
        else
            select * into v_lot from private.processed_lot where id = v_item and kind = 'printed';
            if not found then
                perform private.block('item_id', 'choose a than or a printed lot');
            end if;
            v_stage := 'Printed';
            v_no := v_lot.lot_no;
            v_made := v_lot.doc_date;
            v_quality := v_lot.quality_id;
            v_grade := v_lot.grade;
            v_owner := v_lot.owner;
            v_owner_party := v_lot.owner_party_id;
            v_design := v_lot.design_id;
            v_colour := coalesce(v_lot.colour_way, '');
            v_order_id := v_lot.order_id::text;
            select coalesce(sum(quantity), 0) into v_have from public.stock_movement
             where place = 'printed' and printed_lot_id = v_item and owner = v_owner;
        end if;
        if v_made > v_on then
            perform private.block('date', format('is before %s was made', v_no));
        end if;
        if v_have <= 0 then
            perform private.block('item_id', v_no || ' is not in stock');
        end if;
        v_qty := private.num(v_line, 'meters', v_have, true);
        if v_qty > v_have then
            perform private.block('meters', format('%s has only %s m', v_no, private.txt(v_have)));
        end if;
        if v_stage = 'Grey' and v_qty <> v_have then
            perform private.block('meters', v_no || ' is packed whole: split the than first (Than Tools)');
        end if;
        if v_stage = 'Printed' then
            v_cost := round((v_lot.cost_per_unit) * v_qty, 6);
        end if;
        if v_owner = 'client' then
            select * into v_order from public.document
             where id = nullif(v_order_id, '')::uuid and doc_type = 'job_order' and status = 'active';
            if not found or not coalesce((v_order.data ->> 'processing_allowed')::boolean, false) then
                perform private.block('item_id', v_no || ': its Job Work Order does not allow processing');
            end if;
            if coalesce((v_order.data ->> 'closed')::boolean, false) then
                perform private.block('item_id', v_order.doc_no || ' is closed');
            end if;
            v_uses := v_uses || ('order:' || v_order_id);
        else
            v_order_id := null;
        end if;
        v_first := coalesce(v_first, jsonb_build_object('quality_id', v_quality, 'owner', v_owner,
            'owner_party_id', v_owner_party, 'order_id', v_order_id, 'design_id', v_design, 'colour_way', v_colour));
        v_kind := jsonb_build_object('quality_id', v_quality, 'owner', v_owner, 'owner_party_id', v_owner_party,
            'order_id', v_order_id, 'design_id', v_design, 'colour_way', v_colour);
        if v_kind <> v_first then
            perform private.block('lines', 'one entry packs one quality, owner, design and colour way');
        end if;
        v_lines := v_lines || jsonb_build_object('item_id', v_item, 'item_no', v_no, 'stage', v_stage,
            'quality_id', v_quality, 'grade', v_grade, 'meters', private.txt(v_qty), 'cost', private.txt(v_cost));
        v_uses := v_uses || (case v_stage when 'Grey' then 'than:' else 'plot:' end || v_item);
        v_consumed := v_consumed + v_qty;
        v_known := v_known and v_cost is not null;
        v_cloth := v_cloth + coalesce(v_cost, 0);
    end loop;
    if v_lines = '[]' then
        perform private.block('lines', 'choose the cloth to pack');
    end if;

    v_used := round(v_pieces * v_length, 6);
    v_out_m := v_used + v_fents;
    if v_out_m = 0 then
        perform private.block('pieces', 'enter the pieces packed or the fents');
    end if;
    v_loss := v_consumed - v_out_m;
    if v_loss < 0 then
        perform private.block('pieces', format('the pieces and fents need more than the %s m taken',
            private.txt(v_consumed)));
    end if;
    if v_known then
        v_per_m := round((v_cloth + v_material) / v_out_m, 6);
    else
        v_cloth := null;
    end if;

    for v_line in select value from jsonb_array_elements(coalesce(d -> 'packers', '[]')) loop
        v_worker := nullif(v_line ->> 'employee_id', '')::uuid;
        if not exists (select 1 from public.employee where id = v_worker and active) then
            perform private.block('packers', 'choose an active employee');
        end if;
        if exists (select 1 from jsonb_array_elements(v_packers) x where x.value ->> 'employee_id' = v_worker::text) then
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
                v_rate := private.worker_rate(v_worker, v_who_is.job, 'piece', v_on,
                    (v_first ->> 'quality_id')::uuid, null, null);
                if v_rate is null and v_who_is.basis = 'piece' then
                    perform private.no_rate('packers', v_who_is.name, v_who_is.job, v_on,
                        (v_first ->> 'quality_id')::uuid, null);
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

    -- the lots: PK- for the pieces, "-F" for the fents; the PC gives the ids and numbers
    select jsonb_agg(jsonb_build_object(case x.value ->> 'stage' when 'Grey' then 'than_id' else 'printed_lot_id' end,
               x.value ->> 'item_id', 'meters', x.value ->> 'meters') order by x.ordinality)
      into v_sources from jsonb_array_elements(v_lines) with ordinality x;
    foreach v_name in array array['packed', 'fent'] loop
        v_qty := case v_name when 'packed' then v_units else v_fents end;
        continue when v_qty = 0;
        select value into v_kept from jsonb_array_elements(v_given) where value ->> 'kind' = v_name;
        if v_kept ->> 'id' is null or coalesce(v_kept ->> 'lot_no', '') = '' then
            perform private.block('pieces', 'the lot has no number; save the entry again');
        end if;
        if exists (select 1 from private.processed_lot p
                    where lower(p.lot_no) = lower(v_kept ->> 'lot_no') or p.id = (v_kept ->> 'id')::uuid) then
            perform private.block('pieces', format('lot %s is already used', v_kept ->> 'lot_no'));
        end if;
        v_lots := v_lots || (v_first || jsonb_build_object('id', v_kept ->> 'id', 'lot_no', v_kept ->> 'lot_no',
            'kind', v_name, 'grade', case v_name when 'packed' then 'A' else 'Fent' end,
            'quantity', private.txt(v_qty), 'unit', case v_name when 'packed' then v_out_unit else 'm' end,
            'cost_per_unit', private.txt(case v_name when 'packed' then round(v_per_m * v_length * v_per_unit, 6)
                                         else v_per_m end),
            'sources', v_sources));
        v_creates := v_creates || (case v_name when 'packed' then 'klot:' else 'flot:' end || (v_kept ->> 'id'));
    end loop;

    for v_line in select value from jsonb_array_elements(v_lines) loop
        v_who := private.owner_of(v_first ->> 'owner', (v_first ->> 'owner_party_id')::uuid);
        n := n + 1;
        perform private.movement(ctx, n, 'inhouse_packing',
            case v_line ->> 'stage' when 'Grey' then 'grey_cloth' else 'printed' end,
            -(v_line ->> 'meters')::numeric, 'm', v_who,
            jsonb_build_object(case v_line ->> 'stage' when 'Grey' then 'than_id' else 'printed_lot_id' end,
                v_line ->> 'item_id', 'quality_id', v_line ->> 'quality_id', 'grade', v_line ->> 'grade'));
    end loop;
    for v_kept in select value from jsonb_array_elements(v_lots) loop
        n := n + 1;
        perform private.movement(ctx, n, 'inhouse_packing',
            case v_kept ->> 'kind' when 'fent' then 'fents' else 'packed' end,
            (v_kept ->> 'quantity')::numeric, v_kept ->> 'unit', v_who,
            jsonb_strip_nulls(jsonb_build_object((v_kept ->> 'kind') || '_lot_id', v_kept ->> 'id',
                'quality_id', v_kept ->> 'quality_id', 'grade', v_kept ->> 'grade',
                'design_id', v_kept ->> 'design_id')));
    end loop;
    if private.feature_on('contract_pay') then
        perform private.settle_earnings(ctx, 0, 'inhouse_packing', v_id, ctx ->> 'source_no', v_wanted);
    end if;

    return private.result(
        jsonb_build_object('date', ctx ->> 'date', 'lines', v_lines, 'packing_spec_id', v_spec.id,
            'piece_length_m', private.txt(v_length), 'pieces_per_pack', private.txt(v_per_pack),
            'pieces', private.txt(v_pieces), 'output_unit', v_out_unit,
            'pieces_per_unit', private.txt(v_per_unit), 'fents', private.txt(v_fents), 'meters_used', private.txt(v_used),
            'meters', private.txt(v_consumed), 'loss', private.txt(v_loss),
            'material_cost', private.txt(v_material), 'cloth_cost', private.txt(v_cloth),
            'cost_per_meter', private.txt(v_per_m), 'cost_per_unit', private.txt(v_per_m * v_length * v_per_unit),
            'packers', v_packers, 'carton_nos', btrim(coalesce(d ->> 'carton_nos', '')),
            'notes', btrim(coalesce(d ->> 'notes', '')), 'quality_id', v_first ->> 'quality_id',
            'owner', v_first ->> 'owner', 'owner_party_id', v_first -> 'owner_party_id', 'lots', v_lots),
        null, v_uses, v_creates);
end $$;

revoke all on function private.doc_inhouse_packing(jsonb, jsonb) from public, anon, authenticated;

-- the whole list, as domain/features.py has it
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
        when 'client_beams' then 'job_work'
        when 'direct_beam' then 'direct_beam_receipt'
        when 'waste_sale' then 'legacy_waste_sale'
        when 'earning_adjustment' then 'contract_pay'
        when 'attendance' then 'attendance_register'
        when 'contract_sheet' then 'contract_pay'
    end
$$;

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    f record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'inhouse_packing' then 'processing.inhouse_packing'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'inhouse_packing' then return private.doc_inhouse_packing(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$)
        , ('private.doc_process_receipt(jsonb,jsonb)', $a$v_unit := v_kind.output_unit;$a$,
         $b$v_unit := v_kind.output_unit;
    if v_unit not in ('m', 'pcs') and not private.feature_on('multi_unit_packed') then
        perform private.block('good', 'Multi-unit packed goods is switched off: this process returns packs');
    end if;$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
    -- packing earns like the other three entries, wherever earnings are listed (earnings.EARNING_SOURCES)
    for f in select p.oid from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace
              where ns.nspname in ('private', 'public') and p.prokind = 'f'
                and p.prosrc like '%(''doffing'', ''beam_loading'', ''production'')%' loop
        execute replace(pg_get_functiondef(f.oid), $a$('doffing', 'beam_loading', 'production')$a$,
                        $b$('doffing', 'beam_loading', 'production', 'inhouse_packing')$b$);
    end loop;
end $$;
