-- OP-09 to OP-12 (PRD v3 Part 6 §2.6, §2.7; BR-33, BR-34, INV-11, CC-09): Beam Transfer and Bana Issue to Loom as
-- documents of sf_save_document. Keep in step with services/ops/weaving.py and local migration 0050.
-- Also a fix to the Integrity Check of 20270143: a beam entry keeps its beams in `beams_in`, not `beams`.

insert into public.field_def (key, required, has_default, flag, system) values
    ('beam_transfer.doc_no', false, false, null, true),
    ('beam_transfer.date', false, false, null, true),
    ('beam_transfer.status', false, false, null, true),
    ('beam_transfer.created_by', false, false, null, true),
    ('beam_transfer.loom_id', true, false, null, false),
    ('beam_transfer.beam_id', false, false, null, false),
    ('beam_transfer.to_loom_id', true, false, null, false),
    ('beam_transfer.meters_left', false, false, null, false),
    ('beam_transfer.move_reason', true, false, null, false),
    ('bana_issue.doc_no', false, false, null, true),
    ('bana_issue.date', false, false, null, true),
    ('bana_issue.status', false, false, null, true),
    ('bana_issue.created_by', false, false, null, true),
    ('bana_issue.loom_id', true, false, null, false),
    ('bana_issue.beam_id', false, false, null, false),
    ('bana_issue.bana_lot_id', true, false, null, false),
    ('bana_issue.bana_lbs', true, false, null, false);

-- a transfer moves the loom link of a load; `since` is the day the beam came to that loom
create or replace view private.beam_load as
select d.id, d.doc_no, d.doc_date, coalesce(t.data ->> 'to_loom_id', d.data ->> 'loom_id')::uuid as loom_id,
       (d.data ->> 'beam_id')::uuid as beam_id,
       exists (select 1 from public.document f where f.doc_type = 'beam_finish' and f.status = 'active'
               and f.data ->> 'load_id' = d.id::text) as finished,
       coalesce(t.doc_date, d.doc_date) as since, t.id as transfer_id
from public.document d
left join lateral (
    select x.id, x.doc_date, x.data from public.document x
     where x.doc_type = 'beam_transfer' and x.status = 'active' and x.data ->> 'load_id' = d.id::text
     order by x.doc_date desc, x.created_at desc limit 1) t on true
where d.doc_type = 'beam_loading' and d.status = 'active';

-- an entry on a moved beam also uses its transfer, so the transfer cannot be undone under it
create function private.with_moves(p_built jsonb) returns jsonb
language sql stable security definer set search_path = '' as $$
    select jsonb_set(p_built, '{uses}', (p_built -> 'uses') || coalesce((
        select jsonb_agg('move:' || l.transfer_id)
          from jsonb_array_elements_text(p_built -> 'uses') u
          join private.beam_load l on 'load:' || l.id = u.value
         where l.transfer_id is not null), '[]'))
$$;

-- cancelling a transfer puts the beam back: the first loom must still have room for it (BR-25)
create function private.check_room(d jsonb) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_loom public.loom;
begin
    select * into v_loom from public.loom where id = (d ->> 'loom_id')::uuid;
    if (select count(*) from private.beam_load where loom_id = v_loom.id and not finished)
       > (case when v_loom.double_beam then 2 else 1 end) then
        perform private.block('entry', 'cannot cancel: ' || v_loom.loom_no || ' has another beam on it now');
    end if;
end $$;

