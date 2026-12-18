-- P3-08 (BR-01, INV-E1, FIN-E1, FIN-E6): the pieces every posting function uses, and the downloads.
-- `ctx` is {post_id, user_id, source_id, source_no, date, version?}. A posting function calls claim_doc, posts
-- inside `begin ... exception when check_violation or unique_violation` (so a refusal leaves no rows), then
-- finish_doc. Line ids follow services/posting.py, so post the lines in the same order as the app.

create function private.claim_doc(p_doc uuid, p_rpc text, p_user uuid) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_claimed uuid;
begin
    insert into public.applied_doc (client_doc_id, rpc, user_id) values (p_doc, p_rpc, p_user)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is not null then
        return null;
    end if;
    return (select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
            from public.applied_doc where client_doc_id = p_doc);
end $$;

create function private.finish_doc(p_doc uuid, p_result jsonb) returns void
language sql security definer set search_path = '' as $$
    update public.applied_doc set result = p_result where client_doc_id = p_doc
$$;

create function private.line_id(p_post uuid, p_book text, p_number text) returns uuid
language sql immutable set search_path = '' as $$
    select md5(p_post::text || '|' || p_book || '|' || p_number)::uuid
$$;
create function private.line_id(p_post uuid, p_book text, p_number integer) returns uuid
language sql immutable set search_path = '' as $$
    select private.line_id(p_post, p_book, p_number::text)
$$;

create function private.line_row(ctx jsonb, p_book text, p_number integer) returns jsonb
language sql stable set search_path = '' as $$
    select jsonb_build_object(
        'id', private.line_id((ctx ->> 'post_id')::uuid, p_book, p_number),
        'source_id', ctx ->> 'source_id', 'source_no', ctx ->> 'source_no',
        'source_version', coalesce((ctx ->> 'version')::integer, 1),
        'created_by', ctx ->> 'user_id', 'created_at', now(), 'change_id', 0,
        'move_date', ctx ->> 'date', 'entry_date', ctx ->> 'date', 'bill_date', ctx ->> 'date',
        'pass_date', ctx ->> 'date', 'at', now())
$$;

