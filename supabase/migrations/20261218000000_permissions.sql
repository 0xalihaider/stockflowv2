-- Full PRD permission table (Part 12 §9.2, PERM-02, PERM-12): every sub-menu, the special flags and the
-- "(setting)" cells (seeded Off; the Owner switches them on, OQ-04, OQ-05).
-- Seed rows come from `tools/gen_permission_sql.py --seed`; supabase/tests/permissions_test.sql re-checks them.

create table public.permission_item (
    sub_menu  text primary key
);
insert into public.permission_item (sub_menu) values
    ('dashboard'),
    ('dashboard.money_cards'),
    ('operations.bora_entry'),
    ('operations.sizing_input'),
    ('operations.sizing_output'),
    ('operations.beam_loading'),
    ('operations.daily_production'),
    ('operations.doffing'),
    ('operations.loom_status'),
    ('operations.job_work_orders'),
    ('inventory.stock_summary'),
    ('inventory.yarn_stock'),
    ('inventory.beam_stock'),
    ('inventory.grey_cloth_stock'),
    ('inventory.movement_history'),
    ('inventory.stock_adjustment'),
    ('inventory.waste'),
    ('sales.invoice'),
    ('sales.return'),
    ('sales.job_work_delivery'),
    ('finance.payables'),
    ('finance.receivables'),
    ('finance.party_ledger'),
    ('finance.make_payment'),
    ('finance.receive_payment'),
    ('finance.cheque_register'),
    ('finance.cash_bank_book'),
    ('finance.daily_expenses'),
    ('finance.staff_salaries'),
    ('finance.weaver_wages'),
    ('finance.advances'),
    ('finance.cost_sheet'),
    ('finance.manual_ledger'),
    ('gate.inward'),
    ('gate.outward'),
    ('gate.register'),
    ('masters.parties'),
    ('masters.qualities'),
    ('masters.looms'),
    ('masters.credit_limits'),
    ('masters.employees'),
    ('masters.expense_heads'),
    ('masters.accounts'),
    ('reports.production'),
    ('reports.stock'),
    ('reports.wastage'),
    ('reports.finance'),
    ('reports.cost_profit'),
    ('admin.users'),
    ('admin.roles'),
    ('admin.settings'),
    ('admin.audit_log');

