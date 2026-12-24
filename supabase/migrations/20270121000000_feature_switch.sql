-- PF-01 (PRD Part 4 §4.3, Part 14 §10.4; ADR-0004 §1 and §3): Feature Control switches, the same rows as
-- domain/features.py. Every active user reads them; only the Owner (flag manage_features) changes them.

create table public.feature_switch (
    key         text primary key,
    parent      text references public.feature_switch (key),
    legacy      boolean not null,
    enabled     boolean not null,
    version     integer not null default 1,
    change_id   bigint not null default nextval('public.change_seq'),
    updated_by  uuid,
    updated_at  timestamptz not null default now()
);
create index feature_switch_change_id_idx on public.feature_switch (change_id);
create trigger feature_switch_change_id before insert or update on public.feature_switch
    for each row execute function private.stamp_change_id();

insert into public.feature_switch (key, parent, legacy, enabled) values
    ('waste_tracking', null, false, true),
    ('dispatch_gatepass', null, false, true),
    ('processing', null, false, true),
    ('in_house_packing', 'processing', false, true),
    ('job_work', null, false, true),
    ('direct_beam_receipt', null, false, true),
    ('contract_pay', null, false, true),
    ('attendance_register', null, false, true),
    ('daily_production', null, false, true),
    ('pick_counter', null, false, true),
    ('than_weight_check', null, false, true),
    ('cheques', null, false, true),
    ('credit_limits', null, false, true),
    ('month_lock', null, false, true),
    ('minimum_wage_check', null, false, true),
    ('multi_unit_packed', null, false, true),
    ('legacy_gatepasses', null, true, false),
    ('legacy_waste_sale', null, true, false),
    ('legacy_production_pay', null, true, false),
    ('legacy_b_grade', null, true, false),
    ('legacy_bana_posting', null, true, false);

alter table public.feature_switch enable row level security;
create policy feature_switch_read on public.feature_switch for select to authenticated
    using ((select private.current_app_role()) is not null);
revoke all on public.feature_switch from anon, authenticated;
grant select on public.feature_switch to authenticated;

-- the server's read of a switch: off when it, or any parent of it, is off (and for an unknown key)
create function private.feature_on(p_key text) returns boolean
language sql stable security definer set search_path = '' as $$
    with recursive up as (
        select f.parent, f.enabled from public.feature_switch f where f.key = p_key
        union all
        select f.parent, f.enabled from public.feature_switch f join up on f.key = up.parent
    )
    select coalesce(bool_and(enabled), false) from up
$$;
revoke all on function private.feature_on(text) from public, anon;

create function public.sf_set_feature_switch(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid      uuid := (select auth.uid());
    v_role     text := private.current_app_role();
    v_doc      uuid := (payload ->> 'client_doc_id')::uuid;
    v_key      text := payload ->> 'key';
    v_on       boolean;
    v_row      public.feature_switch;
    v_changed  text;
    v_version  integer;
    v_versions jsonb := '{}';
    v_result   jsonb;
    v_claimed  uuid;
begin
    if v_uid is null or v_role is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_key is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and key are required');
    end if;

    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_set_feature_switch', v_uid)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
          into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;

    -- every row, in one order: a parent going off and its child coming on cannot pass each other
    perform 1 from public.feature_switch order by key for update;
    select * into v_row from public.feature_switch where key = v_key;
    if jsonb_typeof(payload -> 'enabled') = 'boolean' then
        v_on := (payload ->> 'enabled')::boolean;
    end if;

    if v_role <> 'owner' or not private.has_flag('manage_features') then
        v_result := jsonb_build_object('status', 'rejected',
                                       'reason', 'PERM: only the Owner changes Feature Control');
    elsif v_row.key is null or v_on is null then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'not a valid feature switch change');
    elsif v_row.version <> coalesce((payload ->> 'base_version')::integer, 0) then
        v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                       'version', v_row.version);
    elsif v_on and v_row.parent is not null and not private.feature_on(v_row.parent)
          and payload -> 'with_parent' is distinct from 'true'::jsonb then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'switch the parent feature on first');
    else
        -- the switch itself, then what moves with it (§10.4): an off parent above it, or on children below it
        for v_changed in
            select f.key from public.feature_switch f
             where f.key = v_key
                or (v_on and f.key = v_row.parent and not f.enabled)
                or (not v_on and f.parent = v_key and f.enabled)
        loop
            insert into public.audit_log (user_id, action, entity, entity_id, detail)
            select v_uid, 'Feature switch', 'feature_switch', v_changed,
                   jsonb_build_object('old', f.enabled, 'new', v_on, 'client_doc_id', v_doc)
              from public.feature_switch f where f.key = v_changed;
            update public.feature_switch
               set enabled = v_on, version = version + 1, updated_by = v_uid, updated_at = now()
             where key = v_changed
            returning version into v_version;
            v_versions := v_versions || jsonb_build_object(v_changed, v_version);
        end loop;
        v_result := jsonb_build_object('status', 'applied', 'version', (v_versions ->> v_key)::integer,
                                       'versions', v_versions);
    end if;

    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    if v_result ->> 'status' <> 'applied' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Feature switch ' || (v_result ->> 'status'), 'feature_switch', v_key,
                jsonb_build_object('new', payload -> 'enabled', 'client_doc_id', v_doc));
    end if;
    return v_result;
end $$;

create function public.sf_pull_feature_switches(since bigint, max_rows integer default 500)
returns setof jsonb
language sql stable security invoker set search_path = '' as $$
    select to_jsonb(f) || jsonb_build_object('id', f.key)
    from public.feature_switch f
    where f.change_id > since
    order by f.change_id
    limit least(max_rows, 2000)
$$;

revoke all on function public.sf_set_feature_switch(jsonb) from public, anon;
revoke all on function public.sf_pull_feature_switches(bigint, integer) from public, anon;
grant execute on function public.sf_set_feature_switch(jsonb) to authenticated;
grant execute on function public.sf_pull_feature_switches(bigint, integer) to authenticated;

-- orphaned switch changes can be approved like other entries (SYNC-22)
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
