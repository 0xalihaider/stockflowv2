-- PC-01 to PC-03 (PRD v3 Part 7 §7.0, §3.1; BR-60 to BR-62, BR-05, INV-04, INV-14, CC-30, CC-31, CC-35): processed-lot
-- identity and Send for Processing (PI-), a document of sf_save_document. Stock places and item columns exist since
-- 20270116, the processing off-check since 20270122, permissions since 20270115.
-- Keep in step with services/ops/processing.py and local migration 0052.

-- printed, packed and fent lots, kept in data.lots by the entries that bring cloth back
create view private.processed_lot as
select (l.value ->> 'id')::uuid as id, l.value ->> 'lot_no' as lot_no, l.value ->> 'kind' as kind,
       (l.value ->> 'quality_id')::uuid as quality_id, (l.value ->> 'design_id')::uuid as design_id,
       l.value ->> 'colour_way' as colour_way, l.value ->> 'grade' as grade, l.value ->> 'owner' as owner,
       (l.value ->> 'owner_party_id')::uuid as owner_party_id, (l.value ->> 'order_id')::uuid as order_id,
       (l.value ->> 'quantity')::numeric as quantity, l.value ->> 'unit' as unit,
       (l.value ->> 'cost_per_unit')::numeric as cost_per_unit, l.value -> 'sources' as sources,
       d.id as doc_id, d.doc_no, d.doc_date
  from public.document d, jsonb_array_elements(d.data -> 'lots') l
 where d.doc_type in ('process_receipt', 'inhouse_packing', 'unpack') and d.status = 'active';
revoke all on private.processed_lot from public, anon, authenticated;

-- the thans a lot was made from, through the lots in between
create function private.source_thans(p_lot uuid) returns setof uuid
language sql stable security definer set search_path = '' as $$
    with recursive walk(than_id, lot_id) as (
        select null::uuid, p_lot
        union
        select (s.value ->> 'than_id')::uuid,
               coalesce(s.value ->> 'printed_lot_id', s.value ->> 'packed_lot_id')::uuid
          from walk w join private.processed_lot p on p.id = w.lot_id,
               jsonb_array_elements(p.sources) s)
    select distinct than_id from walk where than_id is not null
$$;

insert into public.field_def (key, required, has_default, flag, system) values
    ('process_issue.doc_no', false, false, null, true),
    ('process_issue.date', false, false, null, true),
    ('process_issue.status', false, false, null, true),
    ('process_issue.created_by', false, false, null, true),
    ('process_issue.process_type_id', true, false, null, false),
    ('process_issue.party_id', true, false, null, false),
    ('process_issue.design_id', false, false, null, false),
    ('process_issue.colour_way', false, false, null, false),
    ('process_issue.packing_spec_id', false, false, null, false),
    ('process_issue.item_id', true, false, null, false),
    ('process_issue.meters', true, true, null, false),
    ('process_issue.owner', false, false, null, false),
    ('process_issue.item_no', false, false, null, false),
    ('process_issue.stage', false, false, null, false),
    ('process_issue.quality_id', false, false, null, false),
    ('process_issue.grade', false, false, null, false),
    ('process_issue.cost', false, false, null, false),
    ('process_issue.than_count', false, false, null, false),
    ('process_issue.lot_count', false, false, null, false),
    ('process_issue.cost_sent', false, false, null, false),
    ('process_issue.rate', false, false, null, false),
    ('process_issue.rate_basis', true, true, null, false),
    ('process_issue.expected_low', false, false, null, false),
    ('process_issue.expected_bill', false, false, null, false),
    ('process_issue.expected_back', false, false, null, false),
    ('process_issue.vehicle_no', false, false, null, false),
    ('process_issue.driver_name', false, false, null, false),
    ('process_issue.notes', false, false, null, false);
update public.field_def set reveals = '{process_issue.cost_sent}' where key = 'process_issue.cost';
update public.field_def set reveals = '{process_issue.cost}' where key = 'process_issue.cost_sent';
update public.field_def set reveals = '{process_issue.expected_low,process_issue.expected_bill}' where key = 'process_issue.rate';

