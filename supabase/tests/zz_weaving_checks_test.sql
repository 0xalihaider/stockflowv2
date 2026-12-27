-- The two server rules of 20270193: no beam onto a loom in Repair, and the provisional cost of a than. Rolled back.
begin;
insert into auth.users values ('e9000000-0000-0000-0000-0000000000a1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('e9000000-0000-0000-0000-0000000000a1', 'Weave Owner', 'owner');

insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by) values
    ('e9000000-0000-0000-0000-00000000d001', 'loom_state', 'LS-W001', '2027-03-05',
     '{"loom_id": "e9000000-0000-0000-0000-00000000f001", "state": "Repair", "date": "2027-03-05", "time": "08:00"}',
     1, 'e9000000-0000-0000-0000-0000000000a1'),
    ('e9000000-0000-0000-0000-00000000d002', 'month_lock', 'ML-W001', '2027-01-31',
     '{"month": "2027-01", "locked": true, "cost_per_meter": "200"}', 1, 'e9000000-0000-0000-0000-0000000000a1');
insert into public.month_lock (month, locked, locked_by) values
    ('2027-01-01', true, 'e9000000-0000-0000-0000-0000000000a1');

do $$
declare
    v_loom uuid := 'e9000000-0000-0000-0000-00000000f001';
begin
    perform private.check_not_in_repair(v_loom, '2027-03-04', 'loom_id');  -- before the breakdown
    begin
        perform private.check_not_in_repair(v_loom, '2027-03-06', 'loom_id');
        raise exception 'not refused';
    exception when others then
        assert sqlerrm like '%in Repair%', sqlerrm;
    end;
    assert private.latest_cost('2027-03-10') = 200, 'the latest locked month';
    assert private.latest_cost('2026-01-10') is null, 'nothing locked before the first';
    assert private.setting_ok('beam_pickup_alert_pct', '"25"'), 'new setting';
    raise notice 'Weaving checks passed';
end $$;
rollback;
