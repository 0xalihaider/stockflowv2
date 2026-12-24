-- PF-22 (PRD Part 4 §4.6; SYNC-26, BR-06, CC-69, CC-74): a second change of one entry is refused with
-- "changed by X at time". The version check itself is older; this records who made each change and says so.
-- The two functions are those of 20270140 with only the conflict reason changed.
alter table public.document add column updated_by_name text;

create function private.stamp_document() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    new.updated_by_name := coalesce(
        (select full_name from public.app_user where user_id = (select auth.uid())), new.updated_by_name);
    new.updated_at := now();
    return new;
end $$;
create trigger document_stamp before insert or update on public.document
    for each row execute function private.stamp_document();

create function private.changed_by(d public.document) returns text
language sql stable set search_path = '' as $$
    select 'changed by ' || coalesce(d.updated_by_name, 'another user') || ' at '
        || to_char(d.updated_at at time zone 'Asia/Karachi', 'DD-MM-YYYY HH24:MI') || '; reload and try again'
$$;
revoke all on function private.stamp_document(), private.changed_by(public.document)
    from public, anon, authenticated;

create or replace function public.sf_save_document(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid     uuid := (select auth.uid());
    v_doc     uuid := (payload ->> 'client_doc_id')::uuid;
    v_id      uuid := (payload ->> 'id')::uuid;
    v_type    text := payload ->> 'doc_type';
    v_action  text := payload ->> 'action';
    v_post    uuid := coalesce((payload ->> 'post_id')::uuid, (payload ->> 'client_doc_id')::uuid);
    v_reason  text := btrim(coalesce(payload ->> 'reason', ''));
    v_data    jsonb := coalesce(payload -> 'data', '{}');
    v_menu    text := private.doc_menu(payload ->> 'doc_type');
    v_old     public.document;
    v_child   public.document;
    v_found   boolean;
    v_version integer := 1;
    v_ctx     jsonb;
    v_child_ctx jsonb;
    v_built   jsonb;
    v_perm    text;
    v_users   text;
    v_result  jsonb;
    v_claimed jsonb;
begin
    if v_doc is null or v_id is null or v_menu is null or v_action is null or v_action not in ('save', 'cancel') then
        return jsonb_build_object('status', 'rejected', 'reason', 'this entry is incomplete');
    end if;
    if not private.has_perm(v_menu, 'view') then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: your role cannot use this screen');
    end if;
    v_claimed := private.claim_doc(v_doc, 'sf_save_document', v_uid);
    if v_claimed is not null then
        return v_claimed;
    end if;
    perform pg_advisory_xact_lock(hashtext('stockflow.posting'));  -- one posting at a time: checks cannot race
    begin
        select * into v_old from public.document where id = v_id for update;
        v_found := found;
        if not v_found then
            if v_action <> 'save' or coalesce((payload ->> 'base_version')::integer, 0) <> 0 then
                perform private.block('entry', 'does not exist on the server');
            end if;
            if not private.has_perm(v_menu, 'add') then
                perform private.block('PERM', 'your role cannot add this');
            end if;
            if private.pc_duty_refusal(v_type, coalesce(payload ->> 'device_code', '')) is not null then
                perform private.block('PC', private.pc_duty_refusal(v_type, coalesce(payload ->> 'device_code', '')));
            end if;
        else
            if (payload ->> 'base_version')::integer is distinct from v_old.version then
                raise exception using errcode = 'SF409', message = 'changed elsewhere';
            end if;
            v_perm := case v_action when 'save' then 'edit' else 'cancel' end;
            if v_old.doc_type <> v_type or v_old.status = 'cancelled' or v_old.parent_id is not null then
                perform private.block('entry', 'cannot be changed');
            end if;
            if not private.has_perm(v_menu, v_perm) and not (
                v_perm = 'edit' and private.current_app_role() = 'manager'
                and private.setting('manager_edit_own_same_day')::boolean and v_old.created_by = v_uid
                and (v_old.created_at at time zone 'Asia/Karachi')::date = (now() at time zone 'Asia/Karachi')::date)
            then
                perform private.block('PERM', 'your role cannot ' || v_perm || ' saved entries');
            end if;
            if v_reason = '' then
                perform private.block('reason', 'required');
            end if;
            if not (v_action = 'save' and v_type = 'job_order') then
                select string_agg(distinct d.doc_no, ', ') into v_users
                  from public.document d, jsonb_array_elements_text(d.uses) u
                 where d.status = 'active' and d.id <> v_id and d.parent_id is distinct from v_id
                   and v_old.creates ? u;
                if v_users is not null then
                    perform private.block('entry', 'cannot change: already used by ' || v_users);
                end if;
            end if;
            v_version := v_old.version + 1;
        end if;
        v_ctx := jsonb_build_object('post_id', v_post, 'user_id', v_uid, 'source_id', v_id,
            'source_no', coalesce(v_old.doc_no, payload ->> 'doc_no'), 'version', v_version,
            'date', case v_action when 'save' then (v_data ->> 'date')::date else v_old.doc_date end);
        if exists (select 1 from public.month_lock where locked
                   and month = date_trunc('month', (v_ctx ->> 'date')::date)::date) then
            perform private.block('date', 'the month is locked');
        end if;

        if v_found then  -- undo the books and set the old version aside, so the new one is checked without it
            for v_child in select * from public.document where parent_id = v_id and status = 'active' loop
                v_child_ctx := v_ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 1),
                    'source_id', v_child.id, 'source_no', v_child.doc_no, 'date', v_child.doc_date);
                perform private.reverse_source(v_child_ctx, v_reason, false);
                update public.document set status = 'cancelled', version = v_version,
                       cancel_reason = v_reason where id = v_child.id;
            end loop;
            perform private.reverse_source(v_ctx, v_reason, false);
            update public.document set status = 'cancelled', version = v_version, cancel_reason = v_reason,
                   updated_at = now() where id = v_id;
        end if;

        if v_action = 'save' then
            v_built := private.post_document(v_type, v_ctx, v_data, case when v_found then v_old.data end,
                coalesce(v_old.created_by, v_uid), nullif(payload ->> 'request', ''), false);
        end if;
        perform private.check_not_negative(v_id);
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, case when v_action = 'cancel' then 'Cancelled' when v_found then 'Edited' else 'Created' end,
                v_type, v_id::text, jsonb_build_object('reason', v_reason,
                    'old', case when v_found then v_old.data end, 'new', v_built -> 'data'));
        v_result := jsonb_build_object('status', 'applied', 'version', v_version);
    exception
        when sqlstate 'SF409' then
            v_result := jsonb_build_object('status', 'conflict', 'version', v_old.version,
                                           'reason', private.changed_by(v_old));
        when raise_exception or check_violation or unique_violation or data_exception or not_null_violation
             or foreign_key_violation or case_not_found then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;

