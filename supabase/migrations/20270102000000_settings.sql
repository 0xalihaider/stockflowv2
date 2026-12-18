-- P3-01 (PRD Part 12 §9.4, BR-14, SYNC-10): factory settings, seeded once with the PRD defaults.
-- Every active user reads them; only the Owner changes them. Decimals are JSON strings, never JSON numbers.

create table public.app_setting (
    key         text primary key,
    value       jsonb not null,
    version     integer not null default 1,
    change_id   bigint not null default nextval('public.change_seq'),
    updated_by  uuid,
    updated_at  timestamptz not null default now()
);
create index app_setting_change_id_idx on public.app_setting (change_id);
create trigger app_setting_change_id before insert or update on public.app_setting
    for each row execute function private.stamp_change_id();

insert into public.app_setting (key, value) values
    ('factory_name', '""'),
    ('factory_address', '""'),
    ('factory_ntn', '""'),
    ('factory_logo', '""'),
    ('weight_per_bag_lbs', '"100"'),
    ('tana_crimp_pct', '"8"'),
    ('bana_crimp_pct', '"5"'),
    ('wastage_pct', '"3"'),
    ('sizing_wastage_alert_pct', '"3"'),
    ('bana_wastage_alert_pct', '"5"'),
    ('shifts', '[{"name": "Morning", "hours": "12"}, {"name": "Night", "hours": "12"}]'),
    ('efficiency_targets', '{}'),
    ('pick_rate_unit', '"meter"'),
    ('working_days_per_month', '30'),
    ('overdue_block_days', '60'),
    ('large_expense_approval_above', '"50000"'),
    ('manager_edit_own_same_day', 'false'),
    ('overhead_sharing', '"meters"'),
    ('number_prefixes', '{"bora_entry": "BE-", "sizing_input": "SI-", "sizing_output": "SO-", "beam_loading": "BL-", "production": "PR-", "than": "TH-", "sales_invoice": "SA-", "sales_return": "SR-", "job_work_order": "JW-", "job_work_delivery": "JD-", "purchase_bill": "PB-", "payment": "PAY-", "receipt": "RCV-", "expense": "EX-", "salary_sheet": "SAL-", "wage_sheet": "WG-", "advance": "ADV-", "gatepass_in": "GP-IN-", "gatepass_out": "GP-OUT-", "waste_sale": "WS-", "stock_adjustment": "ADJ-"}'),
    ('offline_login_days', '3');

alter table public.app_setting enable row level security;
create policy app_setting_read on public.app_setting for select to authenticated
    using ((select private.current_app_role()) is not null);
-- no write policies: writes only through sf_upsert_setting
revoke all on public.app_setting from anon, authenticated;
grant select on public.app_setting to authenticated;

