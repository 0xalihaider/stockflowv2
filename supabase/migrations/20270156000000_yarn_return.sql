-- OP-01 to OP-04 (PRD v3 Part 6 §2.2; BR-31, FIN-20, F-37, CC-02): Yarn Purchase Return as a document. It travels by
-- sf_save_document and sf_pull_documents, which give it permissions, idempotency, reversal and audit. Keep in step
-- with services/ops/purchase_return.py.

alter table public.ledger_line
    drop constraint ledger_line_source_type_check,
    add constraint ledger_line_source_type_check check (source_type in ('bora', 'sizing_bill', 'purchase_bill',
        'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return',
        'cheque_bounce', 'manual', 'opening', 'debit_note', 'purchase_return'));
alter table public.bill_allocation
    drop constraint bill_allocation_source_type_check,
    add constraint bill_allocation_source_type_check check (source_type in ('payment', 'receipt', 'sales_return',
        'advance', 'debit_note', 'purchase_return'));

insert into public.field_def (key, required, has_default, flag, system) values
    ('yarn_return.doc_no', false, false, null, true),
    ('yarn_return.date', false, false, null, true),
    ('yarn_return.status', false, false, null, true),
    ('yarn_return.created_by', false, false, null, true),
    ('yarn_return.party_id', true, false, null, false),
    ('yarn_return.entry_id', true, false, null, false),
    ('yarn_return.lot_id', true, false, null, false),
    ('yarn_return.bags', false, false, null, false),
    ('yarn_return.lbs', true, true, null, false),
    ('yarn_return.rate_per_lb', false, false, null, false),
    ('yarn_return.amount', false, false, null, false),
    ('yarn_return.return_reason', true, false, null, false),
    ('yarn_return.vehicle_no', false, false, null, false),
    ('yarn_return.driver_name', false, false, null, false);
update public.field_def set reveals = '{yarn_return.amount}' where key = 'yarn_return.rate_per_lb';
update public.field_def set reveals = '{yarn_return.rate_per_lb}' where key = 'yarn_return.amount';
update public.field_def set reveals = reveals || '{yarn_return.rate_per_lb,yarn_return.amount}'::text[]
 where key = 'bora_entry.rate_per_10';

create function private.doc_yarn_return(ctx jsonb, d jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_entry  public.document;
    v_party  public.party;
    v_line   jsonb;
    v_place  text;
    v_bags   numeric;
    v_per    numeric;
    v_lbs    numeric;
    v_have   numeric;
    v_rate   numeric;
    v_amount numeric;
    v_bill   uuid;
    v_take   numeric;
    v_reason text := btrim(coalesce(d ->> 'return_reason', ''));
begin
    select * into v_entry from public.document
     where id = nullif(d ->> 'entry_id', '')::uuid and doc_type = 'bora_entry' and status = 'active';
    if not found then
        perform private.block('entry_id', 'choose a Bora Entry');
    end if;
    if v_entry.data ->> 'owner' = 'client' then
        perform private.block('entry_id', 'is client yarn: use the Job Work yarn return');
    end if;
    if coalesce(d ->> 'party_id', '') <> '' and (d ->> 'party_id')::uuid <> v_entry.party_id then
        perform private.block('entry_id', 'is not this supplier''s entry');
    end if;
    v_party := private.need_party(v_entry.party_id::text, null);
    select value into v_line from jsonb_array_elements(v_entry.data -> 'lines') where value ->> 'id' = d ->> 'lot_id';
    if v_line is null then
        perform private.block('lot_id', 'choose a lot of this Bora Entry');
    end if;
    v_place := case v_line ->> 'use' when 'Tana' then 'tana_store' else 'bana_store' end;
    v_bags := private.num(d, 'bags', 0, false);
    v_per := coalesce((v_line ->> 'lbs_per_bag')::numeric, 0);
    v_lbs := private.num(d, 'lbs', case when v_bags > 0 and v_per > 0 then round(v_bags * v_per, 6) end, true);
    select coalesce(sum(quantity), 0) into v_have from public.stock_movement
     where place = v_place and lot_id = (v_line ->> 'id')::uuid and owner = 'own';
    if v_lbs > v_have then
        perform private.block('lbs', format('only %s lbs of lot %s are in store', private.txt(v_have),
                                            v_line ->> 'lot_no'));
    end if;
    if v_reason = '' then
        perform private.block('return_reason', 'required');
    end if;
    v_rate := coalesce((v_line ->> 'rate_per_lb')::numeric, (v_line ->> 'rate_per_10')::numeric / 10);
    v_amount := round(v_lbs * v_rate, 6);

    perform private.movement(ctx, 1, 'purchase_return', v_place, -v_lbs, 'lbs', private.owner_of('own', null),
                             jsonb_build_object('lot_id', v_line ->> 'id'));
    if v_amount > 0 then
        perform private.post_ledger(ctx, 1, jsonb_build_object('source_type', 'purchase_return',
            'party_id', v_party.id, 'debit', v_amount, 'credit', 0));
        select b.id into v_bill from public.bill b where b.source_id = v_entry.id
           and not exists (select 1 from public.bill_void x where x.bill_id = b.id);
        v_take := least(v_amount, private.bill_balance(v_bill));
        if v_bill is not null and v_take > 0 then
            perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'purchase_return',
                'bill_id', v_bill, 'amount', v_take));
        end if;
    end if;

    return private.result(jsonb_build_object('date', ctx ->> 'date', 'party_id', v_party.id, 'entry_id', v_entry.id,
            'lot_id', v_line ->> 'id', 'lot_no', v_line ->> 'lot_no', 'use', v_line ->> 'use',
            'bags', private.txt(v_bags), 'lbs', private.txt(v_lbs), 'rate_per_lb', private.txt(v_rate),
            'amount', private.txt(v_amount), 'return_reason', v_reason,
            'vehicle_no', btrim(coalesce(d ->> 'vehicle_no', '')),
            'driver_name', btrim(coalesce(d ->> 'driver_name', ''))),
        v_party.id, array['lot:' || (v_line ->> 'id')], '{}');
end $$;
revoke all on function private.doc_yarn_return(jsonb, jsonb) from public, anon, authenticated;

-- INV-R1: a return takes yarn out of the stores (twin of services/reconciliation.py)
-- FIN-07: what the bill could not take is a supplier advance, used on the next bill
-- small changes inside long functions; the migration stops if the expected text is not there
do $$
declare
    s record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_menu(text)', $a$case p_type$a$,
         $b$case p_type
        when 'yarn_return' then 'operations.purchase_return'$b$),
        ('private.apply_document_unchecked(text,jsonb,jsonb,jsonb)',
         $a$when 'attendance' then return private.doc_attendance(ctx, d);$a$,
         $b$when 'yarn_return' then return private.doc_yarn_return(ctx, d);
        when 'attendance' then return private.doc_attendance(ctx, d);$b$),
        ('private.apply_advances(jsonb,uuid,uuid,numeric)', $a$('payment', 'debit_note')$a$,
         $b$('payment', 'debit_note', 'yarn_return')$b$),
        ('private.check_stock_sources()', $a$array['bora', 'sizing_in',$a$,
         $b$array['bora', 'purchase_return', 'sizing_in',$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected', s.fn;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $$;
