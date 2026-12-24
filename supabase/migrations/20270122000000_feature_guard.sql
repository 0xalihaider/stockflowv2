-- PF-02 (PRD Part 4 §4.3; BR-17, SYNC-28, PERM-02, EQ-13): the server side of the Feature Control guard.
-- The same lists as domain/features.py (DOC_SWITCHES) and services/feature_service.py (OFF_CHECKS).

-- document type -> switch; guard another type with one more line in a new migration
create function private.doc_feature(p_type text) returns text
language sql immutable set search_path = '' as $$
    select case p_type
        when 'production' then 'daily_production'
    end
$$;
revoke all on function private.doc_feature(text) from public, anon;

-- A new entry or a new version of a switched-off feature is refused, also when it was saved offline before the
-- switch (EQ-13): sf_save_document answers 'rejected' and the PC keeps it in Sync Conflicts. A cancel only
-- updates the row, so a saved entry can always be undone.
create function private.check_doc_feature() returns trigger
language plpgsql security definer set search_path = '' as $$
declare
    v_key text := private.doc_feature(new.doc_type);
begin
    if v_key is not null and not private.feature_on(v_key) then
        raise exception 'FEATURE: % is switched off in Feature Control', v_key;
    end if;
    return new;
end $$;
revoke all on function private.check_doc_feature() from public, anon, authenticated;
create trigger document_feature_on before insert on public.document
    for each row execute function private.check_doc_feature();

-- the open records that stop a switch-off (PRD Part 4 §4.3); null = none
create function private.off_blockers(p_key text) returns text
language sql stable security definer set search_path = '' as $$
    select string_agg(distinct x.label, ', ' order by x.label) from (
        select min(m.source_no) as label from public.stock_movement m
         where (p_key = 'processing' and m.place in ('at_processor', 'printed', 'packed'))
            or (p_key = 'job_work' and m.owner = 'client')
            or (p_key = 'multi_unit_packed' and m.place = 'packed')
         group by m.place, m.lot_id, m.beam_id, m.than_id, m.printed_lot_id, m.packed_lot_id, m.fent_lot_id,
                  m.waste_source, m.issue_id, m.sale_id, m.owner, m.owner_party_id, m.unit
        having sum(m.quantity) > 0
        union all
        select e.name || ' ' || e.employee_code from public.employee e
          join public.worker_balance w on w.employee_id = e.id
         where p_key = 'contract_pay' and e.pay_type <> 'Monthly salary' and w.balance <> 0
    ) x
$$;
revoke all on function private.off_blockers(text) from public, anon, authenticated;

create or replace function public.sf_set_feature_switch(payload jsonb) returns jsonb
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
    v_open     text;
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

    -- the posting lock first, as sf_save_document takes it: no entry can slip in between the off-check and the change
    perform pg_advisory_xact_lock(hashtext('stockflow.posting'));
    -- every row, in one order: a parent going off and its child coming on cannot pass each other
    perform 1 from public.feature_switch order by key for update;
    select * into v_row from public.feature_switch where key = v_key;
    if jsonb_typeof(payload -> 'enabled') = 'boolean' then
        v_on := (payload ->> 'enabled')::boolean;
    end if;
    if not v_on then  -- CC-67: the switch and the children that would go off with it
        select string_agg(private.off_blockers(f.key), ', ') into v_open
          from public.feature_switch f where f.enabled and (f.key = v_key or f.parent = v_key);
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
    elsif v_open is not null then
        v_result := jsonb_build_object('status', 'rejected',
                                       'reason', 'cannot switch off while records are open: ' || v_open);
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
