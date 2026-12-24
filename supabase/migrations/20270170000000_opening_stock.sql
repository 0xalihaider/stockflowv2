-- IV-16 (PRD v3 Part 8 §4.9; BR-47, INV-17, PERM-08): Opening Stock. Owner only, closed once a month is locked.
-- Keep in step with services/ops/opening.py and local migration 0055.

insert into public.field_def (key, required, has_default, flag, system) values
    ('opening_yarn.doc_no', false, false, null, true),
    ('opening_yarn.date', false, false, null, true),
    ('opening_yarn.status', false, false, null, true),
    ('opening_yarn.created_by', false, false, null, true),
    ('opening_yarn.owner', true, true, null, false),
    ('opening_yarn.party_id', false, false, null, false),
    ('opening_yarn.use', false, false, null, false),
    ('opening_yarn.lot_no', false, false, null, false),
    ('opening_yarn.yarn_type', false, false, null, false),
    ('opening_yarn.count', false, false, null, false),
    ('opening_yarn.total_lbs', false, false, null, false),
    ('opening_yarn.cost_per_lb', false, false, null, false),
    ('opening_beams.doc_no', false, false, null, true),
    ('opening_beams.date', false, false, null, true),
    ('opening_beams.status', false, false, null, true),
    ('opening_beams.created_by', false, false, null, true),
    ('opening_beams.owner', true, true, null, false),
    ('opening_beams.party_id', false, false, null, false),
    ('opening_beams.quality_id', true, false, null, false),
    ('opening_beams.beam_no', false, false, null, false),
    ('opening_beams.ends', false, false, null, false),
    ('opening_beams.length', false, false, null, false),
    ('opening_beams.weight', false, false, null, false),
    ('opening_beams.count', false, false, null, false),
    ('opening_than.doc_no', false, false, null, true),
    ('opening_than.date', false, false, null, true),
    ('opening_than.status', false, false, null, true),
    ('opening_than.created_by', false, false, null, true),
    ('opening_than.owner', true, true, null, false),
    ('opening_than.party_id', false, false, null, false),
    ('opening_than.quality_id', true, false, null, false),
    ('opening_than.than_no', false, false, null, false),
    ('opening_than.meters', false, false, null, false),
    ('opening_than.grade', false, false, null, false),
    ('opening_than.cost_per_m', false, false, null, false),
    ('opening_lot.doc_no', false, false, null, true),
    ('opening_lot.date', false, false, null, true),
    ('opening_lot.status', false, false, null, true),
    ('opening_lot.created_by', false, false, null, true),
    ('opening_lot.owner', true, true, null, false),
    ('opening_lot.party_id', false, false, null, false),
    ('opening_lot.quality_id', true, false, null, false),
    ('opening_lot.kind', true, false, null, false),
    ('opening_lot.lot_no', false, false, null, false),
    ('opening_lot.quantity', false, false, null, false),
    ('opening_lot.colour_way', false, false, null, false),
    ('opening_lot.grade', false, false, null, false),
    ('opening_lot.cost_per_unit', false, false, null, false),
    ('opening_waste.doc_no', false, false, null, true),
    ('opening_waste.date', false, false, null, true),
    ('opening_waste.status', false, false, null, true),
    ('opening_waste.created_by', false, false, null, true),
    ('opening_waste.owner', true, true, null, false),
    ('opening_waste.party_id', false, false, null, false),
    ('opening_waste.waste_source', true, false, null, false),
    ('opening_waste.lbs', true, false, null, false)
on conflict (key) do nothing;

