-- Payment authorization: an invoice is printed, signed by the owner on paper, photographed and approved on the
-- server before the money counts as authorized. Approval and payment are separate states. Only these functions
-- write the table; the switch starts Off, so current payment screens behave as before.

insert into public.feature_switch (key, parent, legacy, enabled) values ('payment_authorization', null, false, false);

insert into public.permission_item (sub_menu) values ('finance.payment_invoices'), ('finance.payment_approval')
on conflict do nothing;
insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel) values
    ('owner', 'finance.payment_invoices', true, true, true, true),
    ('manager', 'finance.payment_invoices', true, true, false, false),
    ('accountant', 'finance.payment_invoices', true, true, true, false),
    ('viewer', 'finance.payment_invoices', false, false, false, false),
    ('owner', 'finance.payment_approval', true, false, true, false),
    ('manager', 'finance.payment_approval', false, false, false, false),
    ('accountant', 'finance.payment_approval', false, false, false, false),
    ('viewer', 'finance.payment_approval', false, false, false, false)
on conflict (role, sub_menu) do nothing;

insert into private.attachment_kind values ('payment_invoice', 'finance.payment_invoices')
on conflict (entity) do nothing;

create table public.payment_invoice (
    id               uuid primary key,
    invoice_no       text not null unique check (length(btrim(invoice_no)) > 0),
    invoice_date     date not null,
    recipient_type   text not null check (recipient_type in ('Employee', 'Supplier', 'Contractor', 'Customer', 'Transporter', 'Other')),
    recipient_id     uuid,
    recipient_name   text not null check (length(btrim(recipient_name)) > 0),
    amount           numeric not null check (amount > 0),
    purpose          text not null check (length(btrim(purpose)) > 0),
    category         text not null check (category in ('Supplier payment', 'Contractor payment', 'Salary', 'Advance',
                                                       'Reimbursement', 'Expense', 'Refund', 'Other')),
    method           text not null check (method in ('Cash', 'Bank transfer', 'Cheque')),
    reference        text not null default '',
    remarks          text not null default '',
    authorizer_name  text not null default '',
    status           text not null default 'draft' check (status in ('draft', 'pending_verification',
                     'awaiting_signature', 'awaiting_approval', 'approved', 'rejected', 'paid', 'cancelled')),
    prepared_by      uuid not null,
    prepared_by_name text not null,
    signed_path      text,
    uploaded_by_name text,
    decided_by_name  text,
    decided_at       timestamptz,
    reason           text,
    approval_method  text check (approval_method in ('Owner Signature', 'Direct Digital Approval')),
    paid_document_id uuid,
    paid_doc_no      text,
    paid_at          timestamptz,
    history          jsonb not null default '[]',
    version          integer not null default 1,
    updated_at       timestamptz not null default now(),
    change_id        bigint not null default nextval('public.change_seq')
);
create index payment_invoice_change_id_idx on public.payment_invoice (change_id);
create index payment_invoice_status_idx on public.payment_invoice (status);
create unique index payment_invoice_paid_idx on public.payment_invoice (paid_document_id);
create trigger payment_invoice_change_id before insert or update on public.payment_invoice
    for each row execute function private.stamp_change_id();

-- who may read a row: salary-type recipients also need View Salaries, except for the person who prepared it
create function private.may_see_invoice(p_type text, p_preparer uuid) returns boolean
language sql stable security definer set search_path = '' as $$
    select (private.has_perm('finance.payment_invoices', 'view') or private.has_perm('finance.payment_approval', 'view'))
       and (p_type <> 'Employee' or private.has_flag('view_salaries') or p_preparer = (select auth.uid()))
$$;
revoke all on function private.may_see_invoice(text, uuid) from public, anon;
grant execute on function private.may_see_invoice(text, uuid) to authenticated;

alter table public.payment_invoice enable row level security;
revoke all on public.payment_invoice from anon, authenticated;
grant select on public.payment_invoice to authenticated;
create policy payment_invoice_read on public.payment_invoice for select to authenticated
    using (private.may_see_invoice(recipient_type, prepared_by));

create function private.invoice_event(p_action text, p_reason text default null) returns jsonb
language sql stable security definer set search_path = '' as $$
    select jsonb_build_array(jsonb_build_object('at', now(), 'action', p_action, 'reason', p_reason,
        'by', (select u.full_name from public.app_user u where u.user_id = (select auth.uid()))))
$$;
revoke all on function private.invoice_event(text, text) from public, anon, authenticated;

-- an accountant, or a role copied from one, never approves directly nor decides their own entry
create function private.is_accountant() returns boolean
language sql stable security definer set search_path = '' as $$
    select exists (select 1 from public.app_role r
                   where r.role = private.current_app_role() and 'accountant' in (r.role, r.copied_from))
$$;
revoke all on function private.is_accountant() from public, anon, authenticated;

create function public.sf_payment_invoice(payload jsonb) returns jsonb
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
            or (v_action in ('save', 'cancel') and v_old.prepared_by = v_uid and v_old.status in ('draft', 'pending_verification'))) then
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
revoke all on function public.sf_payment_invoice(jsonb) from public, anon;
grant execute on function public.sf_payment_invoice(jsonb) to authenticated;

