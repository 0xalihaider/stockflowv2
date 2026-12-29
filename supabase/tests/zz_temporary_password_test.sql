-- SEC-01, SEC-07: a temporary password opens nothing until it is changed. Rolled back.
begin;
insert into auth.users (id, encrypted_password) values
    ('f1000000-0000-0000-0000-0000000000a1', 'owner'), ('f1000000-0000-0000-0000-0000000000b1', 'old'),
    ('f1000000-0000-0000-0000-0000000000ee', 'stranger');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('f1000000-0000-0000-0000-0000000000a1', 'T Owner', 'owner'),
    ('f1000000-0000-0000-0000-0000000000b1', 'T Manager', 'manager');

create function pg_temp.act(p text) returns void language sql as $$
    select set_config('request.jwt.claim.sub', 'f1000000-0000-0000-0000-0000000000' || p, true)::text::void
$$;

do $$
declare
    r jsonb;
    t text;
    n bigint;
    manager constant uuid := 'f1000000-0000-0000-0000-0000000000b1';
begin
    -- SEC-11: a draft payment invoice the Manager prepared before the reset
    perform pg_temp.act('b1');
    set local role authenticated;
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', 'f1000000-0000-0000-0000-0000000000c1', 'action', 'save', 'base_version', 0,
        'data', jsonb_build_object('invoice_no', 'PI-TEMP1', 'invoice_date', '2026-12-29', 'recipient_type', 'Other',
        'recipient_name', 'Courier', 'amount', '10', 'purpose', 'parcel', 'category', 'Expense', 'method', 'Cash')));
    assert r ->> 'status' = 'applied', r::text;
    reset role;

    -- the Owner resets: admin-users flags first, then sets the temporary password
    perform pg_temp.act('a1');
    set local role authenticated;
    assert public.sf_admin_password_reset(manager, 'forgot') ->> 'status' = 'applied';
    reset role;

    perform pg_temp.act('b1');
    set local role authenticated;
    assert public.sf_password_changed() ->> 'status' = 'rejected', 'cleared before anything was set';
    reset role;
    update auth.users set encrypted_password = 'temporary' where id = manager;
    perform pg_temp.act('b1');
    set local role authenticated;
    assert public.sf_password_changed() ->> 'status' = 'rejected', 'the Owner''s password counted as the user''s';
    r := public.sf_my_profile();  -- still able to sign in and be told to change it
    assert r ->> 'status' = 'ok' and (r ->> 'must_change_password')::boolean
           and jsonb_array_length(r -> 'permissions') > 0, r::text;
    assert public.sf_record_login() ->> 'status' = 'ok';
    assert public.sf_save_document('{"client_doc_id":"f1000000-0000-0000-0000-000000000001",
        "id":"f1000000-0000-0000-0000-000000000002","doc_type":"bora_entry","action":"save"}') ->> 'status' = 'rejected';
    assert public.sf_record_failed_login('x@y.z') ->> 'status' = 'ok';
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(),
        'id', 'f1000000-0000-0000-0000-0000000000c1', 'action', 'cancel', 'base_version', 1, 'reason', 'temp'));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', 'own draft changed on a temporary password: ' || r::text;
    for t in select tablename from pg_catalog.pg_tables where schemaname = 'public' and tablename <> 'app_user' loop
        begin
            execute format('select count(*) from public.%I', t) into n;
        exception when insufficient_privilege then n := 0;  -- no grant at all
        end;
        assert n = 0, t || ' readable on a temporary password: ' || n;
    end loop;
    begin
        perform public.sf_lines_held(array[gen_random_uuid()]);
        raise exception 'sf_lines_held answered on a temporary password';
    exception when insufficient_privilege then null;
    end;
    reset role;

    update auth.users set encrypted_password = 'chosen' where id = manager;
    perform pg_temp.act('b1');
    set local role authenticated;
    assert public.sf_password_changed() ->> 'status' = 'ok';
    assert (select count(*) from public.role_permission) > 0, 'work is possible again';
    reset role;

    -- an Owner on a temporary password cannot use the Owner functions either
    update public.app_user set must_change_password = true where user_id = 'f1000000-0000-0000-0000-0000000000a1';
    perform pg_temp.act('a1');
    set local role authenticated;
    assert public.sf_admin_password_reset(manager, 'again') ->> 'status' = 'rejected';
    assert public.sf_admin_list_users() ->> 'status' = 'rejected';
    reset role;

    perform pg_temp.act('ee');  -- signed in, but no StockFlow user
    set local role authenticated;
    assert (select count(*) from public.role_permission) = 0;
    reset role;
    raise notice 'Temporary password checks passed';
end $$;
rollback;
