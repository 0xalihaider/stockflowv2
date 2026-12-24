-- IV-12 to IV-14 (PRD v3 Part 8 §4.6, §4.7; BR-45, BR-46, INV-16, FIN-64): Than Tools and Yarn Use Change.
-- Keep in step with services/ops/than_tools.py and local migration 0054.

insert into public.field_def (key, required, has_default, flag, system) values
    ('than_tool.doc_no', false, false, null, true),
    ('than_tool.date', false, false, null, true),
    ('than_tool.status', false, false, null, true),
    ('than_tool.created_by', false, false, null, true),
    ('than_tool.tool', true, false, null, false),
    ('than_tool.than_id', true, false, null, false),
    ('than_tool.new_grade', false, false, null, false),
    ('than_tool.meters', false, false, null, false),
    ('than_tool.cut_loss', false, false, null, false),
    ('than_tool.tool_reason', true, false, null, false),
    ('than_tool.than_no', false, false, null, false),
    ('than_tool.old_grade', false, false, null, false),
    ('use_change.doc_no', false, false, null, true),
    ('use_change.date', false, false, null, true),
    ('use_change.status', false, false, null, true),
    ('use_change.created_by', false, false, null, true),
    ('use_change.lot_id', true, false, null, false),
    ('use_change.to_use', true, false, null, false),
    ('use_change.lbs', true, false, null, false),
    ('use_change.change_reason', true, false, null, false),
    ('use_change.from_use', false, false, null, false)
on conflict (key) do nothing;

-- every than as a document row: doffings with their current grade, and the pieces of a split
create view private.than_docs as
with docs as (
    select d.* from public.document d where d.doc_type = 'doffing'
    union all
    select (jsonb_populate_record(null::public.document, to_jsonb(d) || jsonb_build_object(
               'id', p.value ->> 'id', 'doc_no', p.value ->> 'than_no', 'doc_date', p.value ->> 'doc_date',
               'doc_type', 'doffing', 'data', p.value))).*
      from public.document d, jsonb_array_elements(coalesce(d.data -> 'pieces', '[]')) p
     where d.doc_type = 'than_tool' and d.status = 'active'
)
select (jsonb_populate_record(null::public.document, to_jsonb(x) || jsonb_build_object('data', x.data
           || coalesce((select jsonb_build_object('grade', g.data ->> 'new_grade') from public.document g
                         where g.doc_type = 'than_tool' and g.status = 'active' and g.data ->> 'tool' = 'regrade'
                           and g.data ->> 'than_id' = x.id::text
                         order by g.doc_date desc, g.doc_no desc limit 1), '{}')))).*
  from docs x;
revoke all on private.than_docs from public, anon, authenticated;

create function private.lot_used_as(p_lot uuid, p_use text) returns boolean
language sql stable security definer set search_path = '' as $$
    select exists (select 1 from private.yarn_lot where id = p_lot and use = p_use)
        or exists (select 1 from public.document where doc_type = 'use_change' and status = 'active'
                      and data ->> 'lot_id' = p_lot::text and data ->> 'to_use' = p_use)
$$;

