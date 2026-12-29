-- P5-44 (PERM-E3, PD-39): documents sent to a role without view_costs_profit have no cost keys; nobody reads the
-- table directly; the Owner edits the list. Rolled back.
begin;
insert into auth.users values ('e0000000-0000-0000-0000-0000000000a2'), ('e0000000-0000-0000-0000-0000000000b2'),
                              ('e0000000-0000-0000-0000-0000000000c2');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e0000000-0000-0000-0000-0000000000a2', 'C Owner', 'owner'),
    ('e0000000-0000-0000-0000-0000000000b2', 'C Manager', 'manager'),
    ('e0000000-0000-0000-0000-0000000000c2', 'C Accountant', 'accountant');

insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by) values
    ('e0000000-0000-0000-0000-00000000d001', 'bora_entry', 'BE-C001', '2026-12-01',
     '{"bill_total": "300000", "paid_now": "1000", "lines": [{"lot_no": "T-031", "total_lbs": "500", "rate_per_lb": "300", "amount": "150000"}]}',
     1, 'e0000000-0000-0000-0000-0000000000a2');

create function pg_temp.pull(p_user text) returns jsonb language plpgsql as $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', p_user, true);
    set local role authenticated;
    select x into r from public.sf_pull_documents(0) x where x ->> 'doc_no' = 'BE-C001';
    reset role;
    return r;
end $$;

do $$
declare
    r jsonb;
begin
    -- Owner and Accountant hold the flag: everything is sent
    foreach r in array array[pg_temp.pull('e0000000-0000-0000-0000-0000000000a2'),
                             pg_temp.pull('e0000000-0000-0000-0000-0000000000c2')] loop
        assert r #>> '{data,bill_total}' = '300000' and r #>> '{data,lines,0,amount}' = '150000'
           and r #>> '{data,lines,0,rate_per_lb}' = '300', 'a cost role gets the costs: ' || r::text;
    end loop;

    -- Manager: the entry's own amounts and rates since PD-91 (20270205)
    r := pg_temp.pull('e0000000-0000-0000-0000-0000000000b2');
    assert r #>> '{data,bill_total}' = '300000' and r #>> '{data,lines,0,amount}' = '150000'
       and r #>> '{data,lines,0,rate_per_lb}' = '300', 'a manager gets the entry amounts: ' || r::text;

    -- Viewer: the document and its quantities, no cost key at any depth
    update public.app_user set role = 'viewer' where user_id = 'e0000000-0000-0000-0000-0000000000b2';
    r := pg_temp.pull('e0000000-0000-0000-0000-0000000000b2');
    assert r ->> 'doc_no' = 'BE-C001' and r #>> '{data,lines,0,lot_no}' = 'T-031'
       and r #>> '{data,lines,0,total_lbs}' = '500', 'a viewer still gets the document: ' || r::text;
    assert not (r -> 'data' ? 'bill_total') and not (r -> 'data' ? 'paid_now')
       and not (r #> '{data,lines,0}' ? 'amount') and not (r #> '{data,lines,0}' ? 'rate_per_lb'),
        'a viewer gets no costs: ' || r::text;
    update public.app_user set role = 'manager' where user_id = 'e0000000-0000-0000-0000-0000000000b2';
end $$;

-- nobody reads the table directly
do $$
begin
    perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-0000000000a2', true);
    set local role authenticated;
    begin
        perform count(*) from public.document;
        reset role;
        raise exception 'direct read allowed';
    exception when insufficient_privilege then
        reset role;
    end;
end $$;

-- the Owner edits the list; the setting is checked
do $$
declare
    r jsonb;
begin
    perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-0000000000a2', true);
    set local role authenticated;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cost_fields',
                                                     'value', '["Rate"]'::jsonb, 'base_version', 1));
    assert r ->> 'status' = 'rejected', 'bad field name: ' || r::text;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cost_fields',
                                                     'value', '["amount", "amount"]'::jsonb, 'base_version', 1));
    assert r ->> 'status' = 'rejected', 'listed twice: ' || r::text;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cost_fields',
                                                     'value', '["amount"]'::jsonb, 'base_version', 1));
    assert r ->> 'status' = 'applied', 'owner edits the list: ' || r::text;
    reset role;

    -- the list cannot hide an entry's own amounts from a Manager (PD-91); it still applies to a Viewer
    r := pg_temp.pull('e0000000-0000-0000-0000-0000000000b2');
    assert r #>> '{data,bill_total}' = '300000' and r #>> '{data,lines,0,amount}' = '150000',
        'the manager keeps the entry amounts: ' || r::text;
    update public.app_user set role = 'viewer' where user_id = 'e0000000-0000-0000-0000-0000000000b2';
    r := pg_temp.pull('e0000000-0000-0000-0000-0000000000b2');
    -- the amount would be worked out from the bill total, so that goes with it (PF-06, PERM-15)
    assert r #>> '{data,paid_now}' = '1000' and r #>> '{data,lines,0,rate_per_lb}' = '300'
       and not (r -> 'data' ? 'bill_total') and not (r #> '{data,lines,0}' ? 'amount'),
        'the viewer follows the new list: ' || r::text;
    update public.app_user set role = 'manager' where user_id = 'e0000000-0000-0000-0000-0000000000b2';

    perform set_config('request.jwt.claim.sub', 'e0000000-0000-0000-0000-0000000000b2', true);
    set local role authenticated;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'cost_fields',
                                                     'value', '[]'::jsonb, 'base_version', 2));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', 'a manager cannot edit the list: ' || r::text;
    reset role;
end $$;
rollback;
