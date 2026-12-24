-- PF-08 (PRD Part 4 §4.4, Part 14 §10.5; BR-18, PERM-16): Field Help edits. The shipped texts live in the app; this
-- table holds one row per Owner edit (the version history). A null text = the shipped one, so "Reset to default"
-- is a row of nulls. Every active user reads them; only the Owner (flag edit_field_help) writes, through the RPC.

create table public.field_help (
    field_key   text not null references public.field_def (key),
    version     integer not null,
    english     text,
    urdu        text,
    example     text,
    used_in     text,
    change_id   bigint not null default nextval('public.change_seq'),
    updated_by  uuid,
    updated_at  timestamptz not null default now(),
    primary key (field_key, version)
);
create index field_help_change_id_idx on public.field_help (change_id);
create trigger field_help_change_id before insert or update on public.field_help
    for each row execute function private.stamp_change_id();

alter table public.field_help enable row level security;
create policy field_help_read on public.field_help for select to authenticated
    using ((select private.current_app_role()) is not null);
revoke all on public.field_help from anon, authenticated;
grant select on public.field_help to authenticated;

create function public.sf_set_field_help(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid     uuid := (select auth.uid());
    v_role    text := private.current_app_role();
    v_doc     uuid := (payload ->> 'client_doc_id')::uuid;
    v_key     text := payload ->> 'field_key';
    v_new     jsonb := jsonb_build_object('english', payload ->> 'english', 'urdu', payload ->> 'urdu',
                                          'example', payload ->> 'example', 'used_in', payload ->> 'used_in');
    v_old     public.field_help;
    v_result  jsonb;
    v_claimed uuid;
begin
    if v_uid is null or v_role is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_key is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and field_key are required');
    end if;

    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_set_field_help', v_uid)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
          into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;

    perform pg_advisory_xact_lock(hashtextextended('field_help:' || v_key, 0));
    select * into v_old from public.field_help where field_key = v_key order by version desc limit 1;

    if v_role <> 'owner' or not private.has_flag('edit_field_help') then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner changes help texts');
    elsif not exists (select 1 from public.field_def d where d.key = v_key)
          or btrim(payload ->> 'english') = '' or btrim(payload ->> 'urdu') = '' then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'not a valid help text');
    elsif coalesce(v_old.version, 0) <> coalesce((payload ->> 'base_version')::integer, -1) then
        v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                       'version', coalesce(v_old.version, 0));
    else
        insert into public.field_help (field_key, version, english, urdu, example, used_in, updated_by)
        values (v_key, coalesce(v_old.version, 0) + 1, v_new ->> 'english', v_new ->> 'urdu', v_new ->> 'example',
                v_new ->> 'used_in', v_uid);
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Help text change', 'field_help', v_key, jsonb_build_object(
            'old', jsonb_build_object('english', v_old.english, 'urdu', v_old.urdu, 'example', v_old.example,
                                      'used_in', v_old.used_in),
            'new', v_new, 'client_doc_id', v_doc));
        v_result := jsonb_build_object('status', 'applied', 'version', coalesce(v_old.version, 0) + 1);
    end if;

    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    if v_result ->> 'status' <> 'applied' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Help text change ' || (v_result ->> 'status'), 'field_help', v_key,
                jsonb_build_object('new', v_new, 'client_doc_id', v_doc));
    end if;
    return v_result;
end $$;

create function public.sf_pull_field_help(since bigint, max_rows integer default 500)
returns setof jsonb
language sql stable security invoker set search_path = '' as $$
    select to_jsonb(h) || jsonb_build_object('id', h.field_key)
    from public.field_help h
    where h.change_id > since
    order by h.change_id
    limit least(max_rows, 2000)
$$;

revoke all on function public.sf_set_field_help(jsonb) from public, anon;
revoke all on function public.sf_pull_field_help(bigint, integer) from public, anon;
grant execute on function public.sf_set_field_help(jsonb) to authenticated;
grant execute on function public.sf_pull_field_help(bigint, integer) to authenticated;

-- orphaned help edits can be approved like other entries (SYNC-22)
create or replace function public.sf_approve_entry(p_rpc text, p_author uuid, p_reason text, payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid uuid := (select auth.uid());
    v_result jsonb;
begin
    if private.current_app_role() is distinct from 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner approves entries');
    end if;
    if coalesce(btrim(p_reason), '') = '' then
        return jsonb_build_object('status', 'rejected', 'reason', 'a reason is required');
    end if;
    -- one branch per posting function; never build a function name from input
    case p_rpc
        when 'sf_upsert_party' then v_result := public.sf_upsert_party(payload);
        when 'sf_upsert_setting' then v_result := public.sf_upsert_setting(payload);
        when 'sf_set_feature_switch' then v_result := public.sf_set_feature_switch(payload);
        when 'sf_upsert_quality' then v_result := public.sf_upsert_quality(payload);
        when 'sf_upsert_employee' then v_result := public.sf_upsert_employee(payload);
        when 'sf_upsert_loom' then v_result := public.sf_upsert_loom(payload);
        when 'sf_upsert_expense_head' then v_result := public.sf_upsert_expense_head(payload);
        when 'sf_upsert_account' then v_result := public.sf_upsert_account(payload);
        when 'sf_upsert_list_item' then v_result := public.sf_upsert_list_item(payload);
        when 'sf_set_field_rule' then v_result := public.sf_set_field_rule(payload);
        when 'sf_set_field_help' then v_result := public.sf_set_field_help(payload);
        when 'sf_save_document' then v_result := public.sf_save_document(payload);
        else return jsonb_build_object('status', 'rejected', 'reason', 'this kind of entry cannot be approved');
    end case;
    if v_result ->> 'status' <> 'duplicate' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Approve entry', p_rpc, coalesce(payload ->> 'id', payload ->> 'key', ''), jsonb_build_object(
            'client_doc_id', payload ->> 'client_doc_id', 'reason', btrim(p_reason), 'outcome', v_result ->> 'status',
            'author_id', p_author,
            'author_name', (select full_name from public.app_user where user_id = p_author),
            'approved_by_name', (select full_name from public.app_user where user_id = v_uid)));
    end if;
    return v_result;
end $$;