alter table public.role_permission add column is_setting boolean not null default false;
delete from public.role_permission;          -- only the starter's four 'parties' rows
insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel, is_setting) values
    ('owner', 'dashboard', true, false, false, false, false),
    ('owner', 'dashboard.money_cards', true, false, false, false, false),
    ('owner', 'operations.bora_entry', true, true, true, true, false),
    ('owner', 'operations.sizing_input', true, true, true, true, false),
    ('owner', 'operations.sizing_output', true, true, true, true, false),
    ('owner', 'operations.beam_loading', true, true, true, true, false),
    ('owner', 'operations.daily_production', true, true, true, true, false),
    ('owner', 'operations.doffing', true, true, true, true, false),
    ('owner', 'operations.loom_status', true, true, true, true, false),
    ('owner', 'operations.job_work_orders', true, true, true, true, false),
    ('owner', 'inventory.stock_summary', true, false, false, false, false),
    ('owner', 'inventory.yarn_stock', true, false, false, false, false),
    ('owner', 'inventory.beam_stock', true, false, false, false, false),
    ('owner', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('owner', 'inventory.movement_history', true, false, false, false, false),
    ('owner', 'inventory.stock_adjustment', true, true, true, true, false),
    ('owner', 'inventory.waste', true, true, true, true, false),
    ('owner', 'sales.invoice', true, true, true, true, false),
    ('owner', 'sales.return', true, true, true, true, false),
    ('owner', 'sales.job_work_delivery', true, true, true, true, false),
    ('owner', 'finance.payables', true, false, false, false, false),
    ('owner', 'finance.receivables', true, false, false, false, false),
    ('owner', 'finance.party_ledger', true, false, false, false, false),
    ('owner', 'finance.make_payment', true, true, true, true, false),
    ('owner', 'finance.receive_payment', true, true, true, true, false),
    ('owner', 'finance.cheque_register', true, true, true, false, false),
    ('owner', 'finance.cash_bank_book', true, false, false, false, false),
    ('owner', 'finance.daily_expenses', true, true, true, true, false),
    ('owner', 'finance.staff_salaries', true, true, true, true, false),
    ('owner', 'finance.weaver_wages', true, true, true, true, false),
    ('owner', 'finance.advances', true, true, true, true, false),
    ('owner', 'finance.cost_sheet', true, false, false, false, false),
    ('owner', 'finance.manual_ledger', true, true, true, true, false),
    ('owner', 'gate.inward', true, true, true, true, false),
    ('owner', 'gate.outward', true, true, true, true, false),
    ('owner', 'gate.register', true, true, true, true, false),
    ('owner', 'masters.parties', true, true, true, false, false),
    ('owner', 'masters.qualities', true, true, true, false, false),
    ('owner', 'masters.looms', true, true, true, false, false),
    ('owner', 'masters.credit_limits', false, false, true, false, false),
    ('owner', 'masters.employees', true, true, true, false, false),
    ('owner', 'masters.expense_heads', true, true, true, false, false),
    ('owner', 'masters.accounts', true, true, true, false, false),
    ('owner', 'reports.production', true, false, false, false, false),
    ('owner', 'reports.stock', true, false, false, false, false),
    ('owner', 'reports.wastage', true, false, false, false, false),
    ('owner', 'reports.finance', true, false, false, false, false),
    ('owner', 'reports.cost_profit', true, false, false, false, false),
    ('owner', 'admin.users', true, true, true, false, false),
    ('owner', 'admin.roles', true, true, true, false, false),
    ('owner', 'admin.settings', true, true, true, false, false),
    ('owner', 'admin.audit_log', true, false, false, false, false),
    ('manager', 'dashboard', true, false, false, false, false),
    ('manager', 'dashboard.money_cards', true, false, false, false, false),
    ('manager', 'operations.bora_entry', true, true, false, false, false),
    ('manager', 'operations.sizing_input', true, true, false, false, false),
    ('manager', 'operations.sizing_output', true, true, false, false, false),
    ('manager', 'operations.beam_loading', true, true, false, false, false),
    ('manager', 'operations.daily_production', true, true, false, false, false),
    ('manager', 'operations.doffing', true, true, false, false, false),
    ('manager', 'operations.loom_status', true, true, false, false, false),
    ('manager', 'operations.job_work_orders', true, true, false, false, false),
    ('manager', 'inventory.stock_summary', true, false, false, false, false),
    ('manager', 'inventory.yarn_stock', true, false, false, false, false),
    ('manager', 'inventory.beam_stock', true, false, false, false, false),
    ('manager', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('manager', 'inventory.movement_history', true, false, false, false, false),
    ('manager', 'inventory.stock_adjustment', false, false, false, false, false),
    ('manager', 'inventory.waste', true, true, false, false, false),
    ('manager', 'sales.invoice', true, true, false, false, false),
    ('manager', 'sales.return', true, true, false, false, false),
    ('manager', 'sales.job_work_delivery', true, true, false, false, false),
    ('manager', 'finance.payables', false, false, false, false, true),
    ('manager', 'finance.receivables', false, false, false, false, true),
    ('manager', 'finance.party_ledger', false, false, false, false, true),
    ('manager', 'finance.make_payment', false, false, false, false, true),
    ('manager', 'finance.receive_payment', false, false, false, false, true),
    ('manager', 'finance.cheque_register', true, false, false, false, false),
    ('manager', 'finance.cash_bank_book', false, false, false, false, false),
    ('manager', 'finance.daily_expenses', true, true, false, false, false),
    ('manager', 'finance.staff_salaries', false, false, false, false, false),
    ('manager', 'finance.weaver_wages', false, false, false, false, false),
    ('manager', 'finance.advances', false, false, false, false, false),
    ('manager', 'finance.cost_sheet', false, false, false, false, false),
    ('manager', 'finance.manual_ledger', false, false, false, false, false),
    ('manager', 'gate.inward', true, true, false, false, false),
    ('manager', 'gate.outward', true, true, false, false, false),
    ('manager', 'gate.register', true, true, false, false, false),
    ('manager', 'masters.parties', true, true, false, false, false),
    ('manager', 'masters.qualities', true, true, false, false, false),
    ('manager', 'masters.looms', true, true, false, false, false),
    ('manager', 'masters.credit_limits', false, false, false, false, false),
    ('manager', 'masters.employees', true, false, false, false, false),
    ('manager', 'masters.expense_heads', false, false, false, false, false),
    ('manager', 'masters.accounts', false, false, false, false, false),
    ('manager', 'reports.production', true, false, false, false, false),
    ('manager', 'reports.stock', true, false, false, false, false),
    ('manager', 'reports.wastage', true, false, false, false, false),
    ('manager', 'reports.finance', false, false, false, false, true),
    ('manager', 'reports.cost_profit', false, false, false, false, false),
    ('manager', 'admin.users', false, false, false, false, false),
    ('manager', 'admin.roles', false, false, false, false, false),
    ('manager', 'admin.settings', false, false, false, false, false),
    ('manager', 'admin.audit_log', false, false, false, false, false),
    ('accountant', 'dashboard', true, false, false, false, false),
    ('accountant', 'dashboard.money_cards', true, false, false, false, false),
    ('accountant', 'operations.bora_entry', true, false, false, false, false),
    ('accountant', 'operations.sizing_input', true, false, false, false, false),
    ('accountant', 'operations.sizing_output', true, false, false, false, false),
    ('accountant', 'operations.beam_loading', true, false, false, false, false),
    ('accountant', 'operations.daily_production', true, false, false, false, false),
    ('accountant', 'operations.doffing', true, false, false, false, false),
    ('accountant', 'operations.loom_status', true, false, false, false, false),
    ('accountant', 'operations.job_work_orders', true, false, false, false, false),
    ('accountant', 'inventory.stock_summary', true, false, false, false, false),
    ('accountant', 'inventory.yarn_stock', true, false, false, false, false),
    ('accountant', 'inventory.beam_stock', true, false, false, false, false),
    ('accountant', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('accountant', 'inventory.movement_history', true, false, false, false, false),
    ('accountant', 'inventory.stock_adjustment', true, false, false, false, false),
    ('accountant', 'inventory.waste', true, true, true, false, false),
    ('accountant', 'sales.invoice', true, false, false, false, false),
    ('accountant', 'sales.return', true, false, false, false, false),
    ('accountant', 'sales.job_work_delivery', true, false, false, false, false),
    ('accountant', 'finance.payables', true, false, false, false, false),
    ('accountant', 'finance.receivables', true, false, false, false, false),
    ('accountant', 'finance.party_ledger', true, false, false, false, false),
    ('accountant', 'finance.make_payment', true, true, true, false, false),
    ('accountant', 'finance.receive_payment', true, true, true, false, false),
    ('accountant', 'finance.cheque_register', true, true, true, false, false),
    ('accountant', 'finance.cash_bank_book', true, false, false, false, false),
    ('accountant', 'finance.daily_expenses', true, true, true, false, false),
    ('accountant', 'finance.staff_salaries', true, true, true, false, false),
    ('accountant', 'finance.weaver_wages', true, true, true, false, false),
    ('accountant', 'finance.advances', true, true, true, false, false),
    ('accountant', 'finance.cost_sheet', true, false, false, false, false),
    ('accountant', 'finance.manual_ledger', true, true, false, false, false),
    ('accountant', 'gate.inward', true, false, false, false, false),
    ('accountant', 'gate.outward', true, false, false, false, false),
    ('accountant', 'gate.register', true, false, false, false, false),
    ('accountant', 'masters.parties', true, false, false, false, false),
    ('accountant', 'masters.qualities', true, false, false, false, false),
    ('accountant', 'masters.looms', true, false, false, false, false),
    ('accountant', 'masters.credit_limits', false, false, false, false, false),
    ('accountant', 'masters.employees', true, true, true, false, false),
    ('accountant', 'masters.expense_heads', true, true, true, false, false),
    ('accountant', 'masters.accounts', true, true, true, false, false),
    ('accountant', 'reports.production', true, false, false, false, false),
    ('accountant', 'reports.stock', true, false, false, false, false),
    ('accountant', 'reports.wastage', true, false, false, false, false),
    ('accountant', 'reports.finance', true, false, false, false, false),
    ('accountant', 'reports.cost_profit', true, false, false, false, false),
    ('accountant', 'admin.users', false, false, false, false, false),
    ('accountant', 'admin.roles', false, false, false, false, false),
    ('accountant', 'admin.settings', false, false, false, false, false),
    ('accountant', 'admin.audit_log', true, false, false, false, false),
    ('viewer', 'dashboard', true, false, false, false, false),
    ('viewer', 'dashboard.money_cards', false, false, false, false, true),
    ('viewer', 'operations.bora_entry', true, false, false, false, false),
    ('viewer', 'operations.sizing_input', true, false, false, false, false),
    ('viewer', 'operations.sizing_output', true, false, false, false, false),
    ('viewer', 'operations.beam_loading', true, false, false, false, false),
    ('viewer', 'operations.daily_production', true, false, false, false, false),
    ('viewer', 'operations.doffing', true, false, false, false, false),
    ('viewer', 'operations.loom_status', true, false, false, false, false),
    ('viewer', 'operations.job_work_orders', true, false, false, false, false),
    ('viewer', 'inventory.stock_summary', true, false, false, false, false),
    ('viewer', 'inventory.yarn_stock', true, false, false, false, false),
    ('viewer', 'inventory.beam_stock', true, false, false, false, false),
    ('viewer', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('viewer', 'inventory.movement_history', true, false, false, false, false),
    ('viewer', 'inventory.stock_adjustment', false, false, false, false, false),
    ('viewer', 'inventory.waste', true, false, false, false, false),
    ('viewer', 'sales.invoice', true, false, false, false, false),
    ('viewer', 'sales.return', true, false, false, false, false),
    ('viewer', 'sales.job_work_delivery', true, false, false, false, false),
    ('viewer', 'finance.payables', false, false, false, false, true),
    ('viewer', 'finance.receivables', false, false, false, false, true),
    ('viewer', 'finance.party_ledger', false, false, false, false, true),
    ('viewer', 'finance.make_payment', false, false, false, false, false),
    ('viewer', 'finance.receive_payment', false, false, false, false, false),
    ('viewer', 'finance.cheque_register', true, false, false, false, false),
    ('viewer', 'finance.cash_bank_book', false, false, false, false, false),
    ('viewer', 'finance.daily_expenses', true, false, false, false, false),
    ('viewer', 'finance.staff_salaries', false, false, false, false, false),
    ('viewer', 'finance.weaver_wages', false, false, false, false, false),
    ('viewer', 'finance.advances', false, false, false, false, false),
    ('viewer', 'finance.cost_sheet', false, false, false, false, false),
    ('viewer', 'finance.manual_ledger', false, false, false, false, false),
    ('viewer', 'gate.inward', true, false, false, false, false),
    ('viewer', 'gate.outward', true, false, false, false, false),
    ('viewer', 'gate.register', true, false, false, false, false),
    ('viewer', 'masters.parties', true, false, false, false, false),
    ('viewer', 'masters.qualities', true, false, false, false, false),
    ('viewer', 'masters.looms', true, false, false, false, false),
    ('viewer', 'masters.credit_limits', false, false, false, false, false),
    ('viewer', 'masters.employees', false, false, false, false, false),
    ('viewer', 'masters.expense_heads', false, false, false, false, false),
    ('viewer', 'masters.accounts', false, false, false, false, false),
    ('viewer', 'reports.production', true, false, false, false, false),
    ('viewer', 'reports.stock', true, false, false, false, false),
    ('viewer', 'reports.wastage', true, false, false, false, false),
    ('viewer', 'reports.finance', false, false, false, false, true),
    ('viewer', 'reports.cost_profit', false, false, false, false, false),
    ('viewer', 'admin.users', false, false, false, false, false),
    ('viewer', 'admin.roles', false, false, false, false, false),
    ('viewer', 'admin.settings', false, false, false, false, false),
    ('viewer', 'admin.audit_log', false, false, false, false, false);
alter table public.role_permission
    add constraint role_permission_item_fk foreign key (sub_menu) references public.permission_item (sub_menu);

create table public.role_flag (
    role                   text primary key,
    override_credit_limit  boolean not null default false,
    view_costs_profit      boolean not null default false,
    view_salaries          boolean not null default false,
    approve_large_expense  boolean not null default false,
    lock_month             boolean not null default false
);
insert into public.role_flag (role, override_credit_limit, view_costs_profit, view_salaries,
                              approve_large_expense, lock_month) values
    ('owner', true, true, true, true, true),
    ('manager', false, false, false, false, false),
    ('accountant', false, true, true, false, false),
    ('viewer', false, false, false, false, false);

create function private.has_flag(p_flag text) returns boolean
language sql stable security definer set search_path = '' as $$
    select coalesce((
        select case p_flag when 'override_credit_limit' then f.override_credit_limit
                           when 'view_costs_profit' then f.view_costs_profit
                           when 'view_salaries' then f.view_salaries
                           when 'approve_large_expense' then f.approve_large_expense
                           when 'lock_month' then f.lock_month else false end
        from public.role_flag f where f.role = private.current_app_role()), false)
$$;
revoke all on function private.has_flag(text) from public, anon;
grant execute on function private.has_flag(text) to authenticated;

alter table public.permission_item enable row level security;
alter table public.role_flag enable row level security;
create policy permission_item_read on public.permission_item for select to authenticated using (true);
create policy role_flag_read on public.role_flag for select to authenticated using (true);

-- no client role writes any table directly (PERM-E2); RLS already refuses, the grants say so too
revoke all on public.permission_item, public.role_permission, public.role_flag, public.app_user,
              public.party, public.applied_doc, public.audit_log from anon, authenticated;
grant select on public.permission_item, public.role_permission, public.role_flag, public.app_user,
                public.party to authenticated;

-- Parties now uses the PRD sub-menu keys
alter policy party_read on public.party using ((select private.has_perm('masters.parties', 'view')));

create or replace function public.sf_upsert_party(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid      uuid := (select auth.uid());
    v_doc      uuid := (payload ->> 'client_doc_id')::uuid;
    v_id       uuid := (payload ->> 'id')::uuid;
    v_base     integer := coalesce((payload ->> 'base_version')::integer, 0);
    v_limit    numeric := coalesce((payload ->> 'credit_limit')::numeric, 0);
    v_roles    text[] := case when jsonb_typeof(payload -> 'roles') = 'array'
                             then array(select jsonb_array_elements_text(payload -> 'roles')) else '{}' end;
    v_role     text := private.current_app_role();
    v_existing public.party;
    v_result   jsonb;
    v_claimed  uuid;
begin
    if v_uid is null or v_role is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_id is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and id are required');
    end if;

    -- claim the idempotency key; a concurrent duplicate waits here, then sees the stored result
    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_upsert_party', v_uid)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
          into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;

    select * into v_existing from public.party where id = v_id for update;

    if v_existing.id is null then
        if v_base <> 0 then
            v_result := jsonb_build_object('status', 'conflict', 'reason', 'party does not exist on server');
        elsif not private.has_perm('masters.parties', 'add') then
            v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: role may not add parties');
        elsif v_limit <> 0 and not private.has_perm('masters.credit_limits', 'edit') then
            v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner sets credit limits');
        else
            insert into public.party (id, party_name, party_type, roles, phone, city, credit_limit, created_by)
            values (v_id, btrim(payload ->> 'party_name'), payload ->> 'party_type', v_roles,
                    payload ->> 'phone', payload ->> 'city', v_limit, v_uid)
            returning * into v_existing;
            v_result := jsonb_build_object('status', 'applied', 'version', v_existing.version,
                                           'party_code', v_existing.party_code);
        end if;
    elsif not private.has_perm('masters.parties', 'edit') then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: role may not edit parties');
    elsif v_existing.version <> v_base then
        v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                       'version', v_existing.version);
    elsif v_limit <> v_existing.credit_limit and not private.has_perm('masters.credit_limits', 'edit') then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'PERM: only the Owner edits credit limits');
    else
        update public.party set party_name = btrim(payload ->> 'party_name'), party_type = payload ->> 'party_type',
               roles = v_roles, phone = payload ->> 'phone', city = payload ->> 'city', credit_limit = v_limit,
               version = version + 1, change_id = nextval('public.change_seq'), updated_at = now()
         where id = v_id
        returning * into v_existing;
        v_result := jsonb_build_object('status', 'applied', 'version', v_existing.version,
                                       'party_code', v_existing.party_code);
    end if;

    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values (v_uid, 'upsert_' || (v_result ->> 'status'), 'party', v_id::text, payload);
    return v_result;
exception
    when check_violation or not_null_violation or invalid_text_representation then
        -- business validation failed: record the rejection under the same key so replays get the same answer
        v_result := jsonb_build_object('status', 'rejected', 'reason', sqlerrm);
        insert into public.applied_doc (client_doc_id, rpc, user_id, result)
        values (v_doc, 'sf_upsert_party', v_uid, v_result)
        on conflict (client_doc_id) do update set result = excluded.result;
        return v_result;
end;
$$;

