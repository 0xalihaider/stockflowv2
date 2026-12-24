-- P7-10 (PRD Part 9 §5.1; FIN-11): Received Now on a sale makes a real receipt, as Paid Now makes a payment.
do $mig$
declare
    s     record;
    v_src text;
    v_from integer;
    v_to   integer;
begin
    -- the sale no longer posts the money itself
    v_src := pg_get_functiondef('private.doc_sale(jsonb,jsonb,text)'::regprocedure);
    v_from := position('if v_recv > 0 then
        perform private.post_cash' in v_src);
    v_to := position('perform private.apply_advances(ctx, v_party.id, v_bill, 0,' in v_src);
    if v_from = 0 or v_to < v_from then
        raise exception 'private.doc_sale is not as expected';
    end if;
    v_src := left(v_src, v_from - 1) || 'if v_recv <= 0 then
        perform private.apply_advances(ctx, v_party.id, v_bill);
    end if;' || substr(v_src, v_to + position(';' in substr(v_src, v_to)));
    if position($a$'received_now', private.txt(v_recv),$a$ in v_src) = 0 then
        raise exception 'private.doc_sale is not as expected';
    end if;
    execute replace(v_src, $a$'received_now', private.txt(v_recv),$a$,
        $b$'received_now', private.txt(v_recv), 'receipt_id', d ->> 'receipt_id', 'receipt_no', d ->> 'receipt_no',$b$);

    for s in select * from (values
        ($a$    if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then$a$,
         $b$    if p_type in ('sales_invoice', 'other_sale')
            and coalesce((v_built -> 'data' ->> 'received_now')::numeric, 0) > 0 then
        v_note_id := (v_built -> 'data' ->> 'receipt_id')::uuid;
        v_take := least((v_built -> 'data' ->> 'received_now')::numeric, private.bill_balance(v_bill));
        v_child_ctx := ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 4),
            'source_id', v_note_id, 'source_no', v_built -> 'data' ->> 'receipt_no');
        v_note := private.doc_receipt(v_child_ctx, jsonb_build_object('date', ctx ->> 'date',
            'party_id', v_built ->> 'party_id', 'amount', v_built -> 'data' ->> 'received_now',
            'account_id', v_built -> 'data' ->> 'received_into',
            'notes', 'Received with ' || (ctx ->> 'source_no'),
            'allocations', case when v_take > 0 then jsonb_build_array(jsonb_build_object('bill_id', v_bill,
                'amount', private.txt(v_take))) else '[]'::jsonb end));
        perform private.store_document(v_note_id, 'receipt', v_child_ctx, v_note, v_version, p_creator, v_id);
        perform private.apply_advances(ctx, (v_built ->> 'party_id')::uuid, v_bill);
    end if;
    if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then$b$)
    ) v(old, new)
    loop
        v_src := pg_get_functiondef('private.post_document(text,jsonb,jsonb,jsonb,uuid,text,boolean)'::regprocedure);
        if position(s.old in v_src) = 0 then
            raise exception 'private.post_document is not as expected';
        end if;
        execute replace(v_src, s.old, s.new);
    end loop;
end $mig$;

-- Dispatch Gatepass cannot be switched off while goods wait to leave (BR-17)
do $mig$
declare
    v_src text := pg_get_functiondef('private.off_blockers(text)'::regprocedure);
    v_old text := $a$or (p_key = 'multi_unit_packed' and m.place = 'packed')$a$;
begin
    if position(v_old in v_src) = 0 then
        raise exception 'private.off_blockers is not as expected';
    end if;
    execute replace(v_src, v_old, v_old || $b$
            or (p_key = 'dispatch_gatepass' and m.place = 'sold_awaiting_dispatch')$b$);
end $mig$;
