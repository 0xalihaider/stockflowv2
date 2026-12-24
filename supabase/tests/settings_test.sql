-- P3-01: settings are seeded once, readable by every active user, and changed only by the Owner.
-- Rolled back, so later test files start from the same state.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000a1'), ('eeeeeeee-0000-0000-0000-0000000000b1'),
    ('eeeeeeee-0000-0000-0000-0000000000c1');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('eeeeeeee-0000-0000-0000-0000000000a1', 'Settings Owner', 'owner'),
    ('eeeeeeee-0000-0000-0000-0000000000b1', 'Settings Manager', 'manager');

do $$
declare r jsonb; d jsonb; k text;
begin
    assert (select count(*) from public.app_setting) = 59, 'defaults not seeded once';
    assert (select count(*) from public.app_setting where version = 1 and change_id > 0) = 59, 'seed versions';

    -- every seeded value passes its own check
    for k, d in select s.key, s.value from public.app_setting s loop
        assert private.setting_ok(k, d), k || ' default refused';
    end loop;

    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000b1', true);
    set local role authenticated;
    assert (select count(*) from public.sf_pull_settings(0)) = 59, 'a Manager cannot read settings';
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'wastage_pct',
        'value', '4', 'base_version', 1));
    assert r ->> 'status' = 'rejected', 'a Manager changed a setting: ' || r::text;
    begin
        update public.app_setting set value = '"9"' where key = 'wastage_pct';
        raise exception 'direct update was allowed';
    exception when insufficient_privilege then null;
    end;

    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000c1', true);  -- not a user
    assert (select count(*) from public.sf_pull_settings(0)) = 0, 'a stranger can read settings';

    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000a1', true);
    d := jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'wastage_pct', 'value', '4',
        'base_version', 1);
    r := public.sf_upsert_setting(d);
    assert r ->> 'status' = 'applied' and r ->> 'version' = '2', r::text;
    r := public.sf_upsert_setting(d);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied', r::text;
    r := public.sf_upsert_setting(d || jsonb_build_object('client_doc_id', gen_random_uuid()));
    assert r ->> 'status' = 'conflict' and r ->> 'version' = '2', r::text;

    foreach d in array array[
        '{"key": "wastage_pct", "value": "101"}', '{"key": "wastage_pct", "value": 4}',
        '{"key": "wastage_pct", "value": "abc"}', '{"key": "working_days_per_month", "value": 0}',
        '{"key": "working_days_per_month", "value": 1.5}', '{"key": "pick_rate_unit", "value": "inch"}',
        '{"key": "manager_edit_own_same_day", "value": "yes"}', '{"key": "shifts", "value": []}',
        '{"key": "shifts", "value": [{"name": "Day", "hours": "25"}]}',
        '{"key": "number_prefixes", "value": {"bora_entry": "BE-"}}',
        '{"key": "efficiency_targets", "value": {"Air Jet": "120"}}',
        '{"key": "weight_tolerance_pct", "value": "101"}', '{"key": "sizing_open_alert_days", "value": "15"}',
        '{"key": "earning_split_method", "value": "picks"}', '{"key": "earning_event", "value": "payroll"}',
        '{"key": "overtime_rate_factor", "value": "0"}', '{"key": "processing_bill_per", "value": "month"}',
        '{"key": "rounding", "value": {"money": 2}}',
        '{"key": "rounding", "value": {"money": 2, "lbs": 2, "meters": 1, "pieces": -1}}',
        '{"key": "label_language", "value": "fr"}', '{"key": "help_order", "value": "urdu"}',
        '{"key": "no_such_setting", "value": "1"}', '{"key": "wastage_pct"}',
        '{"key": "pc_duties_mode", "value": "sometimes"}', '{"key": "pc_duties", "value": {"nothing": "A"}}',
        '{"key": "pc_duties", "value": {"than": "1"}}']::jsonb[]
    loop
        r := public.sf_upsert_setting(d || jsonb_build_object('client_doc_id', gen_random_uuid(), 'base_version', 2));
        assert r ->> 'status' = 'rejected', d::text || ' -> ' || r::text;
    end loop;

    -- retired prefixes (PRD Part 14 §10.8): no new series takes one, and the retired series cannot give it up
    select value into d from public.app_setting where key = 'number_prefixes';
    assert d ->> 'process_receipt' = 'PR-P-' and d ->> 'production' = 'PR-', d::text;
    foreach k in array array['WG-', 'GP-IN-', 'GP-OUT-', 'WS-'] loop
        r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'number_prefixes',
            'value', d || jsonb_build_object('other_sale', k), 'base_version', 1));
        assert r ->> 'status' = 'rejected', k || ' taken: ' || r::text;
    end loop;
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'number_prefixes',
        'value', d || '{"waste_sale": "ZZ-", "other_sale": "WS-"}'::jsonb, 'base_version', 1));
    assert r ->> 'status' = 'rejected', 'retired series moved: ' || r::text;
    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000b1', true);
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'number_prefixes',
        'value', d || '{"other_sale": "OTH-"}'::jsonb, 'base_version', 1));
    assert r ->> 'status' = 'rejected', 'a Manager changed a prefix: ' || r::text;
    perform set_config('request.jwt.claim.sub', 'eeeeeeee-0000-0000-0000-0000000000a1', true);
    r := public.sf_upsert_setting(jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'number_prefixes',
        'value', d || '{"other_sale": "OTH-"}'::jsonb, 'base_version', 1));
    assert r ->> 'status' = 'applied', r::text;

    -- an orphaned entry goes up in the Owner's name
    r := public.sf_approve_entry('sf_upsert_setting', 'eeeeeeee-0000-0000-0000-0000000000b1', 'left the job',
        jsonb_build_object('client_doc_id', gen_random_uuid(), 'key', 'overdue_block_days', 'value', 45,
            'base_version', 1));
    assert r ->> 'status' = 'applied', r::text;
    reset role;

    assert (select value from public.app_setting where key = 'wastage_pct') = '"4"'::jsonb;
    assert exists (select 1 from public.audit_log where entity = 'setting' and entity_id = 'wastage_pct'
                   and detail ->> 'old' = '3' and detail ->> 'new' = '4'), 'old and new not audited';
    raise notice 'Settings checks passed';
end $$;
rollback;
