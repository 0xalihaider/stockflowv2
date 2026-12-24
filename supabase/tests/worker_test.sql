-- P6R-05: the Worker Ledger (BR-01, FIN-60, SYNC-31, INV-E1, F-41). Rolled back.
begin;
insert into auth.users values ('e1000000-0000-0000-0000-0000000000a1'), ('e1000000-0000-0000-0000-0000000000b1'),
    ('e1000000-0000-0000-0000-0000000000c1'), ('e1000000-0000-0000-0000-0000000000d1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e1000000-0000-0000-0000-0000000000a1', 'W Owner', 'owner'),
    ('e1000000-0000-0000-0000-0000000000b1', 'W Manager', 'manager'),
    ('e1000000-0000-0000-0000-0000000000c1', 'W Accountant', 'accountant'),
    ('e1000000-0000-0000-0000-0000000000d1', 'W Viewer', 'viewer');
update public.role_flag set view_salaries = (role in ('owner', 'accountant'));  -- rpc_test leaves it on for all
update public.role_permission set can_view = false where sub_menu = 'payroll.worker_ledger' and role in ('manager', 'viewer');
insert into public.party (id, party_code, party_name, party_type, roles, created_by) values
    ('e1000000-0000-0000-0000-0000000000f1', 'P-WORK', 'Mills', 'Company', array['Supplier'],
     'e1000000-0000-0000-0000-0000000000a1');
insert into public.account (id, name, type, opening_balance, opening_date) values
    ('e1000000-0000-0000-0000-0000000000f2', 'Cash', 'Cash', 550000, '2026-12-01');
insert into public.employee (id, name, job, pay_type) values
    ('e1000000-0000-0000-0000-0000000000f3', 'Akram', 'Weaver', 'Per meter');

create function pg_temp.ctx(post uuid, doc uuid) returns jsonb language sql as $$
    select jsonb_build_object('post_id', post, 'source_id', doc, 'source_no', 'X-1', 'date', '2026-12-18',
        'user_id', 'e1000000-0000-0000-0000-0000000000a1')
$$;

-- a made-up document writing all four books, the way a posting function does
create function pg_temp.save(p_doc uuid, p_source uuid, p_paid numeric) returns jsonb language plpgsql as $$
declare
    ctx jsonb := pg_temp.ctx(p_doc, p_source);
    v_result jsonb := private.claim_doc(p_doc, 'test', 'e1000000-0000-0000-0000-0000000000a1');
begin
    if v_result is not null then
        return v_result;
    end if;
    begin
        perform private.post_movement(ctx, 1, '{"source_type": "bora", "place": "tana_store", "quantity": 500,
            "unit": "lbs", "owner": "own", "lot_id": "e1000000-0000-0000-0000-0000000000f4"}');
        perform private.post_ledger(ctx, 1, '{"source_type": "bora", "credit": 1000, "debit": 0,
            "party_id": "e1000000-0000-0000-0000-0000000000f1"}');
        perform private.post_cash(ctx, 1, '{"source_type": "wages", "money_in": 0, "money_out": 8000,
            "account_id": "e1000000-0000-0000-0000-0000000000f2"}');
        perform private.post_worker(ctx, 1, '{"source_type": "test", "kind": "earned", "amount": 10000.10,
            "employee_id": "e1000000-0000-0000-0000-0000000000f3"}');
        perform private.post_worker(ctx, 2, jsonb_build_object('source_type', 'pay_worker', 'kind', 'paid',
            'amount', -p_paid, 'employee_id', 'e1000000-0000-0000-0000-0000000000f3'));
        v_result := '{"status": "applied"}';
    exception when check_violation then
        v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(p_doc, v_result);
    return v_result;
end $$;

create function pg_temp.totals() returns numeric[] language sql as $$
    select array[
        (select coalesce(sum(quantity), 0) from public.stock_movement where source_no = 'X-1'),
        (select coalesce(sum(debit - credit), 0) from public.ledger_line where source_no = 'X-1'),
        (select coalesce(sum(money_in - money_out), 0) from public.cash_line where source_no = 'X-1'),
        (select coalesce(sum(amount), 0) from public.worker_line)]
$$;

do $$
declare r jsonb; ctx jsonb; u text; n integer; line jsonb;
    doc constant uuid := 'e1000000-0000-0000-0000-000000000001';
    post constant uuid := 'e1000000-0000-0000-0000-000000000002';
    who constant uuid := 'e1000000-0000-0000-0000-0000000000f3';
