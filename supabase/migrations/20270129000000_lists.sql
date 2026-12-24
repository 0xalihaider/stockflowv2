-- MS-06 (BR-88, PRD Part 12 §8.7): the Lists master. Saved entries hold an item's `code`; a rename changes only
-- `name`. Items are deactivated, never deleted (BR-07). Written through private.upsert_master, like every master.
create table public.list_item (
    id              uuid primary key,
    kind            text not null check (kind in ('shift', 'stop_reason', 'grade', 'yarn_type', 'unit', 'waste_type',
                                                  'job')),
    code            text not null check (length(btrim(code)) > 0),
    name            text not null check (length(btrim(name)) > 0),
    hours           numeric check (hours > 0 and hours <= 24),
    sale_rate_pct   numeric check (sale_rate_pct >= 0 and sale_rate_pct < 'Infinity'),
    disposal_action text check (disposal_action in ('Sell', 'Reuse', 'Give away', 'Write off', 'Return to client')),
    sort_no         integer not null default 1000,
    active          boolean not null default true,
    version         integer not null default 1,
    change_id       bigint not null default nextval('public.change_seq'),
    created_by      uuid,
    created_at      timestamptz not null default now(),
    updated_at      timestamptz not null default now(),
    constraint list_item_shift_hours check ((kind = 'shift') = (hours is not null)),
    constraint list_item_grade_pct check (kind = 'grade' or sale_rate_pct is null),
    constraint list_item_waste_action check (kind = 'waste_type' or disposal_action is null)
);
create unique index list_item_name_unique on public.list_item (kind, lower(name));
create unique index list_item_code_unique on public.list_item (kind, lower(code));
create index list_item_change_id_idx on public.list_item (change_id);
create trigger list_item_change_id before insert or update on public.list_item
    for each row execute function private.stamp_change_id();
alter table public.list_item enable row level security;
revoke all on public.list_item from anon, authenticated;
grant select on public.list_item to authenticated;
-- every screen has dropdowns from these lists; only sf_upsert_list_item writes (masters.lists)
create policy list_item_read on public.list_item for select to authenticated
    using ((select private.current_app_role()) is not null);

insert into public.list_item (id, kind, code, name, sale_rate_pct, sort_no) values
    ('5f000002-0000-4000-8000-000000000001', 'stop_reason', 'Warp break', 'Warp break', null, 1),
    ('5f000002-0000-4000-8000-000000000002', 'stop_reason', 'Weft break', 'Weft break', null, 2),
    ('5f000002-0000-4000-8000-000000000003', 'stop_reason', 'Beam change', 'Beam change', null, 3),
    ('5f000002-0000-4000-8000-000000000004', 'stop_reason', 'Power cut', 'Power cut', null, 4),
    ('5f000002-0000-4000-8000-000000000005', 'stop_reason', 'No weaver', 'No weaver', null, 5),
    ('5f000002-0000-4000-8000-000000000006', 'stop_reason', 'Mechanical', 'Mechanical', null, 6),
    ('5f000002-0000-4000-8000-000000000007', 'stop_reason', 'Air pressure', 'Air pressure', null, 7),
    ('5f000002-0000-4000-8000-000000000008', 'stop_reason', 'Other', 'Other', null, 8),
    ('5f000003-0000-4000-8000-000000000001', 'grade', 'A', 'A', '100', 1),
    ('5f000003-0000-4000-8000-000000000002', 'grade', 'B', 'B', null, 2),
    ('5f000003-0000-4000-8000-000000000003', 'grade', 'Rag', 'Rag', null, 3),
    ('5f000003-0000-4000-8000-000000000004', 'grade', 'Fent', 'Fent', null, 4),
    ('5f000004-0000-4000-8000-000000000001', 'yarn_type', 'Cotton', 'Cotton', null, 1),
    ('5f000004-0000-4000-8000-000000000002', 'yarn_type', 'PC', 'PC', null, 2),
    ('5f000004-0000-4000-8000-000000000003', 'yarn_type', 'Polyester', 'Polyester', null, 3),
    ('5f000004-0000-4000-8000-000000000004', 'yarn_type', 'Other', 'Other', null, 4),
    ('5f000005-0000-4000-8000-000000000001', 'unit', 'lbs', 'lbs', null, 1),
    ('5f000005-0000-4000-8000-000000000002', 'unit', 'kg', 'kg', null, 2),
    ('5f000005-0000-4000-8000-000000000003', 'unit', 'bags', 'bags', null, 3),
    ('5f000005-0000-4000-8000-000000000004', 'unit', 'm', 'm', null, 4),
    ('5f000005-0000-4000-8000-000000000005', 'unit', 'pcs', 'pcs', null, 5),
    ('5f000005-0000-4000-8000-000000000006', 'unit', 'pack', 'pack', null, 6),
    ('5f000005-0000-4000-8000-000000000007', 'unit', 'carton', 'carton', null, 7),
    ('5f000005-0000-4000-8000-000000000008', 'unit', 'bale', 'bale', null, 8),
    ('5f000006-0000-4000-8000-000000000001', 'waste_type', 'sizing', 'Sizing waste', null, 1),
    ('5f000006-0000-4000-8000-000000000002', 'waste_type', 'bana', 'Bana waste', null, 2),
    ('5f000006-0000-4000-8000-000000000003', 'waste_type', 'beam_ends', 'Beam-end yarn', null, 3),
    ('5f000006-0000-4000-8000-000000000004', 'waste_type', 'loom_sweep', 'Loom sweep (jhoot)', null, 4),
    ('5f000006-0000-4000-8000-000000000005', 'waste_type', 'processing_loss', 'Processing loss (non-physical)', null, 5),
    ('5f000006-0000-4000-8000-000000000006', 'waste_type', 'cloth_cut', 'Cloth cut / rag', null, 6),
    ('5f000007-0000-4000-8000-000000000001', 'job', 'Weaver', 'Weaver', null, 1),
    ('5f000007-0000-4000-8000-000000000002', 'job', 'Fitter', 'Fitter', null, 2),
    ('5f000007-0000-4000-8000-000000000003', 'job', 'Supervisor', 'Supervisor', null, 3),
    ('5f000007-0000-4000-8000-000000000004', 'job', 'Guard', 'Guard', null, 4),
    ('5f000007-0000-4000-8000-000000000005', 'job', 'Store Keeper', 'Store Keeper', null, 5),
    ('5f000007-0000-4000-8000-000000000006', 'job', 'Manager', 'Manager', null, 6),
    ('5f000007-0000-4000-8000-000000000007', 'job', 'Accountant', 'Accountant', null, 7),
    ('5f000007-0000-4000-8000-000000000008', 'job', 'Helper', 'Helper', null, 8),
    ('5f000007-0000-4000-8000-000000000009', 'job', 'Other', 'Other', null, 9);

