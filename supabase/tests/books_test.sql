-- P3-04 to P3-07: ledger, cash, bills, allocations and gatepasses. Rolled back.
begin;
insert into auth.users values ('a0000000-0000-0000-0000-0000000000a1'), ('a0000000-0000-0000-0000-0000000000b1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('a0000000-0000-0000-0000-0000000000a1', 'Books Owner', 'owner'),
    ('a0000000-0000-0000-0000-0000000000b1', 'Books Manager', 'manager');
insert into public.party (id, party_code, party_name, party_type, roles, created_by) values
    ('a0000000-0000-0000-0000-0000000000f1', 'P-BOOK', 'Mills', 'Company', array['Supplier'],
     'a0000000-0000-0000-0000-0000000000a1');
insert into public.account (id, name, type, opening_balance, opening_date) values
    ('a0000000-0000-0000-0000-0000000000f2', 'Cash in hand', 'Cash', 550000, '2026-12-01');
insert into public.bill (id, direction, party_id, bill_no, bill_date, due_date, total, source_type, source_id,
                         source_no, created_by) values
    ('a0000000-0000-0000-0000-0000000000f3', 'payable', 'a0000000-0000-0000-0000-0000000000f1', 'PB-0001',
     '2026-12-01', '2026-12-31', 5000, 'purchase', gen_random_uuid(), 'PB-0001',
     'a0000000-0000-0000-0000-0000000000a1');

create function pg_temp.line(debit numeric, credit numeric) returns void language sql as $$
    insert into public.ledger_line (id, entry_date, party_id, debit, credit, source_type, source_id, source_no,
                                    created_by)
    values (gen_random_uuid(), '2026-12-18', 'a0000000-0000-0000-0000-0000000000f1', debit, credit, 'manual',
            gen_random_uuid(), 'X-1', 'a0000000-0000-0000-0000-0000000000a1')
$$;
create function pg_temp.pay(amount numeric) returns void language sql as $$
    insert into public.bill_allocation (id, bill_id, amount, entry_date, source_type, source_id, source_no, created_by)
    values (gen_random_uuid(), 'a0000000-0000-0000-0000-0000000000f3', amount, '2026-12-18', 'payment',
            gen_random_uuid(), 'PAY-0001', 'a0000000-0000-0000-0000-0000000000a1')
$$;

do $$
declare t text; pair numeric[];
begin
    perform pg_temp.line(180000, 0);
    perform pg_temp.line(0, 100000);
    assert (select sum(debit) - sum(credit) from public.ledger_line) = 80000;
    foreach pair slice 1 in array array[[0, 0], [5, 5], [-5, 0]]::numeric[] loop
        begin
            perform pg_temp.line(pair[1], pair[2]);
            raise exception 'bad ledger line accepted';
        exception when check_violation then null;
        end;
    end loop;

    perform pg_temp.pay(2500);
    assert (select status from public.bill_status where bill_no = 'PB-0001') = 'Partly Paid';
    begin
        perform pg_temp.pay(2501);
        raise exception 'over-allocation accepted';
    exception when check_violation then null;
    end;
    begin
        perform pg_temp.pay(-2501);
        raise exception 'paid below zero accepted';
    exception when check_violation then null;
    end;
    perform pg_temp.pay(2500);
    assert (select status from public.bill_status where bill_no = 'PB-0001') = 'Paid';

    foreach t in array array['ledger_line', 'bill', 'bill_allocation'] loop
        begin
            execute format('update public.%I set source_no = ''x''', t);
            raise exception '% updated', t;
        exception when restrict_violation then null;
        end;
        begin
            execute format('delete from public.%I', t);
            raise exception '% deleted', t;
        exception when restrict_violation then null;
        end;
        assert (select count(*) from information_schema.role_table_grants where table_schema = 'public'
                and table_name = t and grantee = 'authenticated' and privilege_type <> 'SELECT') = 0, t;
    end loop;

    perform set_config('request.jwt.claim.sub', 'a0000000-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    assert (select count(*) from public.ledger_line) = 0, 'a Manager saw the ledger without the setting';
    assert (select count(*) from public.account) = 0, 'a Manager saw accounts';
    perform set_config('request.jwt.claim.sub', 'a0000000-0000-0000-0000-0000000000a1', true);
    assert (select count(*) from public.ledger_line) = 2 and (select count(*) from public.account) = 1;
    assert (select count(*) from public.bill_status) = 1;
    reset role;
    raise notice 'Books checks passed';
end $$;
rollback;