create function public.sf_pull_payment_invoices(since bigint, max_rows integer)
returns setof public.payment_invoice
language sql stable security definer set search_path = '' as $$
    select * from public.payment_invoice p
    where p.change_id > since and private.may_see_invoice(p.recipient_type, p.prepared_by)
    order by p.change_id limit least(max_rows, 1000)
$$;
revoke all on function public.sf_pull_payment_invoices(bigint, integer) from public, anon;
grant execute on function public.sf_pull_payment_invoices(bigint, integer) to authenticated;

-- A signed copy moves the invoice into the approval queue. After a decision a further file changes nothing, so
-- the evidence that was approved stays the one on the invoice (storage files are never replaced or deleted).
create function private.invoice_signed() returns trigger
language plpgsql security definer set search_path = '' as $$
begin
    update public.payment_invoice set signed_path = new.path, status = 'awaiting_approval',
        uploaded_by_name = (select u.full_name from public.app_user u where u.user_id = new.created_by),
        history = history || private.invoice_event('Signed copy uploaded'),
        version = version + 1, updated_at = now()
    where id = new.entity_id and status in ('awaiting_signature', 'awaiting_approval', 'rejected');
    return new;
end $$;
create trigger payment_invoice_signed after insert on public.document_attachment
    for each row when (new.entity = 'payment_invoice') execute function private.invoice_signed();

-- The money an entry pays out; 0 = none (on credit, or a settlement that only collects). As payment_auth.paid_out
create function private.paid_out(p_type text, d jsonb) returns numeric
language sql immutable set search_path = '' as $$
    select coalesce(case
        when p_type = 'expense' and d ->> 'paid_from' is null then 0
        when p_type = 'sales_return' then (d ->> 'refund')::numeric
        when p_type in ('payment', 'expense', 'advance', 'pay_worker', 'final_settlement') then (d ->> 'amount')::numeric
    end, 0)
$$;

-- The same rule as services/payment_auth.fits
create function private.invoice_fits(i public.payment_invoice, p_type text, d jsonb, p_party uuid) returns boolean
language sql stable set search_path = '' as $$
    select coalesce(i.amount = private.paid_out(p_type, d) and case
        when p_type = 'payment' then i.category in ('Supplier payment', 'Contractor payment', 'Other')
                                     and i.recipient_id = p_party
        when p_type = 'advance' then i.category = 'Advance' and i.recipient_id = (d ->> 'employee_id')::uuid
        when p_type in ('pay_worker', 'final_settlement')
             then i.category = 'Salary' and i.recipient_id = (d ->> 'employee_id')::uuid
        when p_type = 'expense' then i.category in ('Expense', 'Reimbursement')
        when p_type = 'sales_return' then i.category = 'Refund' and i.recipient_id = p_party
    end, false)
$$;

create function private.authorize_payment() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    c_paying constant text[] := array['payment', 'expense', 'advance', 'pay_worker', 'final_settlement', 'sales_return'];
    v_inv    public.payment_invoice;
begin
    if new.status = 'cancelled' then
        update public.payment_invoice set status = 'approved', paid_document_id = null, paid_doc_no = null,
            paid_at = null, history = history || private.invoice_event('Payment cancelled'),
            version = version + 1, updated_at = now()
        where paid_document_id = new.id;
        return new;
    end if;
    if new.status <> 'active' or private.paid_out(new.doc_type, new.data) = 0
       or exists (select 1 from public.document p where p.id = new.parent_id and p.doc_type = any (c_paying)) then
        return new;
    end if;
    select * into v_inv from public.payment_invoice i where i.paid_document_id = new.id;
    if found then
        if not private.invoice_fits(v_inv, new.doc_type, new.data, new.party_id) then
            raise exception 'this entry no longer matches payment invoice %', v_inv.invoice_no;
        end if;
        return new;
    end if;
    if not private.feature_on('payment_authorization') then
        return new;
    end if;
    -- an entry saved before the switch was on may be edited while what is paid stays the same
    if tg_op = 'UPDATE' and old.status = 'active' and private.paid_out(old.doc_type, old.data) = private.paid_out(new.doc_type, new.data)
       and old.party_id is not distinct from new.party_id
       and old.data ->> 'employee_id' is not distinct from new.data ->> 'employee_id' then
        return new;
    end if;
    select * into v_inv from public.payment_invoice i
    where i.status = 'approved' and private.invoice_fits(i, new.doc_type, new.data, new.party_id)
    order by i.decided_at, i.id limit 1 for update skip locked;
    if not found then
        raise exception 'payment authorization: no approved payment invoice for this recipient and amount. Create one under Finance > Payment Invoices';
    end if;
    update public.payment_invoice set status = 'paid', paid_document_id = new.id, paid_doc_no = new.doc_no,
        paid_at = now(), history = history || private.invoice_event('Paid with ' || new.doc_no),
        version = version + 1, updated_at = now()
    where id = v_inv.id;
    return new;
end $$;
revoke all on function private.invoice_signed(), private.authorize_payment() from public, anon, authenticated;
revoke all on function private.paid_out(text, jsonb) from public, anon;
revoke all on function private.invoice_fits(public.payment_invoice, text, jsonb, uuid) from public, anon;
create trigger document_payment_authorization after insert or update on public.document
    for each row execute function private.authorize_payment();
