-- PF-19 (PRD Part 14 §10.2; PERM-17, SYNC-30, BR-10, CC-71): approval requests. A request is a document with
-- status 'pending': it has no book lines, so no balance or derived record sees it. Only sf_decide_approval, for a
-- holder of the flag, posts or rejects it; the server decides for itself which entries need approval.
alter table public.document drop constraint document_status_check;
alter table public.document add constraint document_status_check check (status in ('active', 'pending', 'cancelled'));
alter table public.document
    add column approval_kind text
        check (approval_kind in ('large_expense', 'large_advance', 'over_receipt', 'credit_override')),
    add column decided_by uuid,
    add column decided_at timestamptz,
    add column decision_reason text;

-- which kind of approval this user needs for a built entry; null = post it. No type needs one yet: each step
-- that adds a type replaces this with its rule, using the helpers below (services/approvals.py says the same).
create function private.approval_kind(p_type text, d jsonb, p_party uuid) returns text
language sql stable set search_path = '' as $$
    select null::text
$$;

create function private.may_decide(p_kind text) returns boolean
language sql stable security definer set search_path = '' as $$
    select coalesce(case p_kind
        when 'large_expense' then private.has_flag('approve_large_expense')
        when 'large_advance' then private.has_flag('approve_advance')
        when 'credit_override' then private.has_flag('override_credit_limit')
        when 'over_receipt' then private.current_app_role() = 'owner'
    end, false)
$$;

create function private.request_if(p_kind text, p_needed boolean) returns text
language sql stable set search_path = '' as $$
    select case when p_needed and not private.may_decide(p_kind) then p_kind end
$$;

create function private.large_expense(p_amount numeric) returns text
language sql stable set search_path = '' as $$
    select private.request_if('large_expense', p_amount > private.setting('large_expense_approval_above')::numeric)
$$;

create function private.large_advance(p_amount numeric) returns text
language sql stable set search_path = '' as $$
    select private.request_if('large_advance', p_amount > private.setting('advance_approval_above')::numeric)
$$;

create function private.over_receipt(p_received numeric, p_still numeric) returns text
language sql stable set search_path = '' as $$
    select private.request_if('over_receipt',
        p_received > p_still * (100 + private.setting('over_receipt_allowance_pct')::numeric) / 100)
$$;

create function private.credit_override(p_blocked boolean) returns text
language sql stable set search_path = '' as $$
    select private.request_if('credit_override', p_blocked)
$$;

-- The books of one saved entry and of the entries made with it (FIN-11, FIN-19). An entry that needs approval is
-- built and checked, then everything it posted is rolled back and it is stored as 'pending' (PERM-17).
create function private.post_document(p_type text, ctx jsonb, d jsonb, p_old jsonb, p_creator uuid,
                                      p_request text, p_approved boolean) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_id      uuid := (ctx ->> 'source_id')::uuid;
    v_post    uuid := (ctx ->> 'post_id')::uuid;
    v_version integer := (ctx ->> 'version')::integer;
    v_built   jsonb;
    v_kind    text;
    v_needs   text;
    v_child_ctx jsonb;
    v_bill    uuid;
    v_take    numeric;
    v_pay     jsonb;
    v_pay_id  uuid;
    v_note    jsonb;
    v_note_id uuid;
begin
    begin
        v_built := private.apply_document(p_type, ctx, d, p_old);
        if not p_approved then
            v_needs := private.approval_kind(p_type, v_built -> 'data', (v_built ->> 'party_id')::uuid);
            if v_needs is not null and p_request is null then
                perform private.block('approval', 'this entry needs approval; save it again');
            end if;
            v_kind := p_request;  -- asking is always allowed: it posts less
        end if;
        if v_kind is not null then
            raise exception using errcode = 'SF202', message = 'held for approval';
        end if;
    exception
        when sqlstate 'SF202' then null;  -- the lines are gone; v_built keeps the calculated values
    end;
    perform private.store_document(v_id, p_type, ctx, v_built, v_version, p_creator, null);
    update public.document set status = case when v_kind is null then 'active' else 'pending' end,
           approval_kind = coalesce(v_kind, case when p_approved then approval_kind end),
           decided_by = null, decided_at = null, decision_reason = null
     where id = v_id;
    if v_kind is not null then
        return v_built;
    end if;
    select b.id into v_bill from public.bill b where b.source_id = v_id
       and not exists (select 1 from public.bill_void x where x.bill_id = b.id);
    -- first: the claim comes off its own bill (FIN-19, PD-76)
    if coalesce((v_built -> 'data' ->> 'claim_amount')::numeric, 0) > 0 then
        v_note_id := (v_built -> 'data' ->> 'debit_note_id')::uuid;
        v_child_ctx := ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 2),
            'source_id', v_note_id, 'source_no', v_built -> 'data' ->> 'debit_note_no');
        v_note := private.doc_debit_note(v_child_ctx, jsonb_build_object('party_id', v_built ->> 'party_id',
            'amount', v_built -> 'data' ->> 'claim_amount', 'bill_id', v_bill,
            'notes', 'Claim with ' || (ctx ->> 'source_no')));
        perform private.store_document(v_note_id, 'debit_note', v_child_ctx, v_note, v_version,
                                       p_creator, v_id);
    end if;
    if coalesce((v_built -> 'data' ->> 'paid_now')::numeric, 0) > 0 then  -- FIN-11
        v_pay_id := (v_built -> 'data' ->> 'payment_id')::uuid;
        v_take := least((v_built -> 'data' ->> 'paid_now')::numeric, private.bill_balance(v_bill));
        v_child_ctx := ctx || jsonb_build_object('post_id', private.line_id(v_post, 'child', 1),
            'source_id', v_pay_id, 'source_no', v_built -> 'data' ->> 'payment_no');
        v_pay := private.doc_payment(v_child_ctx, jsonb_build_object('date', ctx ->> 'date',
            'party_id', v_built ->> 'party_id', 'amount', v_built -> 'data' ->> 'paid_now',
            'account_id', v_built -> 'data' ->> 'paid_from',
            'notes', 'Paid now with ' || (ctx ->> 'source_no'),
            'allocations', case when v_take > 0 then jsonb_build_array(jsonb_build_object('bill_id', v_bill,
                'amount', private.txt(v_take))) else '[]'::jsonb end));
        perform private.store_document(v_pay_id, 'payment', v_child_ctx, v_pay, v_version,
                                       p_creator, v_id);
    end if;
    return v_built;
end $$;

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
                                           'reason', 'this entry was changed on another PC');
        when raise_exception or check_violation or unique_violation or data_exception or not_null_violation
             or foreign_key_violation or case_not_found then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;


-- approve: the stored entry is built and checked again, then posted once. reject: cancelled with the reason.
create function public.sf_decide_approval(payload jsonb) returns jsonb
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
                                           'reason', 'this request was changed or decided on another PC');
        when raise_exception or check_violation or unique_violation or data_exception or not_null_violation
             or foreign_key_violation or case_not_found then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    perform private.finish_doc(v_doc, v_result);
    return v_result;
end $$;
revoke all on function public.sf_decide_approval(jsonb) from public, anon;
grant execute on function public.sf_decide_approval(jsonb) to authenticated;

revoke all on function private.approval_kind(text, jsonb, uuid), private.may_decide(text),
    private.request_if(text, boolean), private.large_expense(numeric), private.large_advance(numeric),
    private.over_receipt(numeric, numeric), private.credit_override(boolean),
    private.post_document(text, jsonb, jsonb, jsonb, uuid, text, boolean) from public, anon, authenticated;