create function private.doc_opening(ctx jsonb, d jsonb, p_section text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_date    text := ctx ->> 'date';
    v_owner   text := coalesce(nullif(d ->> 'owner', ''), 'own');
    v_party   uuid;
    v_who     jsonb;
    v_head    jsonb;
    v_quality public.quality;
    v_line    jsonb;
    v_out     jsonb := '[]';
    v_seen    text[] := '{}';
    v_creates text[] := '{}';
    v_kind    text;
    v_prefix  text;
    v_place   text;
    v_unit    text;
    v_no      text;
    v_id      text;
    v_use     text;
    v_source  text;
    v_qty     numeric;
    v_cost    numeric;
    v_count   numeric;
    v_beam    jsonb;
    n         integer := 0;
begin
    if private.current_app_role() is distinct from 'owner' then
        raise exception 'only the Owner enters opening stock' using errcode = '42501';
    end if;
    if exists (select 1 from public.month_lock where locked) then
        perform private.block('date', 'opening stock is closed: a month has been locked');
    end if;
    if v_owner = 'client' then
        v_party := nullif(d ->> 'party_id', '')::uuid;
        perform private.need_party(v_party, array['Job Work Client']);
    elsif v_owner <> 'own' then
        perform private.block('owner', 'choose own or client');
    end if;
    v_who := private.owner_of(v_owner, v_party);
    v_head := jsonb_build_object('date', v_date, 'owner', v_owner, 'owner_party_id', v_party, 'party_id', v_party);

    if p_section = 'waste' then
        v_source := private.one_of(d, 'waste_source', array['sizing', 'bana', 'beam_ends']);
        v_qty := private.num(d, 'lbs', null, true);
        perform private.movement(ctx, 1, 'opening', 'waste', v_qty, 'lbs', private.owner_of('own', null),
            jsonb_build_object('waste_source', v_source));
        return private.result(jsonb_build_object('date', v_date, 'owner', 'own', 'owner_party_id', null,
            'party_id', null, 'waste_source', v_source, 'lbs', private.txt(v_qty)), null, '{}', '{}');
    end if;

    if p_section <> 'yarn' then
        select * into v_quality from public.quality where id = nullif(d ->> 'quality_id', '')::uuid;
        if not found then
            perform private.block('quality_id', 'not found');
        end if;
        v_head := v_head || jsonb_build_object('quality_id', v_quality.id);
    end if;
    v_kind := coalesce(nullif(d ->> 'kind', ''), 'printed');
    if p_section = 'lot' then
        if v_kind not in ('printed', 'packed', 'fent') then
            perform private.block('kind', 'choose printed, packed or fent');
        end if;
        v_head := v_head || jsonb_build_object('kind', v_kind);
    end if;
    v_unit := case when v_kind = 'packed' then 'pcs' else 'm' end;
    v_place := case v_kind when 'fent' then 'fents' else v_kind end;
    v_prefix := case v_kind when 'printed' then 'plot' when 'packed' then 'klot' else 'flot' end;

    for v_line in select value from jsonb_array_elements(coalesce(d -> case p_section
            when 'beams' then 'beams_in' when 'than' then 'pieces' when 'lot' then 'lots' else 'lines' end, '[]')) loop
        n := n + 1;
        v_id := nullif(v_line ->> 'id', '');
        if v_id is null then
            perform private.block('lines', 'a line has no id; save the entry again');
        end if;
        v_no := btrim(coalesce(v_line ->> case p_section when 'beams' then 'beam_no' when 'than' then 'than_no'
                                          else 'lot_no' end, ''));
        if v_no = '' then
            perform private.block(case p_section when 'beams' then 'beam_no' when 'than' then 'than_no'
                                  else 'lot_no' end, 'required');
        end if;
        if lower(v_no) = any(v_seen)
           or (p_section = 'yarn' and exists (select 1 from private.yarn_lot where lower(lot_no) = lower(v_no)))
           or (p_section = 'lot' and exists (select 1 from private.processed_lot where lower(lot_no) = lower(v_no)))
           or (p_section = 'than' and exists (select 1 from private.than_docs
                                               where status = 'active' and lower(doc_no) = lower(v_no)))
           or (p_section = 'beams' and exists (select 1 from private.beam where lower(beam_no) = lower(v_no))) then
            perform private.block('lines', v_no || ' is already used');
        end if;
        v_seen := v_seen || lower(v_no);

        if p_section = 'yarn' then
            v_use := coalesce(nullif(v_line ->> 'use', ''), 'Tana');
            if v_use not in ('Tana', 'Bana') then
                perform private.block('use', 'choose Tana or Bana');
            end if;
            if btrim(coalesce(v_line ->> 'yarn_type', '')) = '' then
                perform private.block('yarn_type', 'required');
            end if;
            v_qty := private.num(v_line, 'total_lbs', null, true);
            v_cost := private.num(v_line, 'cost_per_lb', 0, false);
            v_out := v_out || jsonb_build_object('id', v_id, 'lot_no', v_no,
                'yarn_type', btrim(v_line ->> 'yarn_type'),
                'count', private.txt(private.num(v_line, 'count', null, true)), 'use', v_use,
                'total_lbs', private.txt(v_qty), 'cost_per_lb', private.txt(v_cost),
                'rate_per_10', private.txt(v_cost * 10));
            perform private.movement(ctx, n, 'opening', lower(v_use) || '_store', v_qty, 'lbs', v_who,
                jsonb_build_object('lot_id', v_id));
            v_creates := v_creates || ('lot:' || v_id);
        elsif p_section = 'beams' then
            v_count := private.num(v_line, 'count', v_quality.tana_count, true);
            v_beam := private.beam_rows(jsonb_build_array(v_line),
                v_quality.epi * v_quality.width_in + coalesce(v_quality.selvedge_ends, 0), v_count) -> 0;
            v_out := v_out || jsonb_build_array(v_beam || jsonb_build_object('count', private.txt(v_count)));
            perform private.movement(ctx, n, 'opening', 'beams_ready', 1, 'beam', v_who,
                jsonb_build_object('beam_id', v_beam ->> 'id'));
            v_creates := v_creates || ('beam:' || (v_beam ->> 'id'));
        elsif p_section = 'than' then
            v_qty := private.num(v_line, 'meters', null, true);
            v_cost := private.num(v_line, 'cost_per_m', 0, false);
            if btrim(coalesce(v_line ->> 'grade', '')) = '' then
                perform private.block('grade', 'required');
            end if;
            v_out := v_out || jsonb_build_object('id', v_id, 'than_no', v_no, 'doc_date', v_date,
                'quality_id', v_quality.id, 'meters', private.txt(v_qty), 'grade', btrim(v_line ->> 'grade'),
                'cost_per_m', private.txt(v_cost),
                'cost', case when v_cost <> 0 then private.txt(round(v_cost * v_qty, 6)) end,
                'owner', v_owner, 'owner_party_id', v_party);
            perform private.movement(ctx, n, 'opening', 'grey_cloth', v_qty, 'm', v_who, jsonb_build_object(
                'than_id', v_id, 'quality_id', v_quality.id, 'grade', btrim(v_line ->> 'grade')));
            v_creates := v_creates || ('than:' || v_id);
        else
            v_qty := private.num(v_line, 'quantity', null, true);
            v_use := case when v_kind = 'fent' then 'Fent' else btrim(coalesce(v_line ->> 'grade', '')) end;
            if v_use = '' then
                perform private.block('grade', 'required');
            end if;
            v_out := v_out || jsonb_build_object('id', v_id, 'lot_no', v_no, 'kind', v_kind,
                'quality_id', v_quality.id, 'design_id', null,
                'colour_way', btrim(coalesce(v_line ->> 'colour_way', '')), 'grade', v_use, 'owner', v_owner,
                'owner_party_id', v_party, 'order_id', null, 'quantity', private.txt(v_qty), 'unit', v_unit,
                'cost_per_unit', private.txt(private.num(v_line, 'cost_per_unit', 0, false)), 'sources', '[]'::jsonb);
            perform private.movement(ctx, n, 'opening', v_place, v_qty, v_unit, v_who, jsonb_build_object(
                v_kind || '_lot_id', v_id, 'quality_id', v_quality.id, 'grade', v_use));
            v_creates := v_creates || (v_prefix || ':' || v_id);
        end if;
    end loop;
    if n = 0 then
        perform private.block('lines', 'add at least one line');
    end if;
    return private.result(v_head || jsonb_build_object(case p_section when 'beams' then 'beams_in'
        when 'than' then 'pieces' when 'lot' then 'lots' else 'lines' end, v_out), v_party, '{}', v_creates);
end $$;
revoke all on function private.doc_opening(jsonb, jsonb, text) from public, anon, authenticated;

do $do$
declare
    s record;
    v_src text;
    v_new text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'opening_yarn' then 'inventory.opening_stock'
        when 'opening_beams' then 'inventory.opening_stock'
        when 'opening_than' then 'inventory.opening_stock'
        when 'opening_lot' then 'inventory.opening_stock'
        when 'opening_waste' then 'inventory.opening_stock'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'opening_yarn' then return private.doc_opening(ctx, d, 'yarn');
        when 'opening_beams' then return private.doc_opening(ctx, d, 'beams');
        when 'opening_than' then return private.doc_opening(ctx, d, 'than');
        when 'opening_lot' then return private.doc_opening(ctx, d, 'lot');
        when 'opening_waste' then return private.doc_opening(ctx, d, 'waste');
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
    -- opening is a lawful source wherever stock is checked
    v_src := pg_get_functiondef('private.check_stock_sources()'::regprocedure);
    execute regexp_replace(v_src, $r$('INV-R[1-6]',\s*array\[[^]]*\],\s*array\[)$r$, $t$\1'opening', $t$, 'g');
    -- opening entries make lots, beams, thans and processed lots like any other
    for s in select * from (values
        ('private.yarn_lot', $a$'beam_finish'::text$a$, $b$'beam_finish'::text, 'opening_yarn'::text$b$),
        ('private.beam', $a$'direct_beam'::text$a$, $b$'direct_beam'::text, 'opening_beams'::text$b$),
        ('private.processed_lot', $a$'than_tool'::text$a$, $b$'than_tool'::text, 'opening_lot'::text$b$),
        ('private.than_docs', $a$(d.doc_type = 'than_tool'::text)$a$,
         $b$(d.doc_type = ANY (ARRAY['than_tool'::text, 'opening_than'::text]))$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_viewdef(s.fn::regclass);
        v_new := replace(v_src, s.old, s.new);
        if v_new = v_src then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute 'create or replace view ' || s.fn || ' as ' || v_new;
    end loop;
end $do$;
