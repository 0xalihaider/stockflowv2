-- OP-05 to OP-08 (PRD v3 Part 6 §2.5; BR-32, FIN-22, CC-07, CC-08): Direct Beam Receipt as a document. It travels
-- by sf_save_document and sf_pull_documents, which give it permissions, idempotency, reversal and audit. Keep in
-- step with services/ops/direct_beam.py. Client beams of the SO- series (P5-42) stay readable (PD-36).

insert into public.field_def (key, required, has_default, flag, system) values
    ('direct_beam.doc_no', false, false, null, true),
    ('direct_beam.date', false, false, null, true),
    ('direct_beam.status', false, false, null, true),
    ('direct_beam.created_by', false, false, null, true),
    ('direct_beam.party_id', true, false, null, false),
    ('direct_beam.owner', true, true, null, false),
    ('direct_beam.quality_id', true, false, null, false),
    ('direct_beam.beam_no', true, false, null, false),
    ('direct_beam.ends', true, true, null, false),
    ('direct_beam.length', true, false, null, false),
    ('direct_beam.count', true, true, null, false),
    ('direct_beam.order_id', false, false, null, false),
    ('direct_beam.rate', false, false, null, false),
    ('direct_beam.amount', false, false, null, false),
    ('direct_beam.due_date', false, false, null, false),
    ('direct_beam.vehicle_no', false, false, null, false),
    ('direct_beam.driver_name', false, false, null, false),
    ('direct_beam.weight', false, false, null, false),
    ('direct_beam.yarn_lbs', false, false, null, false),
    ('direct_beam.pickup_pct', false, false, null, false);
update public.field_def set reveals = '{direct_beam.amount}' where key = 'direct_beam.rate';
update public.field_def set reveals = '{direct_beam.rate}' where key = 'direct_beam.amount';

insert into public.feature_switch (key, parent, legacy, enabled) values
    ('legacy_client_beams', null, true, false);

create or replace function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
        when 'job_order' then 'job_work'
        when 'job_work_delivery' then 'job_work'
        when 'client_beams' then 'job_work'
        when 'direct_beam' then 'direct_beam_receipt'
        when 'waste_sale' then 'legacy_waste_sale'
        when 'earning_adjustment' then 'contract_pay'
        when 'attendance' then 'attendance_register'
        when 'contract_sheet' then 'contract_pay'
    end
$$;

-- Direct Beam Receipt off: beams come only from Sizing Output, so no old-style client beams either
create or replace function private.check_doc_feature() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_key text := private.doc_feature(new.doc_type);
begin
    if new.doc_type = 'client_beams' and not private.feature_on('direct_beam_receipt') then
        v_key := 'direct_beam_receipt';
    end if;
    if v_key is not null and not private.feature_on(v_key) then
        raise exception 'FEATURE: % is switched off in Feature Control', v_key;
    end if;
    return new;
end $$;

create or replace view private.beam as
select (b.value ->> 'id')::uuid as id, b.value ->> 'beam_no' as beam_no, (b.value ->> 'length')::numeric as length,
       (b.value ->> 'yarn_lbs')::numeric as yarn_lbs, (d.data ->> 'quality_id')::uuid as quality_id,
       (d.data ->> 'lot_id')::uuid as lot_id, d.data ->> 'owner' as owner,
       (d.data ->> 'owner_party_id')::uuid as owner_party_id,
       case when exists (select 1 from private.beam_load l where l.beam_id = (b.value ->> 'id')::uuid and l.finished)
                then 'Finished'
            when exists (select 1 from private.beam_load l where l.beam_id = (b.value ->> 'id')::uuid) then 'On loom'
            else 'Ready' end as status
from public.document d, jsonb_array_elements(d.data -> 'beams_in') b
where d.doc_type in ('sizing_output', 'client_beams', 'direct_beam') and d.status = 'active';

-- CC-08: a duplicate beam number is refused and a free suffix offered
create function private.free_beam_no(p_no text, p_taken text[]) returns text
language plpgsql stable security definer set search_path = '' as $$
declare
    n integer := 2;
begin
    while lower(p_no || '-' || n) = any (p_taken)
          or exists (select 1 from private.beam where lower(beam_no) = lower(p_no || '-' || n)) loop
        n := n + 1;
    end loop;
    return p_no || '-' || n;
end $$;

