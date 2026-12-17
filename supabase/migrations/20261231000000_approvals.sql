-- P2-16: the Owner approves or cancels an entry saved by someone who can no longer send it (SYNC-22, BR-10).

-- Runs the document's own posting function and writes the audit row with both names, in one transaction.
create function public.sf_approve_entry(p_rpc text, p_author uuid, p_reason text, payload jsonb) returns jsonb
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
    else
        return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end if;
    if v_result ->> 'status' <> 'duplicate' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Approve entry', p_rpc, coalesce(payload ->> 'id', ''), jsonb_build_object(
            'client_doc_id', payload ->> 'client_doc_id', 'reason', btrim(p_reason), 'outcome', v_result ->> 'status',
            'author_id', p_author,
            'author_name', (select full_name from public.app_user where user_id = p_author),
            'approved_by_name', (select full_name from public.app_user where user_id = v_uid)));
    end if;
    return v_result;
end $$;

-- A cancelled entry never reaches its posting function, so its cancellation is recorded on its own.
create function public.sf_record_resolution(payload jsonb) returns jsonb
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
    insert into public.applied_doc (client_doc_id, rpc, user_id, result)
    values (v_doc, 'sf_record_resolution', v_uid, '{"status": "applied"}')
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        return jsonb_build_object('status', 'duplicate', 'original_status', 'applied');
    end if;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'Cancel entry', coalesce(payload ->> 'entity', ''), coalesce(payload ->> 'cancelled_doc_id', ''),
            jsonb_build_object('client_doc_id', payload ->> 'cancelled_doc_id', 'reason', payload ->> 'reason',
                'author_id', v_author,
                'author_name', (select full_name from public.app_user where user_id = v_author),
                'cancelled_by_name', (select full_name from public.app_user where user_id = v_uid)));
    return jsonb_build_object('status', 'applied');
end $$;

revoke all on function public.sf_approve_entry(text, uuid, text, jsonb) from public, anon;
revoke all on function public.sf_record_resolution(jsonb) from public, anon;
grant execute on function public.sf_approve_entry(text, uuid, text, jsonb) to authenticated;
grant execute on function public.sf_record_resolution(jsonb) to authenticated;
