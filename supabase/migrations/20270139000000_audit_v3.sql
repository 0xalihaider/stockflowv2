-- PF-15 (PRD Part 4 §4.1, Part 14 §10.6; BR-10, PERM-11, PERM-18): the last v3 audit actions. "Feature switch",
-- "Field visibility change" and "Help text change" are written by their own functions already. Added here:
-- "Viewed sensitive" (viewed-by on salary sheets and the cost sheet, a setting) and "Rejected". Clients still have no
-- insert right on audit_log: both are written only by these functions, with the user and time set here.

insert into public.app_setting (key, value) values
    ('log_sensitive_views', 'true');

alter function private.setting_ok(text, jsonb) rename to setting_ok_pf15;
create function private.setting_ok(k text, v jsonb) returns boolean
language plpgsql immutable set search_path = '' as $$
begin
    if k = 'log_sensitive_views' then
        return coalesce(jsonb_typeof(v) = 'boolean', false);
    end if;
    return private.setting_ok_pf15(k, v);
end $$;
revoke all on function private.setting_ok(text, jsonb) from public, anon, authenticated;

-- The PC logs a viewing when it happens, offline too, and sends it later: `at` is when the server got it, the PC's
-- own time is kept beside it. A record the server does not hold yet is noted, not refused, so no viewing is lost.
create function private.record_view(p_user uuid, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_doc    uuid := (payload ->> 'client_doc_id')::uuid;
    v_screen text := payload ->> 'screen';
    v_record text := payload ->> 'record_id';
    -- the sensitive screens (services/view_log.py)
    v_menu   text := case payload ->> 'screen' when 'salary_sheet' then 'payroll.salary_sheet'
                                               when 'contract_sheet' then 'payroll.contract_sheet'
                                               when 'cost_sheet' then 'finance.cost_sheet' end;
    v_result jsonb;
begin
    if v_doc is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id is required');
    end if;
    v_result := private.claim_doc(v_doc, 'sf_record_view', p_user);
    if v_result is not null then
        return v_result;
    end if;
    if v_menu is null
       or coalesce(v_record, '') !~ '^([0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}|[0-9]{4}-[0-9]{2})$'
    then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'not a sensitive screen and record');
    elsif not private.has_perm(v_menu, 'view') then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: role may not open this screen');
    else
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (p_user, 'Viewed sensitive', v_screen, v_record, jsonb_build_object(
            'client_doc_id', v_doc, 'viewed_at', left(payload ->> 'viewed_at', 40),
            'on_server', exists (select 1 from public.document d where d.id::text = v_record)));
        v_result := jsonb_build_object('status', 'applied');
    end if;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;
revoke all on function private.record_view(uuid, jsonb) from public, anon, authenticated;

create function public.sf_record_view(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
begin
    if (select auth.uid()) is null or private.current_app_role() is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    return private.record_view((select auth.uid()), payload);
end $$;
revoke all on function public.sf_record_view(jsonb) from public, anon;
grant execute on function public.sf_record_view(jsonb) to authenticated;

-- The Owner refusing another person's waiting entry is a rejection, and needs a reason (PERM-11).
create or replace function public.sf_record_resolution(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid    uuid := (select auth.uid());
    v_doc    uuid := (payload ->> 'client_doc_id')::uuid;
    v_author uuid := (payload ->> 'author_id')::uuid;
    v_claimed uuid;
begin
    if private.current_app_role() is distinct from 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner cancels entries');
    end if;
    if coalesce(btrim(payload ->> 'reason'), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'a reason is required');
    end if;
    insert into public.applied_doc (client_doc_id, rpc, user_id, result)
    values (v_doc, 'sf_record_resolution', v_uid, '{"status": "applied"}')
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        return jsonb_build_object('status', 'duplicate', 'original_status', 'applied');
    end if;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'Rejected', coalesce(payload ->> 'entity', ''), coalesce(payload ->> 'cancelled_doc_id', ''),
            jsonb_build_object('client_doc_id', payload ->> 'cancelled_doc_id', 'reason', btrim(payload ->> 'reason'),
                'author_id', v_author,
                'author_name', (select full_name from public.app_user where user_id = v_author),
                'cancelled_by_name', (select full_name from public.app_user where user_id = v_uid)));
    return jsonb_build_object('status', 'applied');
end $$;

-- queued views of a deactivated user can be approved like other entries (SYNC-22)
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
    case p_rpc
        when 'sf_upsert_party' then v_result := public.sf_upsert_party(payload);
        when 'sf_upsert_setting' then v_result := public.sf_upsert_setting(payload);
        when 'sf_set_feature_switch' then v_result := public.sf_set_feature_switch(payload);
        when 'sf_upsert_quality' then v_result := public.sf_upsert_quality(payload);
        when 'sf_upsert_employee' then v_result := public.sf_upsert_employee(payload);
        when 'sf_upsert_loom' then v_result := public.sf_upsert_loom(payload);
        when 'sf_upsert_expense_head' then v_result := public.sf_upsert_expense_head(payload);
        when 'sf_upsert_account' then v_result := public.sf_upsert_account(payload);
        when 'sf_upsert_list_item' then v_result := public.sf_upsert_list_item(payload);
        when 'sf_set_field_rule' then v_result := public.sf_set_field_rule(payload);
        when 'sf_set_field_help' then v_result := public.sf_set_field_help(payload);
        when 'sf_save_document' then v_result := public.sf_save_document(payload);
        -- in the name of whoever looked, never the Owner's
        when 'sf_record_view' then v_result := private.record_view(p_author, payload);
        else return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end case;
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
