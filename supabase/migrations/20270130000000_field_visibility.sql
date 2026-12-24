-- PF-04 (PRD Part 4 §4.2, Part 14 §10.3; ADR-0004 §2): Field Visibility. field_def is the server copy of
-- domain/fields.py (a test keeps them identical); field_rule holds the rule of a role or the exception of one user.
-- Every active user reads them; only the Owner (flag manage_fields) changes rules. PF-06 enforces them on data.

create table public.field_def (
    key         text primary key,
    required    boolean not null,
    has_default boolean not null,
    flag        text,          -- hidden by default without this permission flag
    system      boolean not null
);
insert into public.field_def (key, required, has_default, flag, system) values
    ('bora_entry.doc_no', false, false, null, true),
    ('bora_entry.date', false, false, null, true),
    ('bora_entry.status', false, false, null, true),
    ('bora_entry.created_by', false, false, null, true),
    ('bora_entry.party_id', true, false, null, false),
    ('bora_entry.owner', true, true, null, false),
    ('bora_entry.order_id', false, false, null, false),
    ('bora_entry.invoice_no', false, false, null, false),
    ('bora_entry.vehicle_no', false, false, null, false),
    ('bora_entry.driver_name', false, false, null, false),
    ('bora_entry.driver_phone', false, false, null, false),
    ('bora_entry.credit_days', true, true, null, false),
    ('bora_entry.paid_now', true, true, null, false),
    ('bora_entry.paid_from', false, false, null, false),
    ('bora_entry.claim_supplier', false, false, null, false),
    ('bora_entry.notes', false, false, null, false),
    ('bora_entry.total_bags', false, false, null, false),
    ('bora_entry.total_lbs', false, false, null, false),
    ('bora_entry.short_excess_lbs', false, false, null, false),
    ('bora_entry.bill_total', false, false, null, false),
    ('bora_entry.claim_amount', false, false, null, false),
    ('bora_entry.debit_note_no', false, false, null, false),
    ('bora_entry.due_date', false, false, null, false),
    ('bora_entry.gatepass_no', false, false, null, false),
    ('bora_entry.yarn_type', true, false, null, false),
    ('bora_entry.count', true, false, null, false),
    ('bora_entry.use', true, false, null, false),
    ('bora_entry.lot_no', true, true, null, false),
    ('bora_entry.bags', true, false, null, false),
    ('bora_entry.lbs_per_bag', true, true, null, false),
    ('bora_entry.bill_lbs', false, false, null, false),
    ('bora_entry.weighed_lbs', false, false, null, false),
    ('bora_entry.rate_per_10', true, false, null, false),
    ('bora_entry.rate_per_lb', false, false, null, false),
    ('bora_entry.cost_per_lb', false, false, null, false),
    ('bora_entry.amount', false, false, null, false),
    ('sizing_input.doc_no', false, false, null, true),
    ('sizing_input.date', false, false, null, true),
    ('sizing_input.status', false, false, null, true),
    ('sizing_input.created_by', false, false, null, true),
    ('sizing_input.party_id', true, false, null, false),
    ('sizing_input.quality_id', true, false, null, false),
    ('sizing_input.ends', true, true, null, false),
    ('sizing_input.beam_length', true, false, null, false),
    ('sizing_input.beams', true, false, null, false),
    ('sizing_input.rate', true, true, null, false),
    ('sizing_input.rate_basis', true, true, null, false),
    ('sizing_input.order_id', false, false, null, false),
    ('sizing_input.vehicle_no', false, false, null, false),
    ('sizing_input.driver_name', false, false, null, false),
    ('sizing_input.count', false, false, null, false),
    ('sizing_input.yarn_type', false, false, null, false),
    ('sizing_input.owner', false, false, null, false),
    ('sizing_input.bags', false, false, null, false),
    ('sizing_input.weight', true, true, null, false),
    ('sizing_input.yarn_needed', false, false, null, false),
    ('sizing_input.spare', false, false, null, false),
    ('sizing_input.expected_cloth', false, false, null, false),
    ('sizing_input.expected_bill', false, false, null, false),
    ('sizing_input.gatepass_no', false, false, null, false),
    ('sizing_input.lot_id', true, false, null, false),
    ('sizing_output.doc_no', false, false, null, true),
    ('sizing_output.date', false, false, null, true),
    ('sizing_output.status', false, false, null, true),
    ('sizing_output.created_by', false, false, null, true),
    ('sizing_output.input_id', true, false, null, false),
    ('sizing_output.returned', true, true, null, false),
    ('sizing_output.close', false, false, null, false),
    ('sizing_output.claim_unreturned', false, false, null, false),
    ('sizing_output.claim_amount', false, false, null, false),
    ('sizing_output.claim_expected', false, false, null, false),
    ('sizing_output.bill', false, false, null, false),
    ('sizing_output.due_date', false, false, null, false),
    ('sizing_output.vehicle_no', false, false, null, false),
    ('sizing_output.wastage', false, false, null, false),
    ('sizing_output.wastage_pct', false, false, null, false),
    ('sizing_output.expected_bill', false, false, null, false),
    ('sizing_output.debit_note_no', false, false, null, false),
    ('sizing_output.gatepass_no', false, false, null, false),
    ('sizing_output.beam_no', true, false, null, false),
    ('sizing_output.ends', true, true, null, false),
    ('sizing_output.length', true, false, null, false),
    ('sizing_output.weight', false, false, null, false),
    ('sizing_output.yarn_lbs', false, false, null, false),
    ('sizing_output.pickup_pct', false, false, null, false),
    ('client_beams.doc_no', false, false, null, true),
    ('client_beams.date', false, false, null, true),
    ('client_beams.status', false, false, null, true),
    ('client_beams.created_by', false, false, null, true),
    ('client_beams.party_id', true, false, null, false),
    ('client_beams.quality_id', true, false, null, false),
    ('client_beams.order_id', false, false, null, false),
    ('client_beams.vehicle_no', false, false, null, false),
    ('client_beams.gatepass_no', false, false, null, false),
    ('client_beams.beam_no', true, false, null, false),
    ('client_beams.ends', true, true, null, false),
    ('client_beams.length', true, false, null, false),
    ('client_beams.weight', false, false, null, false),
    ('client_beams.yarn_lbs', false, false, null, false),
    ('client_beams.pickup_pct', false, false, null, false),
    ('beam_loading.doc_no', false, false, null, true),
    ('beam_loading.date', false, false, null, true),
    ('beam_loading.status', false, false, null, true),
    ('beam_loading.created_by', false, false, null, true),
    ('beam_loading.loom_id', true, false, null, false),
    ('beam_loading.beam_id', true, false, null, false),
    ('beam_loading.fitter_id', false, false, null, false),
    ('beam_loading.expected_finish', false, false, null, false),
    ('beam_finish.doc_no', false, false, null, true),
    ('beam_finish.date', false, false, null, true),
    ('beam_finish.status', false, false, null, true),
    ('beam_finish.created_by', false, false, null, true),
    ('beam_finish.load_id', true, false, null, false),
    ('beam_finish.meters_left', false, false, null, false),
    ('production.doc_no', false, false, null, true),
    ('production.date', false, false, null, true),
    ('production.status', false, false, null, true),
    ('production.created_by', false, false, null, true),
    ('production.shift', true, false, null, false),
    ('production.loom_id', true, false, null, false),
    ('production.weaver_id', false, false, null, false),
    ('production.pick_counter', false, false, null, false),
    ('production.meters', true, false, null, false),
    ('production.bana_lot_id', false, false, null, false),
    ('production.bana_lbs', false, false, null, false),
    ('production.stop_min', false, false, null, false),
    ('production.stop_reason', false, false, null, false),
    ('production.max_meters', false, false, null, false),
    ('production.efficiency', false, false, null, false),
    ('production.running_efficiency', false, false, null, false),
    ('production.bana_expected', false, false, null, false),
    ('production.picks', false, false, null, false),
    ('production.tana_used', false, false, null, false),
    ('production.loom_no', false, false, null, false),
    ('production.beam_no', false, false, null, false),
    ('doffing.doc_no', false, false, null, true),
    ('doffing.date', false, false, null, true),
    ('doffing.status', false, false, null, true),
    ('doffing.created_by', false, false, null, true),
    ('doffing.loom_id', true, false, null, false),
    ('doffing.meters', true, false, null, false),
    ('doffing.grade', true, true, null, false),
    ('doffing.fault_notes', false, false, null, false),
    ('doffing.weight_kg', false, false, null, false),
    ('doffing.measured_gsm', false, false, null, false),
    ('doffing.cost', false, false, null, false),
    ('loom_state.doc_no', false, false, null, true),
    ('loom_state.date', false, false, null, true),
    ('loom_state.status', false, false, null, true),
    ('loom_state.created_by', false, false, null, true),
    ('loom_state.loom_id', true, false, null, false),
    ('loom_state.state', true, false, null, false),
    ('loom_state.notes', false, false, null, false),
    ('job_order.doc_no', false, false, null, true),
    ('job_order.date', false, false, null, true),
    ('job_order.status', false, false, null, true),
    ('job_order.created_by', false, false, null, true),
    ('job_order.party_id', true, false, null, false),
    ('job_order.quality_id', true, false, null, false),
    ('job_order.meters', true, false, null, false),
    ('job_order.rate', true, false, null, false),
    ('job_order.rate_basis', true, true, null, false),
    ('job_order.wastage_pct', true, true, null, false),
    ('job_order.processing_allowed', false, false, null, false),
    ('job_order.closed', false, false, null, false),
    ('job_order.notes', false, false, null, false),
    ('job_work_delivery.doc_no', false, false, null, true),
    ('job_work_delivery.date', false, false, null, true),
    ('job_work_delivery.status', false, false, null, true),
    ('job_work_delivery.created_by', false, false, null, true),
    ('job_work_delivery.order_id', true, false, null, false),
    ('job_work_delivery.party_id', false, false, null, false),
    ('job_work_delivery.quality_id', false, false, null, false),
    ('job_work_delivery.than_id', true, false, null, false),
    ('job_work_delivery.meters', true, false, null, false),
    ('job_work_delivery.ppi', false, false, null, false),
    ('job_work_delivery.picks', false, false, null, false),
    ('job_work_delivery.rate', false, false, null, false),
    ('job_work_delivery.rate_basis', false, false, null, false),
    ('job_work_delivery.amount', false, false, null, false),
    ('job_work_delivery.credit_days', true, true, null, false),
    ('job_work_delivery.due_date', false, false, null, false),
    ('job_work_delivery.vehicle_no', false, false, null, false),
    ('job_work_delivery.notes', false, false, null, false),
    ('job_work_delivery.gatepass_no', false, false, null, false),
    ('waste_sale.doc_no', false, false, null, true),
    ('waste_sale.date', false, false, null, true),
    ('waste_sale.status', false, false, null, true),
    ('waste_sale.created_by', false, false, null, true),
    ('waste_sale.party_id', true, false, null, false),
    ('waste_sale.weight', true, false, null, false),
    ('waste_sale.rate', true, false, null, false),
    ('waste_sale.credit_days', true, true, null, false),
    ('waste_sale.received_now', true, true, null, false),
    ('waste_sale.received_into', false, false, null, false),
    ('waste_sale.vehicle_no', false, false, null, false),
    ('waste_sale.notes', false, false, null, false),
    ('waste_sale.amount', false, false, null, false),
    ('waste_sale.due_date', false, false, null, false),
    ('waste_sale.gatepass_no', false, false, null, false),
    ('stock_adjustment.doc_no', false, false, null, true),
    ('stock_adjustment.date', false, false, null, true),
    ('stock_adjustment.status', false, false, null, true),
    ('stock_adjustment.created_by', false, false, null, true),
    ('stock_adjustment.place', true, true, null, false),
    ('stock_adjustment.lot_id', false, false, null, false),
    ('stock_adjustment.than_id', false, false, null, false),
    ('stock_adjustment.waste_source', false, false, null, false),
    ('stock_adjustment.counted', true, false, null, false),
    ('stock_adjustment.adjust_reason', true, false, null, false),
    ('stock_adjustment.system', false, false, null, false),
    ('stock_adjustment.difference', false, false, null, false),
    ('payment.doc_no', false, false, null, true),
    ('payment.date', false, false, null, true),
    ('payment.status', false, false, null, true),
    ('payment.created_by', false, false, null, true),
    ('payment.party_id', true, false, null, false),
    ('payment.amount', true, false, null, false),
    ('payment.account_id', true, false, null, false),
    ('payment.mode', true, true, null, false),
    ('payment.cheque_no', false, false, null, false),
    ('payment.cheque_date', false, false, null, false),
    ('payment.reference', false, false, null, false),
    ('payment.notes', false, false, null, false),
    ('payment.allocated', false, false, null, false),
    ('payment.advance', false, false, null, false),
    ('payment.bill_no', false, false, null, false),
    ('payment.bill_date', false, false, null, false),
    ('payment.balance', false, false, null, false),
    ('debit_note.doc_no', false, false, null, true),
    ('debit_note.date', false, false, null, true),
    ('debit_note.status', false, false, null, true),
    ('debit_note.created_by', false, false, null, true),
    ('debit_note.party_id', false, false, null, false),
    ('debit_note.amount', false, false, null, false),
    ('debit_note.bill_id', false, false, null, false),
    ('debit_note.notes', false, false, null, false),
    ('party.party_name', true, false, null, false),
    ('party.party_type', true, true, null, false),
    ('party.roles', true, false, null, false),
    ('party.contact_person', false, false, null, false),
    ('party.phone', false, false, null, false),
    ('party.address', false, false, null, false),
    ('party.city', false, false, null, false),
    ('party.ntn', false, false, null, false),
    ('party.strn', false, false, null, false),
    ('party.cnic', false, false, null, false),
    ('party.opening_balance', false, false, null, false),
    ('party.opening_side', false, false, null, false),
    ('party.opening_date', false, false, null, false),
    ('party.opening_reason', false, false, null, false),
    ('party.credit_limit', false, false, null, false),
    ('party.credit_days', false, false, null, false),
    ('party.over_limit_action', false, false, null, false),
    ('party.overdue_block_days', false, false, null, false),
    ('party.default_rate', false, false, null, false),
    ('party.active', false, false, null, false),
    ('quality.quality_name', false, false, null, false),
    ('quality.tana_count', true, false, null, false),
    ('quality.tana_yarn_type', true, false, null, false),
    ('quality.bana_count', true, false, null, false),
    ('quality.bana_yarn_type', true, false, null, false),
    ('quality.epi', true, false, null, false),
    ('quality.ppi', true, false, null, false),
    ('quality.width_in', true, false, null, false),
    ('quality.weave', true, false, null, false),
    ('quality.tana_crimp_pct', true, true, null, false),
    ('quality.bana_crimp_pct', true, true, null, false),
    ('quality.wastage_pct', true, true, null, false),
    ('quality.sale_rate', false, false, null, false),
    ('quality.active', false, false, null, false),
    ('employee.name', true, false, null, false),
    ('employee.father_name', false, false, null, false),
    ('employee.cnic', false, false, null, false),
    ('employee.phone', false, false, null, false),
    ('employee.address', false, false, null, false),
    ('employee.job', true, false, null, false),
    ('employee.pay_type', true, false, null, false),
    ('employee.rate', false, false, 'view_salaries', false),
    ('employee.joining_date', false, false, null, false),
    ('employee.leaving_date', false, false, null, false),
    ('employee.linked_user_id', false, false, null, false),
    ('employee.active', false, false, null, false),
    ('loom.loom_no', true, false, null, false),
    ('loom.loom_type', true, false, null, false),
    ('loom.width_in', true, false, null, false),
    ('loom.rpm', false, false, null, false),
    ('loom.hall', false, false, null, false),
    ('loom.default_weaver_id', false, false, null, false),
    ('loom.efficiency_target', false, false, null, false),
    ('loom.active', false, false, null, false),
    ('expense_head.name', true, false, null, false),
    ('expense_head.cost_group', true, false, null, false),
    ('expense_head.include_in_cost', false, false, null, false),
    ('expense_head.active', false, false, null, false),
    ('account.name', true, false, null, false),
    ('account.type', true, false, null, false),
    ('account.bank', false, false, null, false),
    ('account.account_no', false, false, null, false),
    ('account.iban', false, false, null, false),
    ('account.opening_balance', true, true, null, false),
    ('account.opening_date', false, false, null, false),
    ('account.active', false, false, null, false),
    ('list_item.kind', true, false, null, false),
    ('list_item.code', false, false, null, false),
    ('list_item.name', true, false, null, false),
    ('list_item.hours', false, false, null, false),
    ('list_item.sale_rate_pct', false, false, null, false),
    ('list_item.disposal_action', false, false, null, false),
    ('list_item.active', false, false, null, false),
    ('yarn_stock.lot_no', false, false, null, false),
    ('yarn_stock.owner', false, false, null, false),
    ('yarn_stock.yarn_type', false, false, null, false),
    ('yarn_stock.count', false, false, null, false),
    ('yarn_stock.use', false, false, null, false),
    ('yarn_stock.received', false, false, null, false),
    ('yarn_stock.sent', false, false, null, false),
    ('yarn_stock.returned', false, false, null, false),
    ('yarn_stock.issued', false, false, null, false),
    ('yarn_stock.adjusted', false, false, null, false),
    ('yarn_stock.balance', false, false, null, false),
    ('yarn_stock.rate_per_lb', false, false, null, false),
    ('yarn_stock.value', false, false, null, false),
    ('yarn_stock.days', false, false, null, false),
    ('beam_stock.beam_no', false, false, null, false),
    ('beam_stock.owner', false, false, null, false),
    ('beam_stock.quality', false, false, null, false),
    ('beam_stock.lot_no', false, false, null, false),
    ('beam_stock.sizing_output', false, false, null, false),
    ('beam_stock.length', false, false, null, false),
    ('beam_stock.status', false, false, null, false),
    ('beam_stock.meters_left', false, false, null, false),
    ('beam_stock.expected_cloth', false, false, null, false),
    ('beam_stock.beam_cost', false, false, null, false),
    ('grey_cloth_stock.quality', false, false, null, false),
    ('grey_cloth_stock.grade', false, false, null, false),
    ('grey_cloth_stock.owner', false, false, null, false),
    ('grey_cloth_stock.thans', false, false, null, false),
    ('grey_cloth_stock.meters', false, false, null, false),
    ('grey_cloth_stock.value', false, false, null, false),
    ('grey_cloth_stock.than_no', false, false, null, false),
    ('grey_cloth_stock.loom_no', false, false, null, false),
    ('grey_cloth_stock.beam_no', false, false, null, false),
    ('grey_cloth_stock.doffed_on', false, false, null, false),
    ('grey_cloth_stock.days', false, false, null, false),
    ('grey_cloth_stock.status', false, false, null, false),
    ('waste_stock.label', false, false, null, false),
    ('waste_stock.in_lbs', false, false, null, false),
    ('waste_stock.sold', false, false, null, false),
    ('waste_stock.adjusted', false, false, null, false),
    ('waste_stock.balance', false, false, null, false),
    ('movement_history.date', false, false, null, false),
    ('movement_history.place', false, false, null, false),
    ('movement_history.item', false, false, null, false),
    ('movement_history.quality', false, false, null, false),
    ('movement_history.owner', false, false, null, false),
    ('movement_history.quantity', false, false, null, false),
    ('movement_history.unit', false, false, null, false),
    ('movement_history.source', false, false, null, false),
    ('movement_history.reference', false, false, null, false),
    ('movement_history.user', false, false, null, false),
    ('payables.bill_no', false, false, null, false),
    ('payables.party_name', false, false, null, false),
    ('payables.bill_date', false, false, null, false),
    ('payables.due_date', false, false, null, false),
    ('payables.total', false, false, null, false),
    ('payables.paid', false, false, null, false),
    ('payables.balance', false, false, null, false),
    ('payables.days_overdue', false, false, null, false),
    ('payables.status', false, false, null, false);