create function private.post_movement(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.stock_movement
    select * from jsonb_populate_record(null::public.stock_movement, private.line_row(ctx, 'stock_movement', p_number) || line)
    returning id
$$;

create function private.post_ledger(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.ledger_line
    select * from jsonb_populate_record(null::public.ledger_line, private.line_row(ctx, 'ledger_line', p_number) || line)
    returning id
$$;

create function private.post_cash(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.cash_line
    select * from jsonb_populate_record(null::public.cash_line, private.line_row(ctx, 'cash_line', p_number) || line)
    returning id
$$;

create function private.post_bill(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.bill
    select * from jsonb_populate_record(null::public.bill, private.line_row(ctx, 'bill', p_number) || line)
    returning id
$$;

create function private.post_allocation(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.bill_allocation
    select * from jsonb_populate_record(null::public.bill_allocation, private.line_row(ctx, 'bill_allocation', p_number) || line)
    returning id
$$;

create function private.post_gatepass(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.gatepass
    select * from jsonb_populate_record(null::public.gatepass, private.line_row(ctx, 'gatepass', p_number) || line)
    returning id
$$;

create function private.post_gatepass_event(ctx jsonb, p_number integer, line jsonb) returns uuid
language sql security definer set search_path = '' as $$
    insert into public.gatepass_event
    select * from jsonb_populate_record(null::public.gatepass_event, private.line_row(ctx, 'gatepass_event', p_number) || line)
    returning id
$$;

-- Undo everything a document still has on the books. Rows keep their own dates, so a locked month refuses it.
create function private.reverse_source(ctx jsonb, p_reason text, p_required boolean default true) returns void
language plpgsql security definer set search_path = '' as $$
declare
    v_post   uuid := (ctx ->> 'post_id')::uuid;
    v_source uuid := (ctx ->> 'source_id')::uuid;
    v_common jsonb;
    v_table  text;
    v_row    jsonb;
    v_count  integer := 0;
    v_bill   record;
    v_pass   record;
    n        integer := 0;
begin
    v_common := jsonb_build_object('created_by', ctx ->> 'user_id', 'created_at', now(), 'change_id', 0,
                                   'source_version', coalesce((ctx ->> 'version')::integer, 1));
    foreach v_table in array array['stock_movement', 'ledger_line', 'cash_line', 'bill_allocation'] loop
        for v_row in execute format(
            'select to_jsonb(t) from public.%1$I t where t.source_id = $1 and t.reverses_id is null and not exists '
            '(select 1 from public.%1$I r where r.reverses_id = t.id) order by t.change_id for update', v_table)
            using v_source
        loop
            v_row := v_row || v_common || jsonb_build_object(
                'id', md5((v_row ->> 'id') || '|rev|' || v_post::text)::uuid, 'reverses_id', v_row ->> 'id')
                || case v_table
                    when 'stock_movement' then jsonb_build_object('quantity', -(v_row ->> 'quantity')::numeric)
                    when 'ledger_line' then jsonb_build_object('debit', v_row -> 'credit', 'credit', v_row -> 'debit')
                    when 'cash_line' then jsonb_build_object('money_in', v_row -> 'money_out',
                                                             'money_out', v_row -> 'money_in')
                    else jsonb_build_object('amount', -(v_row ->> 'amount')::numeric) end;
            execute format('insert into public.%1$I select * from jsonb_populate_record(null::public.%1$I, $1)',
                           v_table) using v_row;
            v_count := v_count + 1;
        end loop;
    end loop;

    for v_bill in select b.id from public.bill b where b.source_id = v_source
                  and not exists (select 1 from public.bill_void v where v.bill_id = b.id)
                  order by b.id for update
    loop
        if (select coalesce(sum(a.amount), 0) from public.bill_allocation a
            where a.bill_id = v_bill.id and a.source_type <> 'advance') <> 0 then
            raise exception 'the bill is already paid by another entry' using errcode = '23514';
        end if;
        -- an advance used on this bill goes back to its payment
        for v_row in select to_jsonb(a) from public.bill_allocation a where a.bill_id = v_bill.id
                     and a.source_type = 'advance' and a.reverses_id is null and not exists
                     (select 1 from public.bill_allocation r where r.reverses_id = a.id) order by a.id
        loop
            insert into public.bill_allocation select * from jsonb_populate_record(null::public.bill_allocation,
                v_row || jsonb_build_object('id', md5((v_row ->> 'id') || '|rev|' || v_post::text)::uuid,
                    'reverses_id', v_row ->> 'id', 'amount', -(v_row ->> 'amount')::numeric,
                    'created_by', ctx ->> 'user_id', 'created_at', now(), 'change_id', 0));
        end loop;
        n := n + 1;
        insert into public.bill_void (id, bill_id, void_date, reason, created_by)
        values (md5(v_bill.id::text || '|void|' || v_post::text)::uuid, v_bill.id, (ctx ->> 'date')::date, p_reason,
                (ctx ->> 'user_id')::uuid);
    end loop;
    v_count := v_count + n;

    n := 0;
    for v_pass in select g.id from public.gatepass g where g.source_id = v_source
                  and not exists (select 1 from public.gatepass_event e where e.gatepass_id = g.id and e.kind = 'voided')
                  order by g.id
    loop
        n := n + 1;
        insert into public.gatepass_event (id, gatepass_id, kind, at, reason, created_by)
        values (md5(v_pass.id::text || '|voided|' || v_post::text)::uuid, v_pass.id, 'voided', now(), p_reason,
                (ctx ->> 'user_id')::uuid);
    end loop;

    if p_required and v_count + n = 0 then
        raise exception 'nothing left to cancel' using errcode = '23514';
    end if;
end $$;

revoke all on function private.claim_doc(uuid, text, uuid), private.finish_doc(uuid, jsonb),
    private.line_id(uuid, text, text), private.line_id(uuid, text, integer), private.line_row(jsonb, text, integer),
    private.reverse_source(jsonb, text, boolean) from public, anon, authenticated;
revoke all on function private.post_movement(jsonb, integer, jsonb),
    private.post_ledger(jsonb, integer, jsonb),
    private.post_cash(jsonb, integer, jsonb),
    private.post_bill(jsonb, integer, jsonb),
    private.post_allocation(jsonb, integer, jsonb),
    private.post_gatepass(jsonb, integer, jsonb),
    private.post_gatepass_event(jsonb, integer, jsonb)
    from public, anon, authenticated;

-- downloads: amounts travel as text so they stay exact; RLS applies (security invoker)

create function public.sf_pull_accounts(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('opening_balance', t.opening_balance::text) from public.account t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_accounts(bigint, integer) from public, anon;
grant execute on function public.sf_pull_accounts(bigint, integer) to authenticated;

create function public.sf_pull_stock_movements(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('quantity', t.quantity::text) from public.stock_movement t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_stock_movements(bigint, integer) from public, anon;
grant execute on function public.sf_pull_stock_movements(bigint, integer) to authenticated;

create function public.sf_pull_ledger_lines(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('debit', t.debit::text, 'credit', t.credit::text) from public.ledger_line t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_ledger_lines(bigint, integer) from public, anon;
grant execute on function public.sf_pull_ledger_lines(bigint, integer) to authenticated;

create function public.sf_pull_cash_lines(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('money_in', t.money_in::text, 'money_out', t.money_out::text) from public.cash_line t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_cash_lines(bigint, integer) from public, anon;
grant execute on function public.sf_pull_cash_lines(bigint, integer) to authenticated;

create function public.sf_pull_bills(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('total', t.total::text) from public.bill t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_bills(bigint, integer) from public, anon;
grant execute on function public.sf_pull_bills(bigint, integer) to authenticated;

create function public.sf_pull_bill_voids(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) from public.bill_void t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_bill_voids(bigint, integer) from public, anon;
grant execute on function public.sf_pull_bill_voids(bigint, integer) to authenticated;

create function public.sf_pull_bill_allocations(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('amount', t.amount::text) from public.bill_allocation t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_bill_allocations(bigint, integer) from public, anon;
grant execute on function public.sf_pull_bill_allocations(bigint, integer) to authenticated;

create function public.sf_pull_gatepasses(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('quantity', t.quantity::text) from public.gatepass t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_gatepasses(bigint, integer) from public, anon;
grant execute on function public.sf_pull_gatepasses(bigint, integer) to authenticated;

create function public.sf_pull_gatepass_events(since bigint, max_rows integer default 500)
returns setof jsonb language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) from public.gatepass_event t
    where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;
revoke all on function public.sf_pull_gatepass_events(bigint, integer) from public, anon;
grant execute on function public.sf_pull_gatepass_events(bigint, integer) to authenticated;