begin
    r := pg_temp.save(gen_random_uuid(), doc, -1);                  -- the last line is refused
    assert r ->> 'status' = 'rejected', r::text;
    assert pg_temp.totals() = array[0, 0, 0, 0]::numeric[]
           and not exists (select 1 from public.stock_movement where source_no = 'X-1'), 'a refused save left rows';

    r := pg_temp.save(post, doc, 8000);
    assert r ->> 'status' = 'applied', r::text;
    assert pg_temp.save(post, doc, 8000) ->> 'status' = 'duplicate';
    assert pg_temp.totals() = array[500, -1000, -8000, 2000.10]::numeric[], pg_temp.totals()::text;
    assert exists (select 1 from public.worker_line where id = private.line_id(post, 'worker_line', 1));
    assert (select balance from public.worker_balance where employee_id = who) = 2000.10;

    begin
        update public.worker_line set amount = 1;
        raise exception 'updated';
    exception when restrict_violation then null;
    end;
    begin
        delete from public.worker_line;
        raise exception 'deleted';
    exception when restrict_violation then null;
    end;
    begin
        truncate public.worker_line;
        raise exception 'truncated';
    exception when restrict_violation then null;
    end;

    ctx := pg_temp.ctx(gen_random_uuid(), doc);
    insert into public.month_lock (month, locked, locked_by)
    values ('2026-12-01', true, 'e1000000-0000-0000-0000-0000000000a1')
    on conflict (month) do update set locked = true;
    begin
        perform private.post_worker(ctx, 9, jsonb_build_object('source_type', 'x', 'kind', 'earned', 'amount', 1,
            'employee_id', who));
        raise exception 'posted into a locked month';
    exception when check_violation then
        assert sqlerrm like '%locked%', sqlerrm;
    end;
    update public.month_lock set locked = false;

    perform private.reverse_source(ctx, 'typed wrong');
    assert pg_temp.totals() = array[0, 0, 0, 0]::numeric[], pg_temp.totals()::text;
    begin
        perform private.reverse_source(pg_temp.ctx(gen_random_uuid(), doc), 'again');
        raise exception 'reversed twice';
    exception when check_violation then null;
    end;

    -- F-41: -2,000 + 10,000 - 8,000 = 0, then every other type
    n := 0;
    foreach line in array array['["opening", -2000]', '["earned", 10000]', '["paid", -8000]', '["adjustment", 50]',
        '["adjustment", -25]', '["advance", -300]', '["loan", -100]', '["deduction", -10]',
        '["write_off", 7]']::jsonb[]
    loop
        n := n + 1;
        perform private.post_worker(pg_temp.ctx('e1000000-0000-0000-0000-000000000003', doc), n,
            jsonb_build_object('source_type', 'test', 'kind', line -> 0, 'amount', line -> 1, 'employee_id', who));
    end loop;
    assert (select balance from public.worker_balance where employee_id = who) = -378,
        (select balance::text from public.worker_balance where employee_id = who);
    foreach line in array array['["earned", -1]', '["paid", 1]', '["adjustment", 0]', '["bonus", 1]']::jsonb[] loop
        begin
            perform private.post_worker(ctx, 20, jsonb_build_object('source_type', 'test', 'kind', line -> 0,
                'amount', line -> 1, 'employee_id', who));
            raise exception 'bad line accepted: %', line;
        exception when check_violation then null;
        end;
    end loop;

    -- only roles with view_salaries and the Worker Ledger page get lines
    select count(*) into n from public.worker_line;
    foreach u in array array['b1', 'd1'] loop
        perform set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-0000000000' || u, true);
        set local role authenticated;
        assert (select count(*) from public.worker_line) = 0, u || ' saw worker lines';
        assert (select count(*) from public.sf_pull_worker_lines(0)) = 0, u || ' pulled worker lines';
        assert (select count(*) from public.worker_balance) = 0, u || ' saw balances';
        reset role;
    end loop;
    -- the page alone is not enough without the salary flag
    update public.role_permission set can_view = true where role = 'manager' and sub_menu = 'payroll.worker_ledger';
    perform set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    assert (select count(*) from public.worker_line) = 0, 'a Manager without view_salaries saw worker lines';
    reset role;
    foreach u in array array['a1', 'c1'] loop
        perform set_config('request.jwt.claim.sub', 'e1000000-0000-0000-0000-0000000000' || u, true);
        set local role authenticated;
        assert (select count(*) from public.sf_pull_worker_lines(0)) = n, u || ' could not pull';
        assert jsonb_typeof((select x -> 'amount' from public.sf_pull_worker_lines(0) x limit 1)) = 'string';
        begin
            insert into public.worker_line select * from public.worker_line limit 1;
            raise exception 'a client wrote a worker line';
        exception when insufficient_privilege then null;
        end;
        begin
            perform private.post_worker(ctx, 30, '{}');
            raise exception 'a client may call a posting helper';
        exception when insufficient_privilege then null;
        end;
        reset role;
    end loop;
    raise notice 'Worker ledger checks passed';
end $$;
rollback;
