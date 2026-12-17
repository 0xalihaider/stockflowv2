-- P2-08: photos and PDFs of documents (SYNC-15, PERM-02). Files live in a private bucket under
-- <kind>/<record id>/<sha-256>.<webp|pdf>; which screen a kind belongs to decides who may add and read.
-- Files are never changed or deleted: there is deliberately no update or delete policy.

insert into storage.buckets (id, name, public, file_size_limit, allowed_mime_types)
values ('attachments', 'attachments', false, 5242880, array['image/webp', 'application/pdf'])
on conflict (id) do nothing;

-- one row per PRD Photo field; a new one is added with the screen that has it
create table private.attachment_kind (entity text primary key, sub_menu text not null);
insert into private.attachment_kind values
    ('bora_entry', 'operations.bora_entry'), ('sizing_output', 'operations.sizing_output'),
    ('sales_invoice', 'sales.invoice'), ('purchase_bill', 'finance.make_payment'),
    ('payment', 'finance.make_payment'), ('expense', 'finance.daily_expenses');

create function private.may_attach(p_path text, p_action text) returns boolean
language sql stable security definer set search_path = '' as $$
    select coalesce((
        select private.has_perm(k.sub_menu, p_action)
        from private.attachment_kind k
        where k.entity = split_part(p_path, '/', 1)
          and p_path ~ '^[a-z_]+/[0-9a-f-]{36}/[0-9a-f]{64}\.(webp|pdf)$'), false)
$$;
revoke all on function private.may_attach(text, text) from public, anon;
grant execute on function private.may_attach(text, text) to authenticated;

create policy attachments_add on storage.objects for insert to authenticated
    with check (bucket_id = 'attachments'
                and (private.may_attach(name, 'add') or private.may_attach(name, 'edit')));
create policy attachments_read on storage.objects for select to authenticated
    using (bucket_id = 'attachments' and private.may_attach(name, 'view'));

-- which files belong to which record
create table public.document_attachment (
    path        text primary key,
    entity      text not null,
    entity_id   uuid not null,
    created_by  uuid not null,
    created_at  timestamptz not null default now()
);
create index document_attachment_record_idx on public.document_attachment (entity, entity_id);
alter table public.document_attachment enable row level security;
revoke all on public.document_attachment from anon, authenticated;
grant select on public.document_attachment to authenticated;
create policy document_attachment_read on public.document_attachment for select to authenticated
    using (private.may_attach(path, 'view'));

create function public.sf_attach(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid    uuid := (select auth.uid());
    v_doc    uuid := (payload ->> 'client_doc_id')::uuid;
    v_entity text := payload ->> 'entity';
    v_id     uuid := (payload ->> 'entity_id')::uuid;
    v_path   text := payload ->> 'path';
    v_claimed uuid;
begin
    if v_doc is null or v_id is null or split_part(v_path, '/', 1) is distinct from v_entity
       or split_part(v_path, '/', 2) is distinct from v_id::text
       or not (private.may_attach(v_path, 'add') or private.may_attach(v_path, 'edit')) then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: this file cannot be attached');
    end if;
    insert into public.applied_doc (client_doc_id, rpc, user_id, result)
    values (v_doc, 'sf_attach', v_uid, '{"status": "applied"}')
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        return jsonb_build_object('status', 'duplicate', 'original_status', 'applied');
    end if;
    insert into public.document_attachment (path, entity, entity_id, created_by)
    values (v_path, v_entity, v_id, v_uid)
    on conflict (path) do nothing;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'Attach file', v_entity, v_id::text, payload);
    return jsonb_build_object('status', 'applied');
end $$;
revoke all on function public.sf_attach(jsonb) from public, anon;
grant execute on function public.sf_attach(jsonb) to authenticated;