create table public.field_rule (
    id          text primary key,  -- <field_key>|role:<role>  or  <field_key>|user:<user id>
    field_key   text not null references public.field_def (key),
    role        text references public.app_role (role),
    user_id     uuid references public.app_user (user_id),
    level       text check (level in ('editable', 'view', 'hidden')),  -- null = the rule was removed
    version     integer not null default 1,
    change_id   bigint not null default nextval('public.change_seq'),
    updated_by  uuid,
    updated_at  timestamptz not null default now(),
    constraint field_rule_one_target check ((role is null) <> (user_id is null))
);
create index field_rule_change_id_idx on public.field_rule (change_id);
create index field_rule_user_idx on public.field_rule (user_id);
create index field_rule_role_idx on public.field_rule (role);
create trigger field_rule_change_id before insert or update on public.field_rule
    for each row execute function private.stamp_change_id();

alter table public.field_def enable row level security;
alter table public.field_rule enable row level security;
create policy field_def_read on public.field_def for select to authenticated
    using ((select private.current_app_role()) is not null);
create policy field_rule_read on public.field_rule for select to authenticated
    using ((select private.current_app_role()) is not null);
revoke all on public.field_def, public.field_rule from anon, authenticated;
grant select on public.field_def, public.field_rule to authenticated;

