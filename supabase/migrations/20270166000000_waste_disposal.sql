-- IV-06 to IV-11 (PRD v3 Part 8 §4.5; BR-43, BR-44, INV-13): Waste Disposal (WD-), and the automatic write-off while
-- Waste tracking is off. Keep in step with services/ops/waste.py.

insert into public.field_def (key, required, has_default, flag, system) values
    ('waste_disposal.doc_no', false, false, null, true),
    ('waste_disposal.date', false, false, null, true),
    ('waste_disposal.status', false, false, null, true),
    ('waste_disposal.created_by', false, false, null, true),
    ('waste_disposal.waste_source', true, false, null, false),
    ('waste_disposal.owner', false, false, null, false),
    ('waste_disposal.lbs', true, false, null, false),
    ('waste_disposal.action', true, false, null, false),
    ('waste_disposal.party_id', false, false, null, false),
    ('waste_disposal.reuse_lot_id', false, false, null, false),
    ('waste_disposal.disposal_reason', false, false, null, false),
    ('waste_disposal.notes', false, false, null, false),
    ('waste_stock.disposed', false, false, null, false)
on conflict (key) do nothing;

create function private.doc_waste_disposal(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_source text := coalesce(nullif(d ->> 'waste_source', ''), 'bana');
    v_action text := coalesce(nullif(d ->> 'action', ''), 'write_off');
    v_chosen text := coalesce(nullif(d ->> 'owner', ''), 'own');
    v_owner  text;
    v_party  uuid;
    v_lbs    numeric;
    v_reason text := btrim(coalesce(d ->> 'disposal_reason', ''));
    v_to     uuid;
    v_lot    uuid;
    v_have   numeric;
    v_left   numeric;
    v_part   numeric;
    v_taken  jsonb := '[]';
    g        record;
    n        integer := 0;
begin
    if v_source not in ('sizing', 'bana', 'beam_ends', 'loom_sweep', 'processing_loss', 'cloth_cut') then
        perform private.block('waste_source', 'choose a waste type');
    end if;
    if v_action = 'sell' then
        perform private.block('action', 'selling waste comes with Other Sales');
    end if;
    if v_action not in ('reuse', 'give_away', 'write_off', 'return_client') then
        perform private.block('action', 'choose what is done with it');
    end if;
    v_owner := case when v_chosen = 'own' then 'own' else 'client' end;
    v_party := case when v_chosen = 'own' then null else v_chosen::uuid end;
    if v_owner = 'client' and v_action not in ('return_client', 'write_off') then
        perform private.block('action', 'a client''s waste can only be returned or written off');
    end if;
    if v_action = 'return_client' and v_owner <> 'client' then
        perform private.block('action', 'choose whose waste goes back');
    end if;
    v_lbs := private.num(d, 'lbs', null, true);
    if v_action in ('give_away', 'write_off') and v_reason = '' then
        perform private.block('disposal_reason', 'required');
    end if;
    if v_action = 'return_client' then
        v_to := v_party;
    elsif v_action = 'give_away' then
        v_to := (private.need_party(d ->> 'party_id', null)).id;
    end if;
    if v_action = 'reuse' then
        select id into v_lot from public.yarn_lot
         where id = nullif(d ->> 'reuse_lot_id', '')::uuid and use = 'Bana' and owner = 'own';
        if v_lot is null then
            perform private.block('reuse_lot_id', 'choose a bana lot of our own');
        end if;
    end if;
    select coalesce(sum(quantity), 0) into v_have from public.stock_movement
     where place = 'waste' and waste_source = v_source and owner = v_owner and owner_party_id is not distinct from v_party;
    if v_lbs > v_have then
        perform private.block('lbs', format('only %s lbs of this waste are in stock', private.txt(v_have)));
    end if;
    v_left := v_lbs;
    for g in select lot_id, beam_id, sum(quantity) as lbs from public.stock_movement
              where place = 'waste' and waste_source = v_source and owner = v_owner
                and owner_party_id is not distinct from v_party
              group by lot_id, beam_id having sum(quantity) > 0
              order by min(move_date), coalesce(lot_id::text, '') collate "C", coalesce(beam_id::text, '') collate "C"
    loop
        v_part := least(v_left, g.lbs);
        exit when v_part <= 0;
        n := n + 1;
        perform private.movement(ctx, n, 'waste_disposal', 'waste', -v_part, 'lbs',
            private.owner_of(v_owner, v_party), jsonb_strip_nulls(jsonb_build_object('waste_source', v_source,
                'lot_id', g.lot_id, 'beam_id', g.beam_id)));
        v_taken := v_taken || jsonb_build_object('lot_id', g.lot_id, 'beam_id', g.beam_id, 'lbs', private.txt(v_part));
        v_left := v_left - v_part;
    end loop;
    if v_lot is not null then
        perform private.movement(ctx, n + 1, 'waste_disposal', 'bana_store', v_lbs, 'lbs',
            private.owner_of('own', null), jsonb_build_object('lot_id', v_lot));
    end if;
    return private.result(jsonb_build_object('date', ctx ->> 'date', 'waste_source', v_source, 'owner', v_chosen,
        'lbs', private.txt(v_lbs), 'action', v_action, 'party_id', v_to, 'reuse_lot_id', v_lot,
        'disposal_reason', v_reason, 'notes', btrim(coalesce(d ->> 'notes', '')), 'taken', v_taken),
        v_to, '{}', '{}');
end $$;

-- waste tracking off (BR-44): what this save added to Waste is written off at once, by the same entry
create function private.write_off_waste(ctx jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
    r        record;
    v_held   numeric;
    v_amount numeric;
    n        integer := 0;
begin
    for r in
        select waste_source, lot_id, beam_id, owner, owner_party_id, sum(quantity) as lbs
          from public.stock_movement
         where source_id = (ctx ->> 'source_id')::uuid and place = 'waste'
           and source_version = coalesce((ctx ->> 'version')::integer, 1)
         group by waste_source, lot_id, beam_id, owner, owner_party_id
         order by waste_source collate "C", coalesce(lot_id::text, '') collate "C",
                  coalesce(beam_id::text, '') collate "C", owner collate "C",
                  coalesce(owner_party_id::text, '') collate "C"
    loop
        select coalesce(sum(quantity), 0) into v_held from public.stock_movement
         where place = 'waste' and waste_source = r.waste_source and owner = r.owner
           and lot_id is not distinct from r.lot_id and beam_id is not distinct from r.beam_id
           and owner_party_id is not distinct from r.owner_party_id;
        v_amount := case when r.lbs > 0 then least(r.lbs, v_held) else least(v_held, 0) end;
        continue when v_amount = 0;
        n := n + 1;
        insert into public.stock_movement
        select * from jsonb_populate_record(null::public.stock_movement,
            private.line_row(ctx, 'stock_movement', 1) || jsonb_strip_nulls(jsonb_build_object(
                'waste_source', r.waste_source, 'lot_id', r.lot_id, 'beam_id', r.beam_id, 'owner', r.owner,
                'owner_party_id', r.owner_party_id))
            || jsonb_build_object('id', private.line_id((ctx ->> 'post_id')::uuid, 'waste_off', n),
                'source_type', 'waste_disposal', 'place', 'waste', 'quantity', -v_amount, 'unit', 'lbs'));
    end loop;
end $$;

revoke all on function private.doc_waste_disposal(jsonb, jsonb), private.write_off_waste(jsonb)
    from public, anon, authenticated;

alter function private.apply_document(text, jsonb, jsonb, jsonb) rename to apply_document_tracked;
create function private.apply_document(p_type text, ctx jsonb, d jsonb, p_old jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_built jsonb := private.apply_document_tracked(p_type, ctx, d, p_old);
begin
    if p_type not in ('waste_disposal', 'waste_sale', 'stock_adjustment', 'opening_stock')
       and not private.feature_on('waste_tracking') then
        perform private.write_off_waste(ctx);
    end if;
    return v_built;
end $$;
revoke all on function private.apply_document(text, jsonb, jsonb, jsonb),
    private.apply_document_tracked(text, jsonb, jsonb, jsonb) from public, anon, authenticated;

do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'waste_disposal' then 'inventory.waste'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'process_issue' then return private.doc_process_issue(ctx, d);$a$,
         $b$when 'waste_disposal' then return private.doc_waste_disposal(ctx, d);
        when 'process_issue' then return private.doc_process_issue(ctx, d);$b$),
        ('private.check_stock_sources()', $a$'doffing', 'waste_sale', 'adjustment']$a$,
         $b$'doffing', 'waste_sale', 'adjustment', 'waste_disposal']$b$),
        ('private.check_stock_sources()', $a$'beam_finished', 'doffing', 'adjustment']),$a$,
         $b$'beam_finished', 'doffing', 'adjustment', 'use_change', 'waste_disposal']),$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