-- shifts come from the saved setting (BR-14)
insert into public.list_item (id, kind, code, name, hours, sort_no)
select ('5f000001-0000-4000-8000-' || lpad(j.n::text, 12, '0'))::uuid, 'shift', j.shift ->> 'name',
       j.shift ->> 'name', (j.shift ->> 'hours')::numeric, j.n
from public.app_setting s, jsonb_array_elements(s.value) with ordinality j(shift, n)
where s.key = 'shifts'
on conflict do nothing;
insert into public.list_item (id, kind, code, name, hours, sort_no)
select ('5f000001-0000-4000-8000-' || lpad(v.n::text, 12, '0'))::uuid, 'shift', v.name, v.name, 12, v.n
from (values (1, 'Morning'), (2, 'Night')) v(n, name)
where not exists (select 1 from public.list_item where kind = 'shift');

-- kind and code are fixed; a name may not take another item's name or code
create function private.list_item_before(payload jsonb, old jsonb) returns text
language plpgsql security definer set search_path = '' as $$
declare
    v_row jsonb := coalesce(old, '{}') || payload;
begin
    if old is null and payload ->> 'code' is distinct from payload ->> 'name' then
        return 'the code of a new list item is its name';
    end if;
    if old is not null and ((v_row ->> 'code') <> (old ->> 'code') or (v_row ->> 'kind') <> (old ->> 'kind')) then
        return 'the code and list of a saved item cannot change';
    end if;
    if exists (select 1 from public.list_item i
               where i.kind = v_row ->> 'kind' and i.id <> (payload ->> 'id')::uuid
                 and lower(v_row ->> 'name') in (lower(i.name), lower(i.code))) then
        return v_row ->> 'name' || ' already exists';
    end if;
    return null;
end $$;

create function public.sf_upsert_list_item(payload jsonb) returns jsonb
language sql security definer set search_path = '' as $$
    select private.upsert_master('list_item', 'masters.lists', array['kind', 'code', 'name', 'hours', 'sale_rate_pct',
        'disposal_action', 'active'], null, 'list_item_before', null, payload)
$$;

create function public.sf_pull_list_items(since bigint, max_rows integer default 500) returns setof jsonb
language sql stable security invoker set search_path = '' as $$
    select to_jsonb(t) || jsonb_build_object('hours', t.hours::text, 'sale_rate_pct', t.sale_rate_pct::text)
    from public.list_item t where t.change_id > since order by t.change_id limit least(max_rows, 2000)
$$;

revoke all on function private.list_item_before(jsonb, jsonb) from public, anon, authenticated;
revoke all on function public.sf_upsert_list_item(jsonb), public.sf_pull_list_items(bigint, integer) from public, anon;
grant execute on function public.sf_upsert_list_item(jsonb), public.sf_pull_list_items(bigint, integer)
    to authenticated;

-- orphaned entries can be approved like the others (SYNC-22)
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