create function private.doc_beam_transfer(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_on     date := (ctx ->> 'date')::date;
    r        record;
    v_to     public.loom;
    v_reason text := btrim(coalesce(d ->> 'move_reason', ''));
    v_left   numeric;
    v_who    jsonb;
    v_row    jsonb;
    v_uses   text[];
    n        integer := 0;
begin
    r := private.running(d ->> 'loom_id', v_on, d ->> 'beam_id');
    v_to := private.need_loom(d ->> 'to_loom_id');
    if v_to.id = (r.loom).id then
        perform private.block('to_loom_id', 'the beam is already on this loom');
    end if;
    if (select count(*) from private.beam_load where loom_id = v_to.id and not finished)
       >= (case when v_to.double_beam then 2 else 1 end) then
        perform private.block('to_loom_id', 'this loom has no room for another beam');
    end if;
    if v_reason = '' then
        perform private.block('move_reason', 'required');
    end if;
    if exists (select 1 from public.document where doc_type in ('production', 'bana_issue', 'doffing')
               and status = 'active' and data ->> 'load_id' = r.load_id::text and doc_date > v_on) then
        perform private.block('date', 'is before entries already made on this beam');
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    v_left := private.stock('on_loom', p_beam => r.beam_id);
    if v_left <> 0 then
        perform private.movement(ctx, 1, 'beam_transfer', 'on_loom', -v_left, 'm', v_who,
            jsonb_build_object('beam_id', r.beam_id, 'loom_id', (r.loom).id));
        perform private.movement(ctx, 2, 'beam_transfer', 'on_loom', v_left, 'm', v_who,
            jsonb_build_object('beam_id', r.beam_id, 'loom_id', v_to.id));
        n := 2;
    end if;
    for v_row in select value from jsonb_array_elements(private.bana_on_loom(r.beam_id)) loop
        continue when v_row ->> 'loom' = v_to.id::text;
        perform private.movement(ctx, n + 1, 'beam_transfer', 'on_loom_bana', -(v_row ->> 'lbs')::numeric, 'lbs',
            v_who, jsonb_build_object('lot_id', v_row ->> 'lot', 'beam_id', r.beam_id, 'loom_id', v_row ->> 'loom'));
        perform private.movement(ctx, n + 2, 'beam_transfer', 'on_loom_bana', (v_row ->> 'lbs')::numeric, 'lbs',
            v_who, jsonb_build_object('lot_id', v_row ->> 'lot', 'beam_id', r.beam_id, 'loom_id', v_to.id));
        n := n + 2;
    end loop;
    select array['load:' || r.load_id] || coalesce(array_agg(case doc_type when 'production' then 'prod:'
               when 'bana_issue' then 'bana:' else 'than:' end || id order by id), '{}')
      into v_uses from public.document
     where doc_type in ('production', 'bana_issue', 'doffing') and status = 'active'
       and data ->> 'load_id' = r.load_id::text;
    return private.result(d || jsonb_build_object('loom_id', (r.loom).id, 'to_loom_id', v_to.id,
            'load_id', r.load_id, 'beam_id', r.beam_id, 'meters_left', private.txt(v_left),
            'move_reason', v_reason), null, v_uses, array['move:' || (ctx ->> 'source_id')]);
end $$;

create function private.doc_bana_issue(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    r     record;
    v_lot record;
    v_lbs numeric := private.num(d, 'bana_lbs', null, true);
    v_who jsonb;
begin
    r := private.running(d ->> 'loom_id', (ctx ->> 'date')::date, d ->> 'beam_id');
    select * into v_lot from private.yarn_lot where id = (d ->> 'bana_lot_id')::uuid;
    if not found or v_lot.use <> 'Bana' then
        perform private.block('bana_lot_id', 'choose a bana lot');
    end if;
    if v_lot.count::numeric <> (r.quality).bana_count then
        perform private.block('bana_lot_id', 'the count is not the beam''s bana count');
    end if;
    if (v_lot.owner, v_lot.owner_party_id) is distinct from (r.owner, r.owner_party_id) then
        perform private.block('bana_lot_id', 'the yarn has a different owner from the beam');
    end if;
    if v_lbs > private.stock('bana_store', p_lot => v_lot.id) then
        perform private.block('bana_lbs', 'more than the lot balance');
    end if;
    v_who := private.owner_of(r.owner, r.owner_party_id);
    perform private.movement(ctx, 1, 'bana_issue', 'bana_store', -v_lbs, 'lbs', v_who,
        jsonb_build_object('lot_id', v_lot.id));
    perform private.movement(ctx, 2, 'bana_issue', 'on_loom_bana', v_lbs, 'lbs', v_who,
        jsonb_build_object('lot_id', v_lot.id, 'beam_id', r.beam_id, 'loom_id', (r.loom).id));
    return private.result(d || jsonb_build_object('loom_id', (r.loom).id, 'load_id', r.load_id,
            'beam_id', r.beam_id, 'quality_id', (r.quality).id, 'bana_lot_id', v_lot.id,
            'bana_lbs', private.txt(v_lbs), 'bana_held', true),
        null, array['load:' || r.load_id, 'lot:' || v_lot.id], array['bana:' || (ctx ->> 'source_id')]);
end $$;

revoke all on function private.with_moves(jsonb), private.check_room(jsonb),
    private.doc_beam_transfer(jsonb, jsonb), private.doc_bana_issue(jsonb, jsonb) from public, anon, authenticated;

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'beam_transfer' then 'operations.beam_loading'
        when 'bana_issue' then 'operations.beam_loading'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'direct_beam' then return private.doc_direct_beam(ctx, d);$a$,
         $b$when 'beam_transfer' then return private.doc_beam_transfer(ctx, d);
        when 'bana_issue' then return private.doc_bana_issue(ctx, d);
        when 'direct_beam' then return private.doc_direct_beam(ctx, d);$b$),
        ('private.apply_document(text,jsonb,jsonb,jsonb)', $a$return v_built;$a$,
         $b$return private.with_moves(v_built);$b$),
        ('public.sf_save_document(jsonb)', $a$perform private.check_not_negative(v_id);$a$,
         $b$perform private.check_not_negative(v_id);
        if v_type = 'beam_transfer' and v_action = 'cancel' then
            perform private.check_room(v_old.data);
        end if;$b$),
        -- the day the beam came to the loom; a moved beam takes the new loom's weavers
        ('private.running(text,date,text)', $a$p_on < v_load.doc_date$a$, $b$p_on < v_load.since$b$),
        ('private.running(text,date,text)', $a$where id = v_load.id;$a$,
         $b$where id = v_load.id and v_load.transfer_id is null;$b$),
        ('private.doc_doffing(jsonb,jsonb)', $a$where id = v_load::uuid;$a$,
         $b$where id = v_load::uuid and not exists (
            select 1 from private.beam_load l where l.id = v_load::uuid and l.transfer_id is not null);$b$),
        ('private.doc_doffing_base(jsonb,jsonb)', $a$f.doc_date <= v_load.doc_date$a$,
         $b$f.doc_date <= v_load.since$b$),
        -- bana issued counts from Daily Production and Bana Issue alike
        ('private.doc_doffing_base(jsonb,jsonb)',
         $a$as lot from public.document
         where doc_type = 'production'$a$,
         $b$as lot from public.document
         where doc_type in ('production', 'bana_issue')$b$),
        ('private.doc_beam_finish(jsonb,jsonb)', $a$< v_load.doc_date then$a$, $b$< v_load.since then$b$),
        ('private.doc_beam_finish(jsonb,jsonb)',
         $a$where doc_type = 'production' and status = 'active' and data ->> 'load_id' = v_load.id::text$a$,
         $b$where doc_type in ('production', 'bana_issue') and status = 'active'
       and data ->> 'load_id' = v_load.id::text$b$),
        ('private.doc_beam_finish(jsonb,jsonb)', $a$when 'production' then 'prod:' else$a$,
         $b$when 'production' then 'prod:' when 'bana_issue' then 'bana:' else$b$),
        ('private.doc_beam_finish(jsonb,jsonb)', $a$doc_type in ('production', 'doffing')$a$,
         $b$doc_type in ('production', 'bana_issue', 'doffing')$b$),
        ('private.check_stock_sources()', $a$'production', 'beam_finished'$a$,
         $b$'production', 'bana_issue', 'beam_finished'$b$),
        ('private.check_stock_sources()', $a$'beam_finished', 'bana_issue'$a$,
         $b$'beam_finished', 'bana_issue', 'beam_transfer'$b$),
        ('private.check_stock_sources()', $a$'beam_load', 'beam_finished'$a$,
         $b$'beam_load', 'beam_transfer', 'beam_finished'$b$),
        ('private.beam_no(uuid)', $a$d.data -> 'beams'$a$, $b$d.data -> 'beams_in'$b$),
        ('private.check_beam_length()', $a$d.data -> 'beams'$a$, $b$d.data -> 'beams_in'$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