-- The same checks as domain/settings.py (SYNC-12).
create function private.setting_number_ok(v jsonb, top numeric, above_zero boolean) returns boolean
language sql immutable set search_path = '' as $$
    select case
        when jsonb_typeof(v) is distinct from 'string' or (v #>> '{}') !~ '^[0-9]+([.][0-9]+)?$' then false
        else (not above_zero or (v #>> '{}')::numeric > 0) and (top is null or (v #>> '{}')::numeric <= top)
    end
$$;

create function private.setting_whole_ok(v jsonb, low integer, high integer) returns boolean
language sql immutable set search_path = '' as $$
    select case
        when jsonb_typeof(v) is distinct from 'number' or (v #>> '{}') !~ '^[0-9]+$' then false
        else (v #>> '{}')::numeric between low and high
    end
$$;

create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if v is null then
        return false;
    end if;
    case
        when k in ('factory_name', 'factory_address', 'factory_ntn', 'factory_logo') then
            return jsonb_typeof(v) = 'string';
        when k = 'weight_per_bag_lbs' then
            return private.setting_number_ok(v, null, true);
        when k in ('tana_crimp_pct', 'bana_crimp_pct', 'wastage_pct', 'sizing_wastage_alert_pct',
                   'bana_wastage_alert_pct') then
            return private.setting_number_ok(v, 100, false);
        when k = 'large_expense_approval_above' then
            return private.setting_number_ok(v, null, false);
        when k = 'working_days_per_month' then
            return private.setting_whole_ok(v, 1, 31);
        when k = 'overdue_block_days' then
            return private.setting_whole_ok(v, 0, 3650);
        when k = 'offline_login_days' then
            return private.setting_whole_ok(v, 0, 365);
        when k = 'manager_edit_own_same_day' then
            return jsonb_typeof(v) = 'boolean';
        when k = 'pick_rate_unit' then
            return v in ('"meter"', '"yard"');
        when k = 'overhead_sharing' then
            return v in ('"meters"', '"picks"');
        when k = 'shifts' then
            if jsonb_typeof(v) <> 'array' or v = '[]'::jsonb then
                return false;
            end if;
            return not exists (select 1 from jsonb_array_elements(v) s
                    where jsonb_typeof(s) <> 'object' or coalesce(btrim(s ->> 'name'), '') = ''
                       or not private.setting_number_ok(s -> 'hours', 24, true))
               and (select count(distinct btrim(s ->> 'name')) = count(*) from jsonb_array_elements(v) s);
        when k = 'efficiency_targets' then
            if jsonb_typeof(v) <> 'object' then
                return false;
            end if;
            return not exists (select 1 from jsonb_each(v) t
                    where btrim(t.key) = '' or not private.setting_number_ok(t.value, 100, false));
        when k = 'number_prefixes' then
            if jsonb_typeof(v) <> 'object' then
                return false;
            end if;
            return v ?& array['bora_entry', 'sizing_input', 'sizing_output', 'beam_loading', 'production', 'than', 'sales_invoice', 'sales_return', 'job_work_order', 'job_work_delivery', 'purchase_bill', 'payment', 'receipt', 'expense', 'salary_sheet', 'wage_sheet', 'advance', 'gatepass_in', 'gatepass_out', 'waste_sale', 'stock_adjustment']
               and (select count(*) = 21 and count(distinct p.value) = count(*)
                           and bool_and(jsonb_typeof(p.value) = 'string'
                                        and (p.value #>> '{}') ~ '^[A-Z][A-Z0-9-]{0,10}-$')
                    from jsonb_each(v) p);
        else
            return false;
    end case;
end $$;
revoke all on function private.setting_number_ok(jsonb, numeric, boolean),
    private.setting_whole_ok(jsonb, integer, integer), private.setting_ok(text, jsonb) from public, anon;
-- used only inside sf_upsert_setting, which runs as the function owner

create function public.sf_upsert_setting(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid     uuid := (select auth.uid());
    v_role    text := private.current_app_role();
    v_doc     uuid := (payload ->> 'client_doc_id')::uuid;
    v_key     text := payload ->> 'key';
    v_value   jsonb := payload -> 'value';
    v_row     public.app_setting;
    v_old     jsonb;
    v_result  jsonb;
    v_claimed uuid;
begin
    if v_uid is null or v_role is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_key is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and key are required');
    end if;

    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_upsert_setting', v_uid)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
          into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;

    select * into v_row from public.app_setting where key = v_key for update;
    v_old := v_row.value;

    if v_role <> 'owner' then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner changes settings');
    elsif v_row.key is null or not private.setting_ok(v_key, v_value) then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'not a valid value for this setting');
    elsif v_row.version <> coalesce((payload ->> 'base_version')::integer, 0) then
        v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                       'version', v_row.version);
    else
        update public.app_setting set value = v_value, version = version + 1, updated_by = v_uid, updated_at = now()
         where key = v_key
        returning * into v_row;
        v_result := jsonb_build_object('status', 'applied', 'version', v_row.version);
    end if;

    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'upsert_' || (v_result ->> 'status'), 'setting', v_key,
            jsonb_build_object('old', v_old #> '{}', 'new', v_value, 'client_doc_id', v_doc));
    return v_result;
end $$;

create function public.sf_pull_settings(since bigint, max_rows integer default 500)
returns setof jsonb
language sql stable security invoker set search_path = '' as $$
    select to_jsonb(s) || jsonb_build_object('id', s.key)
    from public.app_setting s
    where s.change_id > since
    order by s.change_id
    limit least(max_rows, 2000)
$$;

revoke all on function public.sf_upsert_setting(jsonb) from public, anon;
revoke all on function public.sf_pull_settings(bigint, integer) from public, anon;
grant execute on function public.sf_upsert_setting(jsonb) to authenticated;
grant execute on function public.sf_pull_settings(bigint, integer) to authenticated;

-- orphaned setting changes can be approved like other entries (SYNC-22)
create or replace function public.sf_approve_entry(p_rpc text, p_author uuid, p_reason text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
    v_result jsonb;
begin
    if private.current_app_role() is distinct from 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner approves entries');
    end if;
    if coalesce(btrim(p_reason), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'a reason is required');
    end if;
    -- one branch per posting function; never build a function name from input
    if p_rpc = 'sf_upsert_party' then
        v_result := public.sf_upsert_party(payload);
    elsif p_rpc = 'sf_upsert_setting' then
        v_result := public.sf_upsert_setting(payload);
    else
        return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end if;
    if v_result ->> 'status' <> 'duplicate' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Approve entry', p_rpc, coalesce(payload ->> 'id', payload ->> 'key', ''), jsonb_build_object(
            'client_doc_id', payload ->> 'client_doc_id', 'reason', btrim(p_reason), 'outcome', v_result ->> 'status',
            'author_id', p_author,
            'author_name', (select full_name from public.app_user where user_id = p_author),
            'approved_by_name', (select full_name from public.app_user where user_id = v_uid)));
    end if;
    return v_result;
end $$;
