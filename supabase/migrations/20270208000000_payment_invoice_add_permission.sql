-- A new payment invoice has no earlier row, so the preparer test was NULL, "not (false or NULL)" was NULL, and the
-- refusal never ran: any signed-in user, a Viewer included, could create one (PERM-02).

create or replace function public.sf_payment_invoice(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid    uuid := (select auth.uid());
    v_doc    uuid := (payload ->> 'client_doc_id')::uuid;
    v_id     uuid := (payload ->> 'id')::uuid;
    v_action text := payload ->> 'action';
    v_reason text := nullif(btrim(coalesce(payload ->> 'reason', '')), '');
    d        jsonb := payload -> 'data';
    v_old    public.payment_invoice;
    v_new    public.payment_invoice;
    v_name   text;
    v_status text;
    v_menu   text;
    v_need   text;
    v_claimed uuid;
    v_result jsonb;
begin
    select u.full_name into v_name from public.app_user u where u.user_id = v_uid and u.active;
    if v_name is null or v_doc is null or v_id is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: not a StockFlow user');
    end if;
    select * into v_old from public.payment_invoice where id = v_id for update;
    v_menu := case when v_action in ('approve', 'approve_direct', 'reject', 'rescan') then 'finance.payment_approval'
                   else 'finance.payment_invoices' end;
    v_need := case v_action when 'save' then case when v_old.id is null then 'add' else 'edit' end
                            when 'print' then 'view' when 'cancel' then 'cancel' else 'edit' end;
    -- the preparer may correct and withdraw their own unsigned draft
    if not (private.has_perm(v_menu, v_need)
            or coalesce(private.current_app_role() is not null and v_action in ('save', 'cancel')
                        and v_old.prepared_by = v_uid and v_old.status in ('draft', 'pending_verification'), false)) then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: your role cannot do this');
    end if;
    insert into public.applied_doc (client_doc_id, rpc, user_id, result)
    values (v_doc, 'sf_payment_invoice', v_uid, '{"status": "applied"}')
    on conflict (client_doc_id) do nothing returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result into v_result from public.applied_doc where client_doc_id = v_doc and user_id = v_uid;
        return jsonb_build_object('status', 'duplicate', 'original_status', v_result ->> 'status',
                                  'version', v_old.version);
    end if;
    begin
        if v_old.id is null and v_action <> 'save' then
            raise exception 'no such invoice';
        end if;
        if v_old.id is not null and (payload ->> 'base_version')::integer is distinct from v_old.version then
            raise exception using errcode = 'SF409', message = 'changed elsewhere';
        end if;
        if v_old.status in ('paid', 'cancelled') then
            raise exception 'this invoice is % and cannot change', v_old.status;
        end if;
        v_status := v_old.status;
        if v_action = 'save' then
            if v_old.id is not null and v_old.status not in ('draft', 'pending_verification') then
                raise exception 'it can be edited only before it is printed';
            end if;
            insert into public.payment_invoice (id, invoice_no, invoice_date, recipient_type, recipient_id,
                recipient_name, amount, purpose, category, method, reference, remarks, authorizer_name,
                prepared_by, prepared_by_name, history, status)
            values (v_id, d ->> 'invoice_no', (d ->> 'invoice_date')::date, d ->> 'recipient_type',
                (d ->> 'recipient_id')::uuid, btrim(d ->> 'recipient_name'), (d ->> 'amount')::numeric,
                btrim(d ->> 'purpose'), d ->> 'category', d ->> 'method', coalesce(d ->> 'reference', ''),
                coalesce(d ->> 'remarks', ''), coalesce(d ->> 'authorizer_name', ''), v_uid, v_name,
                private.invoice_event('Created'),
                case when coalesce((d ->> 'draft')::boolean, false) then 'draft' else 'pending_verification' end)
            on conflict (id) do update set invoice_date = excluded.invoice_date,
                recipient_type = excluded.recipient_type, recipient_id = excluded.recipient_id,
                recipient_name = excluded.recipient_name, amount = excluded.amount, purpose = excluded.purpose,
                category = excluded.category, status = excluded.status, method = excluded.method, reference = excluded.reference,
                remarks = excluded.remarks, authorizer_name = excluded.authorizer_name,
                history = public.payment_invoice.history || private.invoice_event('Edited'),
                version = public.payment_invoice.version + 1, updated_at = now();
        else
            if v_action = 'print' then
                v_status := case when v_old.status in ('draft', 'pending_verification') then 'awaiting_signature'
                                 else v_old.status end;
            elsif v_action = 'cancel' then
                if v_reason is null then raise exception 'a reason is required'; end if;
                v_status := 'cancelled';
            elsif v_action in ('approve', 'approve_direct', 'reject', 'rescan') then
                if not (v_old.status = 'awaiting_approval' or (v_action in ('approve_direct', 'reject')
                        and v_old.status in ('pending_verification', 'awaiting_signature'))) then
                    raise exception 'this invoice is not waiting for approval';
                end if;
                if private.is_accountant() and (v_action = 'approve_direct' or v_old.prepared_by = v_uid) then
                    raise exception 'PERM: an accountant cannot approve this; a Manager or the Owner decides';
                end if;
                if v_action in ('approve', 'rescan') and payload ->> 'signed_path' is distinct from v_old.signed_path then
                    raise exception 'a newer signed copy was uploaded; open it first';
                end if;
                if v_action in ('reject', 'rescan') and v_reason is null then
                    raise exception 'a reason is required';
                end if;
                if v_action = 'approve' and not exists (select 1 from storage.objects o
                        where o.bucket_id = 'attachments' and o.name = v_old.signed_path) then
                    raise exception 'the signed invoice file is not on the server';
                end if;
                v_status := case v_action when 'reject' then 'rejected' when 'rescan' then 'awaiting_signature'
                                          else 'approved' end;
            else
                raise exception 'unknown action';
            end if;
            update public.payment_invoice set status = v_status,
                signed_path = case when v_action = 'rescan' then null else signed_path end,
                decided_by_name = case when v_action in ('approve', 'approve_direct', 'reject') then v_name
                                       else decided_by_name end,
                decided_at = case when v_action in ('approve', 'approve_direct', 'reject') then now()
                                  else decided_at end,
                approval_method = case v_action when 'approve' then 'Owner Signature'
                                  when 'approve_direct' then 'Direct Digital Approval' else approval_method end,
                reason = coalesce(v_reason, reason),
                history = history || private.invoice_event(case v_action when 'print' then 'Printed'
                    when 'cancel' then 'Cancelled' when 'approve' then 'Approved (Owner Signature)'
                    when 'approve_direct' then 'Approved (Direct Digital Approval)' when 'reject' then 'Rejected'
                    else 'New signed copy requested' end, v_reason),
                version = version + 1, updated_at = now()
            where id = v_id;
        end if;
        select * into v_new from public.payment_invoice where id = v_id;
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Payment invoice ' || v_action, 'payment_invoice', v_id::text, payload);
        v_result := jsonb_build_object('status', 'applied', 'version', v_new.version, 'row', to_jsonb(v_new));
    exception
        when sqlstate 'SF409' then
            v_result := jsonb_build_object('status', 'conflict', 'reason', sqlerrm);
        when raise_exception or check_violation or unique_violation or data_exception or not_null_violation then
            v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
    end;
    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    return v_result;
end $$;
