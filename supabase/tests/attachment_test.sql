-- P2-08: photos. A role reaches them exactly as far as it reaches the screen they belong to. Rolled back.
begin;
insert into auth.users values ('eeeeeeee-0000-0000-0000-0000000000a3'), ('eeeeeeee-0000-0000-0000-0000000000b3'),
                              ('eeeeeeee-0000-0000-0000-0000000000c3');
insert into public.app_user (user_id, full_name, role) values
    ('eeeeeeee-0000-0000-0000-0000000000a3', 'Boss', 'owner'),
    ('eeeeeeee-0000-0000-0000-0000000000b3', 'Looker', 'viewer');

create function pg_temp.may_upload(p_user text, p_name text) returns boolean language plpgsql as $$
begin
    perform set_config('request.jwt.claim.sub', p_user, true);
    set local role authenticated;
    begin
        insert into storage.objects (bucket_id, name) values ('attachments', p_name);
    exception when insufficient_privilege then
        reset role;
        return false;
    end;
    reset role;
    return true;
end $$;

do $$
declare
    boss text := 'eeeeeeee-0000-0000-0000-0000000000a3';
    looker text := 'eeeeeeee-0000-0000-0000-0000000000b3';
    stranger text := 'eeeeeeee-0000-0000-0000-0000000000c3';
    record uuid := gen_random_uuid();
    path text;
    doc uuid := gen_random_uuid();
    r jsonb;
    body jsonb;
begin
    path := 'bora_entry/' || record || '/' || repeat('a', 64) || '.webp';
    assert not (select public from storage.buckets where id = 'attachments'), 'the bucket is public';
    assert pg_temp.may_upload(boss, path), 'the Owner could not upload';
    assert not pg_temp.may_upload(looker, replace(path, repeat('a', 64), repeat('b', 64))), 'a Viewer uploaded';
    assert not pg_temp.may_upload(stranger, replace(path, repeat('a', 64), repeat('c', 64))), 'a stranger uploaded';
    assert not pg_temp.may_upload(boss, 'payroll/' || record || '/' || repeat('a', 64) || '.webp'), 'unknown kind';
    assert not pg_temp.may_upload(boss, 'bora_entry/' || record || '/anything.exe'), 'odd file name';

    perform set_config('request.jwt.claim.sub', looker, true);
    set local role authenticated;
    assert (select count(*) from storage.objects where name = path) = 1, 'a Viewer of Bora Entry cannot read';
    delete from storage.objects where name = path;
    update storage.objects set name = name || '.x' where name = path;
    assert (select count(*) from storage.objects where name = path) = 1, 'a file was changed or deleted';
    perform set_config('request.jwt.claim.sub', stranger, true);
    assert (select count(*) from storage.objects) = 0, 'a stranger can list files';

    body := jsonb_build_object('client_doc_id', doc, 'entity', 'bora_entry', 'entity_id', record, 'path', path);
    r := public.sf_attach(body);
    assert r ->> 'status' = 'rejected', 'a stranger attached: ' || r::text;
    perform set_config('request.jwt.claim.sub', boss, true);
    r := public.sf_attach(body || jsonb_build_object('client_doc_id', gen_random_uuid(), 'entity', 'payment'));
    assert r ->> 'status' = 'rejected', 'a path of another kind was accepted: ' || r::text;
    r := public.sf_attach(body);
    assert r ->> 'status' = 'applied', r::text;
    r := public.sf_attach(body);
    assert r ->> 'status' = 'duplicate' and r ->> 'original_status' = 'applied', r::text;
    assert (select count(*) from public.document_attachment) = 1, 'attached twice';
    perform set_config('request.jwt.claim.sub', stranger, true);
    assert (select count(*) from public.document_attachment) = 0, 'a stranger sees paths';
    reset role;
    raise notice 'Attachment checks passed';
end $$;
rollback;