create function private.doc_use_change(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_lot    private.yarn_lot;
    v_to     text := coalesce(nullif(d ->> 'to_use', ''), 'Tana');
    v_from   text;
    v_reason text := btrim(coalesce(d ->> 'change_reason', ''));
    v_lbs    numeric;
    v_have   numeric;
    v_who    jsonb;
begin
    select * into v_lot from private.yarn_lot where id = nullif(d ->> 'lot_id', '')::uuid;
    if not found then
        perform private.block('lot_id', 'choose a yarn lot');
    end if;
    if v_to not in ('Tana', 'Bana') then
        perform private.block('to_use', 'choose Tana or Bana');
    end if;
    v_from := case v_to when 'Tana' then 'Bana' else 'Tana' end;
    if v_reason = '' then
        perform private.block('change_reason', 'required');
    end if;
    v_lbs := private.num(d, 'lbs', null, true);
    select coalesce(sum(quantity), 0) into v_have from public.stock_movement
     where place = lower(v_from) || '_store' and lot_id = v_lot.id and owner = v_lot.owner;
    if v_lbs > v_have then
        perform private.block('lbs', format('only %s lbs of this lot are in the %s store',
            private.txt(v_have), v_from));
    end if;
    v_who := private.owner_of(v_lot.owner, v_lot.owner_party_id);
    perform private.movement(ctx, 1, 'use_change', lower(v_from) || '_store', -v_lbs, 'lbs', v_who,
        jsonb_build_object('lot_id', v_lot.id));
    perform private.movement(ctx, 2, 'use_change', lower(v_to) || '_store', v_lbs, 'lbs', v_who,
        jsonb_build_object('lot_id', v_lot.id));
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'lot_id', v_lot.id, 'from_use', v_from,
        'to_use', v_to, 'lbs', private.txt(v_lbs), 'change_reason', v_reason), null, '{}',
        array['use:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_than_tool(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on       date := (ctx ->> 'date')::date;
    v_tool     text := coalesce(nullif(d ->> 'tool', ''), 'regrade');
    v_than     public.document;
    v_owner    text;
    v_who      jsonb;
    v_grade    text;
    v_new      text;
    v_have     numeric;
    v_reason   text := btrim(coalesce(d ->> 'tool_reason', ''));
    v_per_m    numeric;
    v_cut      numeric := 0;
    v_sum      numeric := 0;
    v_size     numeric;
    v_line     jsonb;
    v_piece    jsonb;
    v_pieces   jsonb := '[]';
    v_lots     jsonb := '[]';
    v_lot      jsonb;
    v_base     jsonb;
    v_wanted   jsonb := '[]';
    v_share    record;
    v_who_is   record;
    v_meters   numeric;
    v_rate_old numeric;
    v_rate_new numeric;
    v_loom     text;
    v_delta    numeric;
    v_creates  text[] := '{}';
    i          integer := 0;
    n          integer := 1;
begin
    if v_tool not in ('regrade', 'split', 'fent') then
        perform private.block('tool', 'choose regrade, split or fent');
    end if;
    select * into v_than from private.than_docs t
     where t.id = nullif(d ->> 'than_id', '')::uuid and t.status = 'active';
    if not found then
        perform private.block('than_id', 'choose a than');
    end if;
    if v_than.doc_date > v_on then
        perform private.block('date', format('is before %s was made', v_than.doc_no));
    end if;
    v_owner := v_than.data ->> 'owner';
    v_who := private.owner_of(v_owner, (v_than.data ->> 'owner_party_id')::uuid);
    v_grade := v_than.data ->> 'grade';
    v_new := v_grade;
    select coalesce(sum(quantity), 0) into v_have from public.stock_movement
     where place = 'grey_cloth' and than_id = v_than.id and owner = v_owner;
    if v_have <= 0 then
        perform private.block('than_id', v_than.doc_no || ' is not in stock');
    end if;
    if v_reason = '' then
        perform private.block('tool_reason', 'required');
    end if;
    v_per_m := (v_than.data ->> 'cost')::numeric / (v_than.data ->> 'meters')::numeric;

    if v_tool = 'regrade' then
        v_new := btrim(coalesce(d ->> 'new_grade', ''));
        if v_new = '' or v_new = v_grade then
            perform private.block('new_grade', 'choose another grade');
        end if;
    elsif v_tool = 'split' then
        v_cut := private.num(d, 'cut_loss', 0, false);
        if jsonb_array_length(coalesce(d -> 'pieces', '[]')) < 2 then
            perform private.block('pieces', 'a split makes two or more pieces');
        end if;
        select data into v_base from public.document where id = v_than.id;
        v_base := coalesce(v_base, v_than.data);
        for v_line in select value from jsonb_array_elements(d -> 'pieces') loop
            i := i + 1;
            v_size := private.num(v_line, 'meters', null, true);
            v_sum := v_sum + v_size;
            if nullif(v_line ->> 'id', '') is null then
                perform private.block('pieces', 'a piece has no id; save the entry again');
            end if;
            v_piece := jsonb_build_object('id', v_line ->> 'id', 'than_no', v_than.doc_no || '-' || i,
                'doc_date', v_than.doc_date, 'meters', private.txt(v_size), 'grade', v_grade,
                'cost', private.txt(round(v_per_m * v_size, 6)));
            v_pieces := v_pieces || (jsonb_build_object('loom_id', v_base -> 'loom_id',
                'load_id', v_base -> 'load_id', 'beam_id', v_base -> 'beam_id',
                'quality_id', v_than.data -> 'quality_id', 'owner', v_owner,
                'owner_party_id', v_than.data -> 'owner_party_id', 'tana_lot_id', v_base -> 'tana_lot_id',
                'bana_lot_ids', v_base -> 'bana_lot_ids', 'prev_beam_id', v_base -> 'prev_beam_id') || v_piece);
            v_creates := v_creates || ('than:' || (v_line ->> 'id'));
        end loop;
        if v_sum + v_cut <> v_have then
            perform private.block('pieces', format('pieces and cut loss must add up to %s m', private.txt(v_have)));
        end if;
    else
        v_lot := coalesce(d -> 'lots' -> 0, '{}');
        if nullif(v_lot ->> 'id', '') is null then
            perform private.block('than_id', 'the lot has no number; save the entry again');
        end if;
        v_lots := jsonb_build_array(jsonb_build_object('id', v_lot ->> 'id',
            'lot_no', coalesce(nullif(v_lot ->> 'lot_no', ''), v_than.doc_no || '-F'), 'kind', 'fent',
            'quality_id', v_than.data ->> 'quality_id', 'design_id', null, 'colour_way', '', 'grade', 'Fent',
            'owner', v_owner, 'owner_party_id', v_than.data -> 'owner_party_id', 'order_id', null,
            'quantity', private.txt(v_have), 'unit', 'm', 'cost_per_unit', private.txt(round(v_per_m, 6)),
            'sources', jsonb_build_array(jsonb_build_object('than_id', v_than.id, 'meters', private.txt(v_have)))));
        v_creates := v_creates || ('flot:' || (v_lot ->> 'id'));
    end if;

    perform private.movement(ctx, n, case v_tool when 'split' then 'split' else 'regrade' end, 'grey_cloth',
        -v_have, 'm', v_who, jsonb_build_object('than_id', v_than.id, 'quality_id', v_than.data ->> 'quality_id',
            'grade', v_grade));
    if v_tool = 'regrade' then
        n := n + 1;
        perform private.movement(ctx, n, 'regrade', 'grey_cloth', v_have, 'm', v_who,
            jsonb_build_object('than_id', v_than.id, 'quality_id', v_than.data ->> 'quality_id', 'grade', v_new));
    end if;
    for v_piece in select value from jsonb_array_elements(v_pieces) loop
        n := n + 1;
        perform private.movement(ctx, n, 'split', 'grey_cloth', (v_piece ->> 'meters')::numeric, 'm', v_who,
            jsonb_build_object('than_id', v_piece ->> 'id', 'quality_id', v_piece ->> 'quality_id',
                'grade', v_piece ->> 'grade'));
    end loop;
    for v_lot in select value from jsonb_array_elements(v_lots) loop
        n := n + 1;
        perform private.movement(ctx, n, 'regrade', 'fents', v_have, 'm', v_who,
            jsonb_build_object('fent_lot_id', v_lot ->> 'id', 'quality_id', v_lot ->> 'quality_id', 'grade', 'Fent'));
    end loop;

    -- FIN-64: what the new grade's rate changes, at the doffing date's rates (than_tools._regrade_pay)
    if v_tool = 'regrade' and private.feature_on('contract_pay') then
        v_meters := coalesce(v_than.data ->> 'pay_meters', v_than.data ->> 'meters')::numeric;
        select loom_type into v_loom from public.loom where id = (v_than.data ->> 'loom_id')::uuid;
        for v_share in
            select (x.value ->> 'employee_id')::uuid as worker, (x.value ->> 'pct')::numeric as pct
              from jsonb_array_elements(coalesce(v_than.data -> 'shares', '[]')) x
             order by (x.value ->> 'employee_id') collate "C"
        loop
            select * into v_who_is from private.contract_worker(v_share.worker, v_than.doc_date);
            continue when not found or coalesce(v_who_is.basis, 'meter') <> 'meter' or v_share.pct = 0;
            v_rate_old := private.worker_rate(v_share.worker, v_who_is.job, 'meter', v_than.doc_date,
                (v_than.data ->> 'quality_id')::uuid, v_grade, v_loom);
            v_rate_new := private.worker_rate(v_share.worker, v_who_is.job, 'meter', v_than.doc_date,
                (v_than.data ->> 'quality_id')::uuid, v_new, v_loom);
            if v_rate_old is null or v_rate_new is null then
                perform private.no_rate('new_grade', v_who_is.name, v_who_is.job, v_than.doc_date,
                    (v_than.data ->> 'quality_id')::uuid, v_new);
            end if;
            v_delta := round(v_meters * v_share.pct * v_rate_new / 100, 6)
                - round(v_meters * v_share.pct * v_rate_old / 100, 6);
            if v_delta <> 0 then
                v_wanted := v_wanted || jsonb_build_object('employee_id', v_share.worker, 'amount', v_delta,
                    'quantity', 0, 'rate', 0);
            end if;
        end loop;
        perform private.settle_earnings(ctx, 0, 'than_tool', (ctx ->> 'source_id')::uuid, ctx ->> 'source_no',
            v_wanted);
    end if;

    return private.result(jsonb_build_object('date', ctx ->> 'date', 'tool', v_tool, 'than_id', v_than.id,
        'than_no', v_than.doc_no, 'meters', private.txt(v_have), 'old_grade', v_grade,
        'new_grade', case when v_tool = 'regrade' then v_new end, 'cut_loss', private.txt(v_cut),
        'pieces', v_pieces, 'lots', v_lots, 'tool_reason', v_reason),
        null, array['than:' || v_than.id], v_creates);
end $$;

revoke all on function private.lot_used_as(uuid, text), private.doc_use_change(jsonb, jsonb),
    private.doc_than_tool(jsonb, jsonb) from public, anon, authenticated;

do $do$
declare
    s record;
    f record;
    v_src text;
    v_new text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'than_tool' then 'inventory.than_tools'
        when 'use_change' then 'inventory.yarn_use_change'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'than_tool' then return private.doc_than_tool(ctx, d);
        when 'use_change' then return private.doc_use_change(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$),
        -- 'unpack' is added here too: 20270163's patch of this list matched nothing
        ('private.check_stock_sources()', $a$'process_receipt',
               'inhouse_packing']),$a$,
         $b$'process_receipt',
               'inhouse_packing', 'unpack', 'regrade', 'split']),$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
    -- split pieces and regrades are seen wherever a than is looked up, and moved lots wherever a use is checked
    for f in select p.oid from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace
              where ns.nspname in ('private', 'public') and p.prokind = 'f' and p.proname <> 'lot_used_as' loop
        v_src := pg_get_functiondef(f.oid);
        v_new := regexp_replace(v_src,
            $r$from public\.document(\s+)where id = (v_item|\(d ->> 'than_id'\)::uuid|\(v_line ->> 'than_id'\)::uuid) and doc_type = 'doffing' and status = 'active'$r$,
            $t$from private.than_docs\1where id = \2 and status = 'active'$t$, 'g');
        v_new := regexp_replace(v_new, $r$v_lot\.use <> '(Tana|Bana)'$r$,
            $t$not private.lot_used_as(v_lot.id, '\1')$t$, 'g');
        v_new := replace(v_new, $o$on d.id = m.than_id and d.doc_type = 'doffing' and d.status = 'active'$o$,
            $n$on d.id = m.than_id and d.status = 'active'$n$);
        if v_new <> v_src then
            execute v_new;
        end if;
    end loop;
    v_src := pg_get_functiondef('private.check_grey_cloth()'::regprocedure);
    execute replace(v_src, 'join public.document d', 'join private.than_docs d');
    -- a fent made from a than is a processed lot too
    v_src := pg_get_viewdef('private.processed_lot'::regclass);
    execute 'create or replace view private.processed_lot as ' || replace(v_src, $o$'unpack'::text$o$,
        $n$'unpack'::text, 'than_tool'::text$n$);
    -- than_tool earns like the other entries (earnings.EARNING_SOURCES)
    for f in select p.oid from pg_proc p join pg_namespace ns on ns.oid = p.pronamespace
              where ns.nspname in ('private', 'public') and p.prokind = 'f' and p.proname <> 'check_stock_sources'
                and p.prosrc like $l$%'inhouse_packing', 'unpack')%$l$ loop
        execute replace(pg_get_functiondef(f.oid), $a$'inhouse_packing', 'unpack')$a$,
                        $b$'inhouse_packing', 'unpack', 'than_tool')$b$);
    end loop;
end $do$;
