-- PERM-02: a role without Add cannot create a payment invoice by calling the server directly. Rolled back.
begin;
insert into auth.users (id, encrypted_password) values
    ('f2000000-0000-0000-0000-0000000000a1', 'x'), ('f2000000-0000-0000-0000-0000000000d1', 'x');
update public.app_user set active = false where role = 'owner';
insert into public.app_user (user_id, full_name, role) values
    ('f2000000-0000-0000-0000-0000000000a1', 'T Owner', 'owner'),
    ('f2000000-0000-0000-0000-0000000000d1', 'T Viewer', 'viewer');

do $$
declare
    r jsonb;
    payload constant jsonb := jsonb_build_object('action', 'save', 'base_version', 0, 'data', jsonb_build_object(
        'invoice_no', 'PI-VIEW1', 'invoice_date', '2026-12-29', 'recipient_type', 'Other', 'recipient_name', 'Courier',
        'amount', '10', 'purpose', 'parcel', 'category', 'Other', 'method', 'Cash'));
begin
    perform set_config('request.jwt.claim.sub', 'f2000000-0000-0000-0000-0000000000d1', true);
    set local role authenticated;
    r := public.sf_payment_invoice(payload || jsonb_build_object('client_doc_id', gen_random_uuid(),
                                                                 'id', gen_random_uuid()));
    assert r ->> 'status' = 'rejected' and r ->> 'reason' like 'PERM%', 'a Viewer created an invoice: ' || r::text;
    reset role;
    assert not exists (select 1 from public.payment_invoice where invoice_no = 'PI-VIEW1'), 'the row was stored';
end $$;
rollback;
