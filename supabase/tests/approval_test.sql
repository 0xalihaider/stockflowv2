-- P2-16: the Owner approves or cancels another person's entry; both names are audited. Rolled back.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000a2'), ('eeeeeeee-0000-0000-0000-0000000000b2');
insert into public.app_user (user_id, full_name, role, active) values
    ('eeeeeeee-0000-0000-0000-0000000000a2', 'Boss', 'owner', true),
    ('eeeeeeee-0000-0000-0000-0000000000b2', 'Left', 'manager', false);
-- a fixed code for the approved party, so that no number is used up from party_code_seq
alter table public.party alter column party_code set default 'P-APPROVE';
do $$
declare
    boss text := 'eeeeeeee-0000-0000-0000-0000000000a2';
    gone uuid := 'eeeeeeee-0000-0000-0000-0000000000b2';
    doc  uuid := gen_random_uuid();
    body jsonb;
    r jsonb;
    a public.audit_log;
begin
    body := jsonb_build_object('client_doc_id', doc, 'id', gen_random_uuid(), 'base_version', 0, 'party_name', 'Queued',
                               'party_type', 'Company', 'roles', '["Buyer"]'::jsonb, 'credit_limit', '0');
    perform set_config('request.jwt.claim.sub', gone::text, true);
    set local role authenticated;
    r := public.sf_approve_entry('sf_upsert_party', gone, 'x', body);
    assert r ->> 'status' = 'rejected', 'only the Owner approves: ' || r::text;

    perform set_config('request.jwt.claim.sub', boss, true);
    r := public.sf_approve_entry('sf_admin_set_user_role', gone, 'x', body);
    assert r ->> 'status' = 'rejected', 'only posting functions: ' || r::text;
    r := public.sf_approve_entry('sf_upsert_party', gone, ' ', body);
    assert r ->> 'status' = 'rejected', 'a reason is required: ' || r::text;
    r := public.sf_approve_entry('sf_upsert_party', gone, 'checked with them', body);
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_approve_entry('sf_upsert_party', gone, 'checked with them', body);
    assert r ->> 'status' = 'duplicate', r::text;

    r := public.sf_record_resolution(jsonb_build_object('client_doc_id', gen_random_uuid(), 'cancelled_doc_id', doc,
         'author_id', gone, 'reason', 'not wanted', 'entity', 'party'));
    assert r ->> 'status' = 'applied', r::text;
    reset role;

    select * into a from public.audit_log where action = 'Approve entry' and detail ->> 'client_doc_id' = doc::text;
    assert a.user_id::text = boss and a.detail ->> 'approved_by_name' = 'Boss' and a.detail ->> 'author_name' = 'Left',
        a.detail::text;
    assert (select count(*) from public.audit_log where action = 'Approve entry') = 1, 'the resend was audited twice';
    select * into a from public.audit_log where action = 'Cancel entry' and detail ->> 'client_doc_id' = doc::text;
    assert a.user_id::text = boss and a.detail ->> 'author_name' = 'Left' and a.detail ->> 'reason' = 'not wanted',
        a.detail::text;
    raise notice 'Approval checks passed';
end $$;
rollback;
