-- payment invoices: evidence before approval, approval before payment, one payment per invoice
insert into auth.users (id, email) values
    ('a9a9a9a9-0000-0000-0000-0000000000a1', 'pa-owner@example.com'),
    ('a9a9a9a9-0000-0000-0000-0000000000b1', 'pa-manager@example.com');
insert into public.app_user (user_id, full_name, role) values
    ('a9a9a9a9-0000-0000-0000-0000000000a1', 'PA Owner', 'owner'),
    ('a9a9a9a9-0000-0000-0000-0000000000b1', 'PA Manager', 'manager');

do $$
declare
    v_owner constant text := 'a9a9a9a9-0000-0000-0000-0000000000a1';
    v_mgr   constant text := 'a9a9a9a9-0000-0000-0000-0000000000b1';
    v_id    uuid := gen_random_uuid();
    v_path  text := 'payment_invoice/' || v_id || '/' || repeat('a', 64) || '.webp';
    r       jsonb;
    i       public.payment_invoice;
begin
    perform set_config('request.jwt.claim.sub', v_mgr, true);
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_id, 'action', 'save',
        'base_version', 0, 'data', jsonb_build_object('invoice_no', 'PI-T001', 'invoice_date', '2026-12-28',
        'recipient_type', 'Other', 'recipient_name', 'Courier', 'amount', '750', 'purpose', 'parcel',
        'category', 'Expense', 'method', 'Cash')));
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_id,
        'action', 'print', 'base_version', 1));
    assert r -> 'row' ->> 'status' = 'awaiting_signature', r::text;

    perform set_config('request.jwt.claim.sub', v_owner, true);
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_id,
        'action', 'approve', 'base_version', 2));
    assert r ->> 'status' = 'rejected', 'approved without a signed copy';
    assert (select status from public.payment_invoice where id = v_id) = 'awaiting_signature';

    insert into storage.objects (bucket_id, name) values ('attachments', v_path);
    r := public.sf_attach(jsonb_build_object('client_doc_id', gen_random_uuid(), 'entity', 'payment_invoice',
        'entity_id', v_id, 'path', v_path));
    assert r ->> 'status' = 'applied', r::text;
    select * into i from public.payment_invoice where id = v_id;
    assert i.status = 'awaiting_approval' and i.signed_path = v_path, i.status;

    perform set_config('request.jwt.claim.sub', v_mgr, true);
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_id,
        'action', 'approve', 'base_version', i.version, 'signed_path', v_path));
    assert r ->> 'status' = 'rejected', 'a manager approved by default';

    perform set_config('request.jwt.claim.sub', v_owner, true);
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_id,
        'action', 'approve', 'base_version', i.version, 'signed_path', v_path));
    assert r -> 'row' ->> 'status' = 'approved', r::text;
    r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_id,
        'action', 'approve', 'base_version', i.version + 1, 'signed_path', v_path));
    assert r ->> 'status' = 'rejected', 'approved twice';
    assert not has_table_privilege('authenticated', 'public.payment_invoice', 'update'), 'writable by clients';

    -- the gate on paying entries
    update public.feature_switch set enabled = true where key = 'payment_authorization';
    begin
        insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by)
        values (gen_random_uuid(), 'expense', 'EX-PA-0', '2026-12-28', '{"amount": "751", "paid_from": "x"}', 1,
                v_owner::uuid);
        raise exception 'unauthorized payment accepted';
    exception when raise_exception then
        assert sqlerrm like 'payment authorization%', sqlerrm;
    end;
    insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by)
    values (gen_random_uuid(), 'expense', 'EX-PA-1', '2026-12-28', '{"amount": "750", "paid_from": "x"}', 1,
            v_owner::uuid);
    select * into i from public.payment_invoice where id = v_id;
    assert i.status = 'paid' and i.paid_doc_no = 'EX-PA-1', i.status;
    begin
        insert into public.document (id, doc_type, doc_no, doc_date, data, version, created_by)
        values (gen_random_uuid(), 'expense', 'EX-PA-2', '2026-12-28', '{"amount": "750", "paid_from": "x"}', 1,
                v_owner::uuid);
        raise exception 'paid twice';
    exception when raise_exception then
        assert sqlerrm like 'payment authorization%', sqlerrm;
    end;
    update public.document set status = 'cancelled' where doc_no = 'EX-PA-1';
    assert (select status from public.payment_invoice where id = v_id) = 'approved', 'cancel did not free it';

    -- direct approval needs no signed copy; a refund is money going out
    perform set_config('request.jwt.claim.sub', v_owner, true);
    declare v_two uuid := gen_random_uuid();
    begin
        r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_two,
            'action', 'save', 'base_version', 0, 'data', jsonb_build_object('invoice_no', 'PI-T002',
            'invoice_date', '2026-12-28', 'recipient_type', 'Other', 'recipient_name', 'Transporter', 'amount', '90',
            'purpose', 'freight', 'category', 'Expense', 'method', 'Cash')));
        assert r -> 'row' ->> 'status' = 'pending_verification', r::text;
        r := public.sf_payment_invoice(jsonb_build_object('client_doc_id', gen_random_uuid(), 'id', v_two,
            'action', 'approve_direct', 'base_version', 1));
        assert r -> 'row' ->> 'approval_method' = 'Direct Digital Approval', r::text;
    end;
    assert private.paid_out('sales_return', '{"refund": "200"}') = 200, 'refund';
    assert private.paid_out('receipt', '{"amount": "200"}') = 0, 'money coming in';
    assert private.paid_out('final_settlement', '{"amount": "0"}') = 0, 'nothing paid';

    update public.feature_switch set enabled = false where key = 'payment_authorization';
    delete from public.document where doc_no = 'EX-PA-1';
    raise notice 'Payment authorization checks passed';
end $$;
