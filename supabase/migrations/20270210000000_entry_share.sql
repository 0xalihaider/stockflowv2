-- Client feedback, 30 Dec 2026: send a saved Bora Entry on WhatsApp as a read-only link that expires.
-- The link's token is never stored, only its SHA-256. Nothing is copied: the page reads the record and the files
-- already held. Money is not part of what a link shows.
insert into public.feature_switch (key, parent, legacy, enabled) values ('whatsapp_share', null, false, true);

create table private.entry_share (
    token_hash  text primary key check (token_hash ~ '^[0-9a-f]{64}$'),
    document_id uuid not null references public.document (id),
    created_by  uuid not null,
    created_at  timestamptz not null default now(),
    expires_at  timestamptz not null,
    revoked_at  timestamptz,
    revoked_by  uuid
);
create index entry_share_document_idx on private.entry_share (document_id);
revoke all on private.entry_share from public, anon, authenticated;

create function public.sf_create_entry_share(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid  uuid := (select auth.uid());
    v_id   uuid := (payload ->> 'document_id')::uuid;
    v_hash text := payload ->> 'token_hash';
    v_days integer := coalesce((payload ->> 'days')::integer, 7);
    v_until timestamptz;
begin
    if v_uid is null or private.current_app_role() is null
       or not private.has_perm('operations.bora_entry', 'view') then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: you may not share this entry');
    end if;
    if not private.feature_on('whatsapp_share') then
        return jsonb_build_object('status', 'rejected', 'reason', 'Send via WhatsApp is switched off');
    end if;
    if v_days not between 1 and 30 or v_hash is null or v_hash !~ '^[0-9a-f]{64}$' then
        return jsonb_build_object('status', 'rejected', 'reason', 'the request is not valid');
    end if;
    if not exists (select 1 from public.document
                   where id = v_id and doc_type = 'bora_entry' and status = 'active') then
        return jsonb_build_object('status', 'rejected', 'reason', 'this entry is not on the server or was cancelled');
    end if;
    v_until := now() + make_interval(days => v_days);
    insert into private.entry_share (token_hash, document_id, created_by, expires_at)
    values (v_hash, v_id, v_uid, v_until);
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'Share link made', 'bora_entry', v_id::text, jsonb_build_object('expires_at', v_until));
    return jsonb_build_object('status', 'applied', 'expires_at', v_until);
end $$;

-- the Owner stops every link of an entry; anyone else only the links they made
create function public.sf_revoke_entry_share(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid   uuid := (select auth.uid());
    v_id    uuid := (payload ->> 'document_id')::uuid;
    v_count integer;
begin
    if v_uid is null or private.current_app_role() is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: not signed in');
    end if;
    update private.entry_share set revoked_at = now(), revoked_by = v_uid
    where document_id = v_id and revoked_at is null and expires_at > now()
      and (created_by = v_uid or private.current_app_role() = 'owner');
    get diagnostics v_count = row_count;
    if v_count > 0 then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Share links stopped', 'bora_entry', v_id::text, jsonb_build_object('count', v_count));
    end if;
    return jsonb_build_object('status', 'applied', 'revoked', v_count);
end $$;

-- What a link shows, for the share-entry function only. Null for anything that should not open: unknown, expired or
-- stopped token, cancelled entry, switch off, or a sharer who has since lost access. The sharer's own hidden fields
-- are left out (PERM-02); the fields are listed here one by one, so a new key is never shown by accident.
create function public.sf_shared_entry(p_token_hash text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_share  private.entry_share;
    v_doc    public.document;
    v_sub    text := current_setting('request.jwt.claim.sub', true);
    v_hidden text[];
    v_lines  jsonb;
    v_out    jsonb;
begin
    select * into v_share from private.entry_share
    where token_hash = p_token_hash and revoked_at is null and expires_at > now();
    if not found or not private.feature_on('whatsapp_share') then
        return null;
    end if;
    select * into v_doc from public.document
    where id = v_share.document_id and doc_type = 'bora_entry' and status = 'active';
    if not found then
        return null;
    end if;
    -- judge access and field rules as the person who shared it, for the length of this call
    perform set_config('request.jwt.claim.sub', v_share.created_by::text, true);
    if private.current_app_role() is not null and private.has_perm('operations.bora_entry', 'view') then
        v_hidden := private.hidden_names('bora_entry');
        select coalesce(jsonb_agg(jsonb_strip_nulls(jsonb_build_object(
                   'yarn_type', coalesce((select i.name from public.list_item i
                                          where i.kind = 'yarn_type' and i.code = l.value ->> 'yarn_type'),
                                         l.value ->> 'yarn_type'),
                   'count', l.value ->> 'count', 'use', l.value ->> 'use', 'lot_no', l.value ->> 'lot_no',
                   'bags', l.value ->> 'bags', 'weight_unit', l.value ->> 'weight_unit',
                   'unit_per_bag', l.value ->> 'unit_per_bag', 'unit_weighed', l.value ->> 'unit_weighed',
                   'weight_lbs', coalesce(l.value ->> 'weighed_lbs', l.value ->> 'total_lbs'))
                   - v_hidden
                   - case when v_hidden && array['weighed_lbs', 'total_lbs'] then array['weight_lbs']
                          else '{}'::text[] end) order by l.ordinality), '[]')
          into v_lines
        from jsonb_array_elements(v_doc.data -> 'lines') with ordinality l;
        v_out := jsonb_build_object(
            'doc_no', v_doc.doc_no, 'date', v_doc.doc_date, 'expires_at', v_share.expires_at, 'lines', v_lines,
            'supplier', case when 'party_id' = any (v_hidden) then null
                             else (select p.party_name from public.party p where p.id = v_doc.party_id) end,
            'files', case when 'photo' = any (v_hidden) then '[]'::jsonb
                          else coalesce((select jsonb_agg(a.path order by a.created_at)
                                         from public.document_attachment a
                                         where a.entity = 'bora_entry' and a.entity_id = v_doc.id), '[]') end);
    end if;
    perform set_config('request.jwt.claim.sub', coalesce(v_sub, ''), true);
    return v_out;
end $$;

revoke all on function public.sf_create_entry_share(jsonb), public.sf_revoke_entry_share(jsonb),
    public.sf_shared_entry(text) from public, anon, authenticated;
grant execute on function public.sf_create_entry_share(jsonb), public.sf_revoke_entry_share(jsonb) to authenticated;
grant execute on function public.sf_shared_entry(text) to service_role;
