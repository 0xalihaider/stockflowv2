-- PF-19 (PERM-17, CC-71): a request posts nothing, only a holder of the flag decides it, and it posts once.
-- No document type asks for approval yet, so Make Payment is given the large-expense rule. Rolled back.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000a1'), ('eeeeeeee-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('eeeeeeee-0000-0000-0000-0000000000a1', 'Ask Owner', 'owner'),
    ('eeeeeeee-0000-0000-0000-0000000000b1', 'Ask Accountant', 'accountant');
insert into public.party (id, party_code, party_name, party_type, roles, created_by)
    values ('eeeeeeee-0000-0000-0000-0000000000f1', 'P-ASK', 'Ask Supplier', 'Company', array['Supplier'],
            'eeeeeeee-0000-0000-0000-0000000000a1');
insert into public.account (id, name, type, opening_balance, opening_date)
    values ('eeeeeeee-0000-0000-0000-0000000000f2', 'Ask Cash', 'Cash', 0, '2026-12-01');

create or replace function private.approval_kind(p_type text, d jsonb, p_party uuid) returns text
language sql stable set search_path = '' as $$
    select case when p_type = 'payment' then private.large_expense((d ->> 'amount')::numeric) end
$$;

create function pg_temp.pay(p_id uuid, p_version integer, p_no text, p_amount text, extra jsonb) returns jsonb
language sql as $$
    with x as (select gen_random_uuid() as doc)
    select public.sf_save_document(jsonb_build_object('client_doc_id', doc, 'id', p_id, 'doc_type', 'payment',
        'action', 'save', 'base_version', p_version, 'post_id', doc, 'doc_no', p_no, 'reason', 'test',
        'device_code', '', 'data', jsonb_build_object('date', '2026-12-10',
            'party_id', 'eeeeeeee-0000-0000-0000-0000000000f1', 'amount', p_amount,
            'account_id', 'eeeeeeee-0000-0000-0000-0000000000f2', 'allocations', '[]'::jsonb)) || extra) from x
$$;

create function pg_temp.decide(p_doc uuid, p_id uuid, p_version integer, p_decision text, p_reason text)
returns jsonb language sql as $$
    select public.sf_decide_approval(jsonb_build_object('client_doc_id', p_doc, 'id', p_id, 'base_version', p_version,
        'decision', p_decision, 'reason', p_reason, 'post_id', p_doc,
        'data', jsonb_build_object('amount', '1')))  -- an approver cannot change what was asked
$$;

do $$
declare
    boss text := 'eeeeeeee-0000-0000-0000-0000000000a1';
    clerk text := 'eeeeeeee-0000-0000-0000-0000000000b1';
    ask jsonb := '{"request": "large_expense"}';
    r jsonb;
    v_one uuid := gen_random_uuid();
    v_two uuid := gen_random_uuid();
    v_ok uuid := gen_random_uuid();
    row public.document;
begin
    perform set_config('request.jwt.claim.sub', clerk, true);
    -- the client cannot skip the request, or call itself approved
    r := pg_temp.pay(v_one, 0, 'PV-7001', '60000', '{"status": "active", "approved": true}');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'approval:%', r::text;
    assert not exists (select 1 from public.cash_line where source_id = v_one), 'unapproved money moved';

    r := pg_temp.pay(v_one, 0, 'PV-7001', '60000', ask);
    assert r ->> 'status' = 'applied', r::text;
    select * into row from public.document where id = v_one;
    assert row.status = 'pending' and row.approval_kind = 'large_expense'
        and (row.data ->> 'amount')::numeric = 60000, row.status || row.data::text;
    assert not exists (select 1 from public.cash_line where source_id = v_one)
        and not exists (select 1 from public.ledger_line where source_id = v_one), 'a request posted';

    r := pg_temp.decide(gen_random_uuid(), v_one, 1, 'approve', 'mine');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM:%', 'decided own request: ' || r::text;

    perform set_config('request.jwt.claim.sub', boss, true);
    r := pg_temp.decide(gen_random_uuid(), v_one, 1, 'approve', ' ');
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'reason:%', r::text;
    r := pg_temp.decide(v_ok, v_one, 1, 'approve', 'checked');
    assert r ->> 'status' = 'applied', r::text;
    r := pg_temp.decide(v_ok, v_one, 1, 'approve', 'checked');
    assert r ->> 'status' = 'duplicate', r::text;
    r := pg_temp.decide(gen_random_uuid(), v_one, 2, 'approve', 'again');
    assert r ->> 'status' = 'conflict', 'approved twice: ' || r::text;
    select * into row from public.document where id = v_one;
    assert row.status = 'active' and row.decided_by::text = boss and row.decision_reason = 'checked'
        and row.created_by::text = clerk, row.status;
    assert (select sum(money_out) from public.cash_line where source_id = v_one) = 60000, 'posted once, as asked';

    perform set_config('request.jwt.claim.sub', clerk, true);
    r := pg_temp.pay(v_two, 0, 'PV-7002', '70000', ask);
    assert r ->> 'status' = 'applied', r::text;
    perform set_config('request.jwt.claim.sub', boss, true);
    r := pg_temp.decide(gen_random_uuid(), v_two, 1, 'reject', 'too dear');
    assert r ->> 'status' = 'applied', r::text;
    select * into row from public.document where id = v_two;
    assert row.status = 'cancelled' and row.cancel_reason = 'too dear' and row.decided_by::text = boss, row.status;
    assert not exists (select 1 from public.cash_line where source_id = v_two), 'a rejected request posted';
    assert (select count(*) from public.audit_log where action in ('Approved', 'Rejected')
            and entity_id in (v_one::text, v_two::text)) = 2, 'both decisions are audited';

    -- a holder of the flag needs no request
    r := pg_temp.pay(gen_random_uuid(), 0, 'PV-7003', '80000', '{}');
    assert r ->> 'status' = 'applied', r::text;
    assert private.over_receipt(103, 100) is null and private.large_advance(25000) is null;
    perform set_config('request.jwt.claim.sub', clerk, true);
    assert private.over_receipt(103, 100) is null and private.over_receipt(105, 100) = 'over_receipt';
    assert private.large_advance(20000) is null and private.large_advance(25000) = 'large_advance';
    assert private.credit_override(true) = 'credit_override' and private.credit_override(false) is null;
    raise notice 'Approval request checks passed';
end $$;
rollback;
