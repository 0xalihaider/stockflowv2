-- IV-10 (PRD Part 8 §4.5, Part 9 §5.6; BR-43, BR-56, FIN-24): Waste Disposal > Sell makes a real Other Sale.
insert into public.field_def (key, required, has_default, flag, system) values ('waste_disposal.rate', false, false, null, false)
on conflict (key) do nothing;

do $mig$
declare
    s     record;
    v_src text;
begin
    for s in select * from (values
        ('private.doc_waste_disposal(jsonb,jsonb)',
         $a$perform private.block('action', 'selling waste comes with Other Sales');$a$,
         $b$perform private.num(d, 'rate', null, true);$b$),
        ('private.doc_waste_disposal(jsonb,jsonb)',
         $a$if v_action = 'return_client' then
        v_to := v_party;
    elsif v_action = 'give_away' then$a$,
         $b$if v_action = 'return_client' then
        v_to := v_party;
    elsif v_action in ('give_away', 'sell') then$b$),
        ('private.doc_waste_disposal(jsonb,jsonb)',
         $a$    loop
        v_part := least(v_left, g.lbs);$a$,
         $b$    loop
        exit when v_action = 'sell';  -- the sale moves the stock itself
        v_part := least(v_left, g.lbs);$b$),
        ('private.doc_waste_disposal(jsonb,jsonb)',
         $a$'disposal_reason', v_reason, 'notes', btrim(coalesce(d ->> 'notes', '')), 'taken', v_taken),$a$,
         $b$'disposal_reason', v_reason, 'notes', btrim(coalesce(d ->> 'notes', '')), 'taken', v_taken)
            || case when v_action = 'sell' then jsonb_build_object('rate', private.txt(private.num(d, 'rate', null, true)),
                    'other_sale_id', d ->> 'other_sale_id', 'other_sale_no', d ->> 'other_sale_no')
                else '{}'::jsonb end,$b$),
        ('private.post_document(text,jsonb,jsonb,jsonb,uuid,text,boolean)',
         $a$    if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then$a$,
         $b$    if p_type = 'waste_disposal' and v_built -> 'data' ->> 'action' = 'sell' then
        if not private.has_perm('sales.other_sales', 'add') then
            perform private.block('action', 'your role cannot add Other Sales');
        end if;
        v_note_id := (v_built -> 'data' ->> 'other_sale_id')::uuid;
        v_child_ctx := ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 3),
            'source_id', v_note_id, 'source_no', v_built -> 'data' ->> 'other_sale_no');
        v_note := private.doc_sale(v_child_ctx, jsonb_build_object('date', ctx ->> 'date',
            'party_id', v_built ->> 'party_id', 'notes', 'Sold with ' || (ctx ->> 'source_no'),
            'lines', jsonb_build_array(jsonb_build_object('item', 'waste|' || (v_built -> 'data' ->> 'waste_source'),
                'quantity', v_built -> 'data' ->> 'lbs', 'rate', v_built -> 'data' ->> 'rate'))), 'other_sale');
        if private.approval_kind('other_sale', v_note -> 'data' || jsonb_build_object('date', ctx ->> 'date'),
                                 (v_note ->> 'party_id')::uuid) is not null then
            perform private.block('party_id', 'over the credit limit: make this sale in Other Sales');
        end if;
        perform private.store_document(v_note_id, 'other_sale', v_child_ctx, v_note, v_version, p_creator, v_id);
    end if;
    if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then$b$)
    ) v(fn, old, new)
    loop
        v_src := pg_get_functiondef(s.fn::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception '% is not as expected: %', s.fn, s.old;
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $mig$;
