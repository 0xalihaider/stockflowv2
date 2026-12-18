-- P3-08, P3-09: the server posting helpers, with a made-up three-book document. Rolled back.
begin;
insert into auth.users values ('c0000000-0000-0000-0000-0000000000a1');
insert into public.party (id, party_code, party_name, party_type, roles, created_by) values
    ('c0000000-0000-0000-0000-0000000000f1', 'P-POST', 'Mills', 'Company', array['Supplier'],
     'c0000000-0000-0000-0000-0000000000a1');
insert into public.account (id, name, type, opening_balance, opening_date) values
    ('c0000000-0000-0000-0000-0000000000f2', 'Cash', 'Cash', 550000, '2026-12-01');

create function pg_temp.purchase(p jsonb) returns jsonb language plpgsql as $$
declare
    v_doc uuid := (p ->> 'client_doc_id')::uuid;
    v_result jsonb := private.claim_doc(v_doc, 'test', 'c0000000-0000-0000-0000-0000000000a1');
    ctx jsonb := p || jsonb_build_object('post_id', v_doc, 'user_id', 'c0000000-0000-0000-0000-0000000000a1');
    v_bill uuid;
begin
    if v_result is not null then
        return v_result;
    end if;
    begin
        perform private.post_movement(ctx, 1, jsonb_build_object('source_type', 'bora', 'place', 'tana_store',
            'quantity', 500, 'unit', 'lbs', 'owner', 'own', 'lot_id', 'c0000000-0000-0000-0000-0000000000f3'));
        perform private.post_ledger(ctx, 1, '{"source_type": "bora", "credit": 300000, "debit": 0,
            "party_id": "c0000000-0000-0000-0000-0000000000f1"}');
        v_bill := private.post_bill(ctx, 1, '{"source_type": "bora", "direction": "payable", "bill_no": "BE-1",
            "party_id": "c0000000-0000-0000-0000-0000000000f1", "due_date": "2026-12-31", "total": 300000}');
        perform private.post_ledger(ctx, 2, jsonb_build_object('source_type', 'payment', 'credit', 0,
            'debit', p -> 'paid', 'party_id', 'c0000000-0000-0000-0000-0000000000f1'));
        perform private.post_cash(ctx, 1, jsonb_build_object('source_type', 'payment', 'money_in', 0,
            'money_out', p -> 'paid', 'account_id', 'c0000000-0000-0000-0000-0000000000f2'));
        perform private.post_allocation(ctx, 1, jsonb_build_object('source_type', 'payment', 'bill_id', v_bill,
            'amount', p -> 'paid'));
        v_result := '{"status": "applied"}';
    exception when check_violation then
        v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;

create function pg_temp.totals() returns numeric[] language sql as $$
    select array[
        (select coalesce(sum(quantity), 0) from public.stock_movement),
        (select coalesce(sum(debit - credit), 0) from public.ledger_line),
        (select coalesce(sum(money_in - money_out), 0) from public.cash_line),
        (select coalesce(sum(amount), 0) from public.bill_allocation)]
$$;

do $$
declare r jsonb; d jsonb; ctx jsonb;
    doc constant uuid := 'c0000000-0000-0000-0000-0000000000d1';
begin
    assert private.line_id('11111111-1111-1111-1111-111111111111', 'ledger_line', 1)
           = '49309a30-19eb-4b42-a072-d76d84bb9423', private.line_id(
               '11111111-1111-1111-1111-111111111111', 'ledger_line', 1)::text;

    d := jsonb_build_object('client_doc_id', gen_random_uuid(), 'source_id', doc, 'source_no', 'BE-1',
        'date', '2026-12-18', 'paid', 300001);
    r := pg_temp.purchase(d);                                        -- fails on the last line
    assert r ->> 'status' = 'rejected', r::text;
    assert pg_temp.totals() = array[0, 0, 0, 0]::numeric[] and not exists (select 1 from public.bill),
           'a refused document left rows';
    r := pg_temp.purchase(d);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'rejected', r::text;

    d := d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'paid', 200000);
    r := pg_temp.purchase(d);
    assert r ->> 'status' = 'applied', r::text;
    assert pg_temp.purchase(d) ->> 'status' = 'duplicate';
    assert pg_temp.totals() = array[500, -100000, -200000, 200000]::numeric[], pg_temp.totals()::text;

    ctx := jsonb_build_object('post_id', gen_random_uuid(), 'source_id', doc, 'source_no', 'BE-1',
        'date', '2026-12-19', 'user_id', 'c0000000-0000-0000-0000-0000000000a1');
    -- a locked month takes nothing, not even a reversal dated outside it
    insert into public.month_lock (month, locked, locked_by)
    values ('2026-12-01', true, 'c0000000-0000-0000-0000-0000000000a1');
    begin
        perform private.reverse_source(ctx || '{"date": "2027-01-05"}', 'typed wrong');
        raise exception 'reversed inside a locked month';
    exception when check_violation then
        assert sqlerrm like '%locked%', sqlerrm;
    end;
    d := d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'source_id', gen_random_uuid(), 'paid', 1);
    r := pg_temp.purchase(d);
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like '%locked%', r::text;
    update public.month_lock set locked = false;

    perform private.reverse_source(ctx, 'typed wrong');
    assert pg_temp.totals() = array[0, 0, 0, 0]::numeric[], pg_temp.totals()::text;
    assert (select status from public.bill_status) = 'Cancelled';
    begin
        perform private.reverse_source(ctx || jsonb_build_object('post_id', gen_random_uuid()), 'again');
        raise exception 'reversed twice';
    exception when check_violation then null;
    end;

    set local role authenticated;
    begin
        perform private.post_ledger(ctx, 9, '{}');
        raise exception 'a client may call a posting helper';
    exception when insufficient_privilege then null;
    end;
    assert (select count(*) from public.sf_pull_stock_movements(0)) = 0;     -- not a user: RLS shows nothing
    reset role;
    assert jsonb_typeof((select x -> 'quantity' from public.sf_pull_stock_movements(0) x limit 1)) = 'string';
    assert (select count(*) from public.sf_pull_month_locks(0)) = 1;
    raise notice 'Posting checks passed';
end $$;
rollback;