create function private.doc_process_issue(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on      date := (ctx ->> 'date')::date;
    v_id      uuid := (ctx ->> 'source_id')::uuid;
    v_kind    public.process_type;
    v_party   public.party;
    v_design  public.design;
    v_spec    public.packing_spec;
    v_than    public.document;
    v_lot     record;
    v_order   public.document;
    v_line    jsonb;
    v_item    uuid;
    v_stage   text;
    v_no      text;
    v_made    date;
    v_quality uuid;
    v_grade   text;
    v_owner   text;
    v_owner_party uuid;
    v_order_id    text;
    v_have    numeric;
    v_qty     numeric;
    v_cost    text;
    v_cost_unit numeric;
    v_lot_order text;
    v_first   boolean := true;
    v_who     jsonb;
    v_lines   jsonb := '[]';
    v_items   uuid[] := '{}';
    v_uses    text[] := '{}';
    v_token   text;
    v_thans   integer := 0;
    v_lots    integer := 0;
    v_meters  numeric := 0;
    v_total   numeric := 0;
    v_unknown boolean := false;
    v_basis   text;
    v_rate    numeric;
    v_least   numeric;
    v_low     numeric;
    v_high    numeric;
    v_back    date;
    n         integer := 0;
begin
    select * into v_kind from public.process_type where id = nullif(d ->> 'process_type_id', '')::uuid and active;
    if not found then
        perform private.block('process_type_id', 'choose an active process');
    end if;
    v_party := private.need_party(d ->> 'party_id', array['Printer', 'Packer', 'Other Processor']);
    if nullif(d ->> 'design_id', '') is not null then
        select * into v_design from public.design where id = (d ->> 'design_id')::uuid and active;
        if not found or v_design.process_type_id <> v_kind.id then
            perform private.block('design_id', 'choose an active design of this process');
        end if;
    end if;
    if nullif(d ->> 'packing_spec_id', '') is not null then
        select * into v_spec from public.packing_spec where id = (d ->> 'packing_spec_id')::uuid and active;
        if not found then
            perform private.block('packing_spec_id', 'choose an active packing spec');
        end if;
    end if;

    for v_line in select value from jsonb_array_elements(coalesce(d -> 'lines', '[]')) loop
        v_item := nullif(v_line ->> 'item_id', '')::uuid;
        if v_item is null then
            perform private.block('item_id', 'choose a than or a printed lot');
        end if;
        if v_item = any (v_items) then
            perform private.block('item_id', 'is on the list twice');
        end if;
        v_items := v_items || v_item;
        select * into v_than from public.document where id = v_item and doc_type = 'doffing' and status = 'active';
        if found then
            v_stage := 'Grey';
            v_no := v_than.doc_no;
            v_made := v_than.doc_date;
            v_quality := (v_than.data ->> 'quality_id')::uuid;
            v_grade := v_than.data ->> 'grade';
            v_owner := v_than.data ->> 'owner';
            v_owner_party := (v_than.data ->> 'owner_party_id')::uuid;
            v_token := 'than:' || v_item;
            v_cost := v_than.data ->> 'cost';
            select coalesce(sum(quantity), 0) into v_have from public.stock_movement
             where place = 'grey_cloth' and than_id = v_item and owner = v_owner;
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
            v_token := 'plot:' || v_item;
            v_lot_order := v_lot.order_id::text;
            v_cost_unit := v_lot.cost_per_unit;
            select coalesce(sum(quantity), 0) into v_have from public.stock_movement
             where place = 'printed' and printed_lot_id = v_item and owner = v_owner;
        end if;
        if not v_stage = any (v_kind.input_stages) then
            perform private.block('item_id', format('%s: this process does not take %s cloth', v_no, lower(v_stage)));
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
            perform private.block('meters', v_no || ' is sent whole: split the than first (Than Tools)');
        end if;
        if v_first then
            v_who := private.owner_of(v_owner, v_owner_party);
            v_first := false;
        elsif v_who <> private.owner_of(v_owner, v_owner_party) then
            perform private.block('lines', 'one entry sends the cloth of one owner');
        end if;
        if v_owner = 'client' then  -- CC-31
            if v_stage = 'Printed' then
                v_order_id := v_lot_order;
            else
                select x.data ->> 'order_id' into v_order_id
                  from public.document x, jsonb_array_elements(x.data -> 'beams_in') b
                 where x.doc_type in ('sizing_output', 'client_beams', 'direct_beam') and x.status = 'active'
                   and b.value ->> 'id' = v_than.data ->> 'beam_id';
            end if;
            select * into v_order from public.document
             where id = nullif(v_order_id, '')::uuid and doc_type = 'job_order' and status = 'active';
            if not found or not coalesce((v_order.data ->> 'processing_allowed')::boolean, false) then
                perform private.block('item_id', v_no || ': its Job Work Order does not allow processing');
            end if;
            perform private.open_order(v_order_id, 'item_id');
            if not ('order:' || v_order_id) = any (v_uses) then
                v_uses := v_uses || ('order:' || v_order_id);
            end if;
        end if;
        if v_stage = 'Printed' then
            v_cost := private.txt(v_cost_unit * v_qty);
        end if;
        if v_cost is null then
            v_unknown := true;
        else
            v_total := v_total + v_cost::numeric;
        end if;
        v_uses := v_uses || v_token;
        if v_stage = 'Grey' then
            v_thans := v_thans + 1;
        else
            v_lots := v_lots + 1;
        end if;
        v_meters := v_meters + v_qty;
        v_lines := v_lines || jsonb_build_object('item_id', v_item, 'item_no', v_no, 'stage', v_stage,
            'quality_id', v_quality, 'grade', v_grade, 'meters', private.txt(v_qty), 'cost', v_cost);
    end loop;
    if v_first then
        perform private.block('lines', 'choose the cloth to send');
    end if;

    v_basis := private.one_of(d, 'rate_basis',
        array['Per meter received', 'Per meter sent', 'Per piece', 'Lump sum'], v_kind.charge_basis);
    if nullif(d ->> 'rate', '') is not null then
        v_rate := private.num(d, 'rate', null, false);
    else  -- the party's last rate for this process, or the design's standard rate
        select (data ->> 'rate')::numeric into v_rate from public.document
         where doc_type = 'process_issue' and status = 'active' and party_id = v_party.id
           and data ->> 'process_type_id' = v_kind.id::text and data ->> 'rate' is not null and id <> v_id
         order by doc_date desc, doc_no collate "C" desc limit 1;
        if not found then
            v_rate := v_design.standard_rate;
        end if;
    end if;
    v_least := v_meters * (1 - coalesce(v_kind.allowed_loss_pct, 0) / 100);
    if v_rate is not null then
        if v_basis = 'Lump sum' then
            v_low := v_rate;
            v_high := v_rate;
        elsif v_basis = 'Per meter sent' then
            v_low := v_rate * v_meters;
            v_high := v_low;
        elsif v_basis = 'Per meter received' then
            v_low := v_rate * v_least;
            v_high := v_rate * v_meters;
        elsif v_spec.id is not null then  -- per piece
            v_low := v_rate * floor(v_least / v_spec.piece_length_m);
            v_high := v_rate * floor(v_meters / v_spec.piece_length_m);
        end if;
    end if;
    v_back := coalesce(nullif(d ->> 'expected_back', '')::date, v_on + v_kind.normal_days);
    if v_back < v_on then
        perform private.block('expected_back', 'is before the date sent');
    end if;

    for v_line in select value from jsonb_array_elements(v_lines) loop
        v_item := (v_line ->> 'item_id')::uuid;
        v_stage := v_line ->> 'stage';
        v_qty := (v_line ->> 'meters')::numeric;
        v_order_id := case v_stage when 'Grey' then 'than_id' else 'printed_lot_id' end;
        n := n + 1;
        perform private.movement(ctx, n, 'process_issue',
            case v_stage when 'Grey' then 'grey_cloth' else 'printed' end, -v_qty, 'm', v_who,
            jsonb_build_object(v_order_id, v_item, 'quality_id', v_line ->> 'quality_id',
                               'grade', v_line ->> 'grade'));
        n := n + 1;
        perform private.movement(ctx, n, 'process_issue', 'at_processor', v_qty, 'm', v_who,
            jsonb_strip_nulls(jsonb_build_object(v_order_id, v_item, 'quality_id', v_line ->> 'quality_id',
                'grade', v_line ->> 'grade', 'processor_party_id', v_party.id, 'issue_id', v_id,
                'input_stage', lower(v_stage), 'design_id', v_design.id)));
    end loop;

    return private.result(jsonb_build_object('date', ctx ->> 'date', 'process_type_id', v_kind.id,
            'party_id', v_party.id, 'design_id', v_design.id,
            'colour_way', btrim(coalesce(d ->> 'colour_way', '')), 'packing_spec_id', v_spec.id,
            'owner', v_who ->> 'owner', 'owner_party_id', v_who -> 'owner_party_id', 'lines', v_lines,
            'than_count', v_thans, 'lot_count', v_lots, 'meters', private.txt(v_meters),
            'cost_sent', case when not v_unknown then private.txt(v_total) end,
            'rate', private.txt(v_rate), 'rate_basis', v_basis, 'expected_low', private.txt(v_low),
            'expected_bill', private.txt(v_high), 'expected_back', v_back,
            'vehicle_no', btrim(coalesce(d ->> 'vehicle_no', '')),
            'driver_name', btrim(coalesce(d ->> 'driver_name', '')),
            'notes', btrim(coalesce(d ->> 'notes', ''))),
        v_party.id, v_uses, array['issue:' || v_id]);
end $$;

revoke all on function private.source_thans(uuid), private.doc_process_issue(jsonb, jsonb)
    from public, anon, authenticated;

update public.app_setting set value = value || '["cost_sent"]'::jsonb
 where key = 'cost_fields' and not value ? 'cost_sent';

-- the whole list, as domain/features.py has it
create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_yarn_return' then 'job_work'
        when 'process_issue' then 'processing'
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
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'process_issue' then 'processing.process_issue'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'direct_beam' then return private.doc_direct_beam(ctx, d);$a$,
         $b$when 'process_issue' then return private.doc_process_issue(ctx, d);
        when 'direct_beam' then return private.doc_direct_beam(ctx, d);$b$),
        ('private.old_line(jsonb,jsonb)', $a$array['id', 'lot_id', 'than_id']$a$,
         $b$array['id', 'lot_id', 'than_id', 'item_id']$b$),
        ('private.check_stock_sources()', $a$array['doffing', 'sale', 'return', 'delivery', 'adjustment']$a$,
         $b$array['doffing', 'sale', 'return', 'delivery', 'adjustment', 'process_issue', 'process_receipt',
               'inhouse_packing']$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