create function private.doc_direct_beam(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_party   public.party;
    v_quality public.quality;
    v_owner   text;
    v_who     uuid;
    v_order   text := nullif(d ->> 'order_id', '');
    v_row     jsonb;
    v_beam    jsonb;
    v_beams   jsonb := '[]';
    v_seen    text[] := '{}';
    v_no      text;
    v_count   numeric;
    v_creates text[] := '{}';
    v_rate    numeric := private.num(d, 'rate', 0, false);
    v_expected numeric;
    v_amount  numeric;
    v_due     date;
    v_bill    uuid;
    n         integer := 0;
begin
    v_party := private.need_party(d ->> 'party_id', array['Supplier', 'Sizing Unit', 'Job Work Client']);
    v_owner := private.one_of(d, 'owner', array['own', 'client'],
        case when 'Job Work Client' = any (v_party.roles) and private.feature_on('job_work')
             then 'client' else 'own' end);
    if v_owner = 'client' and not 'Job Work Client' = any (v_party.roles) then
        perform private.block('owner', 'the party is not a Job Work Client');
    end if;
    if v_owner = 'own' and not v_party.roles && array['Supplier', 'Sizing Unit'] then
        perform private.block('party_id', 'choose a Supplier or Sizing Unit to buy beams from');
    end if;
    v_who := case v_owner when 'client' then v_party.id end;
    perform private.need_order(v_order, v_owner, v_who);
    v_quality := private.need_quality(d ->> 'quality_id');
    for v_row in select value from jsonb_array_elements(coalesce(d -> 'beams_in', '[]')) loop
        v_no := btrim(coalesce(v_row ->> 'beam_no', ''));
        if v_no = '' then
            perform private.block('beam_no', 'required');
        end if;
        if lower(v_no) = any (v_seen)
           or exists (select 1 from private.beam where lower(beam_no) = lower(v_no)) then
            perform private.block('beam_no', format('beam %s is already used: add a suffix, such as %s', v_no,
                                                    private.free_beam_no(v_no, v_seen)));
        end if;
        v_seen := v_seen || lower(v_no);
        v_count := private.num(v_row, 'count', v_quality.tana_count, true);
        v_beam := private.beam_rows(jsonb_build_array(v_row),
            v_quality.epi * v_quality.width_in + coalesce(v_quality.selvedge_ends, 0), v_count) -> 0;
        v_beams := v_beams || jsonb_build_array(v_beam || jsonb_build_object('count', private.txt(v_count)));
    end loop;
    if jsonb_array_length(v_beams) = 0 then
        perform private.block('beams_in', 'add a beam');
    end if;
    v_expected := round(v_rate * jsonb_array_length(v_beams), 6);
    v_amount := private.num(d, 'amount', v_expected, false);
    if v_owner = 'client' and (v_rate > 0 or v_amount > 0) then
        perform private.block('amount', 'a client''s beams have no supplier bill');
    end if;

    for v_beam in select value from jsonb_array_elements(v_beams) loop
        n := n + 1;
        perform private.movement(ctx, n, 'beam_receipt', 'beams_ready', 1, 'beam',
            private.owner_of(v_owner, v_who), jsonb_build_object('beam_id', v_beam ->> 'id'));
        v_creates := v_creates || ('beam:' || (v_beam ->> 'id'));
    end loop;
    if v_amount > 0 then
        v_due := (ctx ->> 'date')::date + v_party.credit_days;
        v_bill := private.post_bill(ctx, 1, jsonb_build_object('source_type', 'purchase', 'direction', 'payable',
            'party_id', v_party.id, 'bill_no', ctx ->> 'source_no', 'due_date', v_due, 'total', v_amount));
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'purchase_bill',
            'party_id', v_party.id, 'debit', 0, 'credit', v_amount));
        perform private.apply_advances(ctx, v_party.id, v_bill);
    end if;

    return private.result(jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id, 'owner', v_owner,
            'owner_party_id', v_who, 'order_id', v_order, 'quality_id', v_quality.id,
            'count', private.txt(v_quality.tana_count), 'lot_id', null, 'beams_in', v_beams,
            'rate', case when v_rate > 0 then private.txt(v_rate) end,
            'amount', case when v_amount > 0 then private.txt(v_amount) end, 'due_date', v_due,
            'vehicle_no', btrim(coalesce(d ->> 'vehicle_no', '')),
            'driver_name', btrim(coalesce(d ->> 'driver_name', ''))),
        v_party.id, array['order:' || v_order], v_creates);
end $$;
revoke all on function private.free_beam_no(text, text[]), private.doc_direct_beam(jsonb, jsonb)
    from public, anon, authenticated;

update private.integrity_check set fields = fields || 'direct_beam.amount'::text
 where 'debit_note.amount' = any (fields);

-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'direct_beam' then 'operations.direct_beam_receipt'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'attendance' then return private.doc_attendance(ctx, d);$a$,
         $b$when 'direct_beam' then return private.doc_direct_beam(ctx, d);
        when 'attendance' then return private.doc_attendance(ctx, d);$b$),
        -- CC-08: Sizing Output and client beams offer the suffix too
        ('private.beam_rows(jsonb,numeric,numeric)', $a$'beam ' || v_no || ' is already used'$a$,
         $b$'beam ' || v_no || ' is already used: add a suffix, such as ' || private.free_beam_no(v_no, v_seen)$b$),
        -- the beam's own count for its beam-end yarn
        ('private.doc_beam_finish(jsonb,jsonb)', $a$select x.data ->> 'count' into v_count$a$,
         $b$select coalesce(b.value ->> 'count', x.data ->> 'count') into v_count$b$),
        ('private.doc_beam_finish(jsonb,jsonb)', $a$('sizing_output', 'client_beams')$a$,
         $b$('sizing_output', 'client_beams', 'direct_beam')$b$),
        ('private.beam_order(uuid)', $a$('sizing_output', 'client_beams')$a$,
         $b$('sizing_output', 'client_beams', 'direct_beam')$b$),
        ('private.job_held(uuid)', $a$('sizing_output', 'client_beams')$a$,
         $b$('sizing_output', 'client_beams', 'direct_beam')$b$),
        ('private.beam_no(uuid)', $a$('sizing_output', 'client_beams')$a$,
         $b$('sizing_output', 'client_beams', 'direct_beam')$b$),
        ('private.check_beam_length()', $a$('sizing_output', 'client_beams')$a$,
         $b$('sizing_output', 'client_beams', 'direct_beam')$b$),
        ('private.check_stock_sources()', $a$array['sizing_out', 'beam_load',$a$,
         $b$array['sizing_out', 'beam_receipt', 'beam_load',$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