create function public.sf_set_field_rule(payload jsonb) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_uid     uuid := (select auth.uid());
    v_role    text := private.current_app_role();
    v_doc     uuid := (payload ->> 'client_doc_id')::uuid;
    v_key     text := payload ->> 'field_key';
    v_level   text := payload ->> 'level';
    v_target  text := payload ->> 'role';
    v_user    uuid := (payload ->> 'user_id')::uuid;
    v_for     text;           -- the role the rule lands on
    v_id      text;
    v_def     public.field_def;
    v_row     public.field_rule;
    v_version integer;
    v_result  jsonb;
    v_claimed uuid;
begin
    if v_uid is null or v_role is null then
        raise exception 'not signed in or inactive user' using errcode = '28000';
    end if;
    if v_doc is null or v_key is null then
        return jsonb_build_object('status', 'rejected', 'reason', 'client_doc_id and field_key are required');
    end if;

    insert into public.applied_doc (client_doc_id, rpc, user_id) values (v_doc, 'sf_set_field_rule', v_uid)
    on conflict (client_doc_id) do nothing
    returning client_doc_id into v_claimed;
    if v_claimed is null then
        select result || jsonb_build_object('status', 'duplicate', 'original_status', result ->> 'status')
          into v_result from public.applied_doc where client_doc_id = v_doc;
        return v_result;
    end if;

    v_id := v_key || case when v_target is not null then '|role:' || v_target else '|user:' || v_user::text end;
    perform pg_advisory_xact_lock(hashtextextended('field_rule:' || coalesce(v_id, ''), 0));
    select * into v_def from public.field_def where key = v_key;
    select * into v_row from public.field_rule where id = v_id for update;
    if v_target is not null then
        select a.role into v_for from public.app_role a where a.role = v_target;
    else
        select u.role into v_for from public.app_user u where u.user_id = v_user;
    end if;

    if v_role <> 'owner' or not private.has_flag('manage_fields') then
        v_result := jsonb_build_object('status', 'rejected',
                                       'reason', 'PERM: only the Owner changes Field Visibility');
    elsif v_def.key is null or (v_target is null) = (v_user is null) or v_for is null
          or (v_level is not null and v_level not in ('editable', 'view', 'hidden')) then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'not a valid field rule');
    elsif v_level = 'hidden' and v_def.system then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'a system field cannot be hidden');
    elsif v_level = 'hidden' and v_def.required and not v_def.has_default then
        v_result := jsonb_build_object('status', 'rejected',
                                       'reason', 'a required field with no safe default cannot be hidden');
    elsif v_level = 'hidden' and v_for = 'owner'
          and (v_def.required or v_def.flag is not null or exists (
              select 1 from public.app_setting s where s.key = 'cost_fields' and s.value ? split_part(v_key, '.', 2))) then
        v_result := jsonb_build_object('status', 'rejected', 'reason', 'this field cannot be hidden from the Owner');
    elsif coalesce(v_row.version, 0) <> coalesce((payload ->> 'base_version')::integer, -1) then
        v_result := jsonb_build_object('status', 'conflict', 'reason', 'changed on another computer',
                                       'version', coalesce(v_row.version, 0));
    else
        insert into public.field_rule as r (id, field_key, role, user_id, level, updated_by)
        values (v_id, v_key, v_target, v_user, v_level, v_uid)
        on conflict (id) do update
            set level = excluded.level, version = r.version + 1, updated_by = v_uid, updated_at = now()
        returning r.version into v_version;
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Field visibility change', 'field_rule', v_id,
                jsonb_build_object('old', v_row.level, 'new', v_level, 'client_doc_id', v_doc));
        v_result := jsonb_build_object('status', 'applied', 'version', v_version);
    end if;

    update public.applied_doc set result = v_result where client_doc_id = v_doc;
    if v_result ->> 'status' <> 'applied' then
        insert into public.audit_log (user_id, action, entity, entity_id, detail)
        values (v_uid, 'Field visibility change ' || (v_result ->> 'status'), 'field_rule', coalesce(v_id, v_key),
                jsonb_build_object('new', v_level, 'client_doc_id', v_doc));
    end if;
    return v_result;
end $$;

create function public.sf_pull_field_rules(since bigint, max_rows integer default 500)
returns setof jsonb
language sql stable security invoker set search_path = '' as $$
    select to_jsonb(f)
    from public.field_rule f
    where f.change_id > since
    order by f.change_id
    limit least(max_rows, 2000)
$$;

revoke all on function public.sf_set_field_rule(jsonb) from public, anon;
revoke all on function public.sf_pull_field_rules(bigint, integer) from public, anon;
grant execute on function public.sf_set_field_rule(jsonb) to authenticated;
grant execute on function public.sf_pull_field_rules(bigint, integer) to authenticated;

-- orphaned rule changes can be approved like other entries (SYNC-22)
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