create or replace function public.sf_decide_approval(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid      uuid := (select auth.uid());
    v_doc      uuid := (payload ->> 'client_doc_id')::uuid;
    v_id       uuid := (payload ->> 'id')::uuid;
    v_decision text := payload ->> 'decision';
    v_reason   text := btrim(coalesce(payload ->> 'reason', ''));
    v_old      public.document;
    v_version  integer;
    v_ctx      jsonb;
    v_child    jsonb;
    v_built    jsonb;
    v_claimed  jsonb;
    v_result   jsonb;
begin
    if v_doc is null or v_id is null or v_decision is null or v_decision not in ('approve', 'reject') then
        return jsonb_build_object('status', 'rejected', 'reason', 'this decision is incomplete');
    end if;
    select * into v_old from public.document where id = v_id;
    if not found or not private.has_perm(private.doc_menu(v_old.doc_type), 'view')
       or not private.may_decide(v_old.approval_kind) then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: your role cannot decide this request');
    end if;
    v_claimed := private.claim_doc(v_doc, 'sf_decide_approval', v_uid);
    if v_claimed is not null then
        return v_claimed;
    end if;
    perform pg_advisory_xact_lock(hashtext('stockflow.posting'));
    begin
        select * into v_old from public.document where id = v_id for update;
        if (payload ->> 'base_version')::integer is distinct from v_old.version or v_old.status <> 'pending' then
            raise exception using errcode = 'SF409', message = 'changed elsewhere';
        end if;
        if v_old.created_by = v_uid and private.current_app_role() <> 'owner' then
            perform private.block('PERM', 'someone else has to decide your own request');
        end if;
        if v_reason = '' then
            perform private.block('reason', 'required');
        end if;
        v_version := v_old.version + 1;
        if v_decision = 'reject' then
            update public.document set status = 'cancelled', version = v_version, cancel_reason = v_reason,
                   decided_by = v_uid, decided_at = now(), decision_reason = v_reason, updated_at = now()
             where id = v_id;
        else
            if private.doc_hidden(v_old.doc_type) <> '{}' then
                perform private.block('PERM', 'your role does not see all of this entry');
            end if;
            if exists (select 1 from public.month_lock where locked
                       and month = date_trunc('month', v_old.doc_date)::date) then
                perform private.block('date', 'the month is locked');
            end if;
            v_ctx := jsonb_build_object('post_id', coalesce((payload ->> 'post_id')::uuid, v_doc), 'user_id', v_uid,
                'source_id', v_id, 'source_no', v_old.doc_no, 'version', v_version, 'date', v_old.doc_date);
            -- only the ids of the entries made with it are taken from the caller, never the entry itself
            select coalesce(jsonb_object_agg(e.key, e.value), '{}') into v_child
              from jsonb_each(coalesce(payload -> 'data', '{}')) e
             where e.key in ('payment_id', 'payment_no', 'debit_note_id', 'debit_note_no');
            v_built := private.post_document(v_old.doc_type, v_ctx, v_old.data || v_child, v_old.data,
                                             v_old.created_by, null, true);
            update public.document set decided_by = v_uid, decided_at = now(), decision_reason = v_reason
             where id = v_id;
            perform private.check_not_negative(v_id);
        end if;
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, case v_decision when 'approve' then 'Approved' else 'Rejected' end, v_old.doc_type,
                v_id::text, jsonb_build_object('reason', v_reason, 'approval', v_old.approval_kind,
                    'requested_by', v_old.created_by, 'old', v_old.data, 'new', v_built -> 'data'));
        v_result := jsonb_build_object('status', 'applied', 'version', v_version);
    exception
        when sqlstate 'SF409' then
            v_result := jsonb_build_object('status', 'conflict', 'version', v_old.version,
                                           'reason', private.changed_by(v_old));
        when raise_exception or check_violation or unique_violation or data_exception or not_null_violation
             or foreign_key_violation or case_not_found then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;
