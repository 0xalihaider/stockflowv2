-- P6R-02 (PRD v3 Part 14 §10.2; PERM-02, PERM-12, PERM-16): v3 permission rows and the four new flags.
-- Seed rows come from `tools/gen_permission_sql.py --seed` (tests/test_permission_migration.py re-checks them).
-- Nothing is lost (ADR-0004): every v2 row removed or changed here is kept in role_permission_retired.

create table public.role_permission_retired (
    role        text not null,
    sub_menu    text not null,
    can_view    boolean not null,
    can_add     boolean not null,
    can_edit    boolean not null,
    can_cancel  boolean not null,
    is_setting  boolean not null,
    retired_at  timestamptz not null default now(),
    primary key (role, sub_menu)
);
create trigger role_permission_retired_append_only before update or delete on public.role_permission_retired
    for each row execute function private.book_is_append_only();
create trigger role_permission_retired_no_truncate before truncate on public.role_permission_retired
    for each statement execute function private.book_is_append_only();
alter table public.role_permission_retired enable row level security;
revoke all on public.role_permission_retired from anon, authenticated;
grant select on public.role_permission_retired to authenticated;
create policy role_permission_retired_read on public.role_permission_retired for select to authenticated
    using ((select private.has_perm('admin.audit_log', 'view')));

insert into public.permission_item (sub_menu) values
    ('dashboard.cost_cards'),
    ('operations.purchase_return'),
    ('operations.direct_beam_receipt'),
    ('processing.process_issue'),
    ('processing.process_receipt'),
    ('processing.inhouse_packing'),
    ('processing.unpack'),
    ('processing.processor_stock'),
    ('inventory.than_tools'),
    ('inventory.yarn_use_change'),
    ('inventory.opening_stock'),
    ('sales.other_sales'),
    ('sales.dispatch_gatepass'),
    ('payroll.earnings'),
    ('payroll.advances'),
    ('payroll.salary_sheet'),
    ('payroll.contract_sheet'),
    ('payroll.pay_worker'),
    ('payroll.worker_ledger'),
    ('payroll.rate_card'),
    ('masters.process_types'),
    ('reports.processing'),
    ('reports.payroll'),
    ('admin.field_visibility'),
    ('admin.feature_control'),
    ('admin.field_help'),
    ('admin.integrity_check'),
    ('sales.gatepass_register'),
    ('payroll.attendance'),
    ('masters.lists');

-- custom roles keep their gatepass ticks on the v3 pages. Both pages read the same gatepass table the gate.* keys
-- read, so nothing widens. The register is view only; gate.inward is retired and carries to nothing.
insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel)
select p.role, 'sales.dispatch_gatepass', p.can_view, p.can_add, p.can_edit, p.can_cancel
from public.role_permission p join public.app_role r on r.role = p.role
where not r.built_in and p.sub_menu = 'gate.outward';
insert into public.role_permission (role, sub_menu, can_view)
select p.role, 'sales.gatepass_register', p.can_view
from public.role_permission p join public.app_role r on r.role = p.role
where not r.built_in and p.sub_menu = 'gate.register';

insert into public.role_permission_retired (role, sub_menu, can_view, can_add, can_edit, can_cancel, is_setting)
select role, sub_menu, can_view, can_add, can_edit, can_cancel, is_setting from public.role_permission
where sub_menu in ('gate.inward', 'gate.outward', 'gate.register', 'finance.staff_salaries', 'finance.weaver_wages', 'finance.advances')
   or (role = 'manager' and sub_menu = 'dashboard.money_cards');
delete from public.role_permission where sub_menu in ('gate.inward', 'gate.outward', 'gate.register', 'finance.staff_salaries', 'finance.weaver_wages', 'finance.advances');
delete from public.permission_item where sub_menu in ('gate.inward', 'gate.outward', 'gate.register', 'finance.staff_salaries', 'finance.weaver_wages', 'finance.advances');

-- the only surviving built-in cell v3 changes: Manager money cards is now "(setting)", so it starts Off (OQ-04)
update public.role_permission set can_view = false, is_setting = true
where role = 'manager' and sub_menu = 'dashboard.money_cards';

-- rows that already exist keep what the Owner ticked
insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel, is_setting) values
    ('owner', 'dashboard', true, false, false, false, false),
    ('owner', 'dashboard.money_cards', true, false, false, false, false),
    ('owner', 'dashboard.cost_cards', true, false, false, false, false),
    ('owner', 'operations.bora_entry', true, true, true, true, false),
    ('owner', 'operations.purchase_return', true, true, true, true, false),
    ('owner', 'operations.sizing_input', true, true, true, true, false),
    ('owner', 'operations.sizing_output', true, true, true, true, false),
    ('owner', 'operations.direct_beam_receipt', true, true, true, true, false),
    ('owner', 'operations.beam_loading', true, true, true, true, false),
    ('owner', 'operations.daily_production', true, true, true, true, false),
    ('owner', 'operations.doffing', true, true, true, true, false),
    ('owner', 'operations.loom_status', true, true, true, true, false),
    ('owner', 'operations.job_work_orders', true, true, true, true, false),
    ('owner', 'processing.process_issue', true, true, true, true, false),
    ('owner', 'processing.process_receipt', true, true, true, true, false),
    ('owner', 'processing.inhouse_packing', true, true, true, true, false),
    ('owner', 'processing.unpack', true, true, true, true, false),
    ('owner', 'processing.processor_stock', true, true, true, true, false),
    ('owner', 'inventory.stock_summary', true, false, false, false, false),
    ('owner', 'inventory.yarn_stock', true, false, false, false, false),
    ('owner', 'inventory.beam_stock', true, false, false, false, false),
    ('owner', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('owner', 'inventory.movement_history', true, false, false, false, false),
    ('owner', 'inventory.than_tools', true, true, true, true, false),
    ('owner', 'inventory.yarn_use_change', true, true, true, true, false),
    ('owner', 'inventory.stock_adjustment', true, true, true, true, false),
    ('owner', 'inventory.opening_stock', true, true, true, true, false),
    ('owner', 'inventory.waste', true, true, true, true, false),
    ('owner', 'sales.invoice', true, true, true, true, false),
    ('owner', 'sales.return', true, true, true, true, false),
    ('owner', 'sales.job_work_delivery', true, true, true, true, false),
    ('owner', 'sales.other_sales', true, true, true, true, false),
    ('owner', 'sales.dispatch_gatepass', true, true, true, true, false),
    ('owner', 'finance.payables', true, false, false, false, false),
    ('owner', 'finance.receivables', true, false, false, false, false),
    ('owner', 'finance.party_ledger', true, false, false, false, false),
    ('owner', 'finance.make_payment', true, true, true, true, false),
    ('owner', 'finance.receive_payment', true, true, true, true, false),
    ('owner', 'masters.employees', true, true, true, false, false),
    ('owner', 'payroll.earnings', true, true, true, true, false),
    ('owner', 'payroll.advances', true, true, true, true, false),
    ('owner', 'payroll.salary_sheet', true, true, true, true, false),
    ('owner', 'payroll.contract_sheet', true, true, true, true, false),
    ('owner', 'payroll.pay_worker', true, true, true, true, false),
    ('owner', 'payroll.worker_ledger', true, true, true, true, false),
    ('owner', 'payroll.rate_card', true, true, true, false, false),
    ('owner', 'masters.parties', true, true, true, false, false),
    ('owner', 'masters.qualities', true, true, true, false, false),
    ('owner', 'masters.looms', true, true, true, false, false),
    ('owner', 'masters.process_types', true, true, true, false, false),
    ('owner', 'masters.credit_limits', false, false, true, false, false),
    ('owner', 'reports.production', true, false, false, false, false),
    ('owner', 'reports.stock', true, false, false, false, false),
    ('owner', 'reports.wastage', true, false, false, false, false),
    ('owner', 'reports.processing', true, false, false, false, false),
    ('owner', 'reports.finance', true, false, false, false, false),
    ('owner', 'reports.payroll', true, false, false, false, false),
    ('owner', 'reports.cost_profit', true, false, false, false, false),
    ('owner', 'admin.users', true, true, true, false, false),
    ('owner', 'admin.roles', true, true, true, false, false),
    ('owner', 'admin.field_visibility', true, true, true, false, false),
    ('owner', 'admin.feature_control', true, true, true, false, false),
    ('owner', 'admin.field_help', true, true, true, false, false),
    ('owner', 'admin.settings', true, true, true, false, false),
    ('owner', 'admin.audit_log', true, false, false, false, false),
    ('owner', 'admin.integrity_check', true, false, false, false, false),
    ('owner', 'finance.cheque_register', true, true, true, false, false),
    ('owner', 'finance.cash_bank_book', true, false, false, false, false),
    ('owner', 'finance.daily_expenses', true, true, true, true, false),
    ('owner', 'finance.cost_sheet', true, false, false, false, false),
    ('owner', 'finance.manual_ledger', true, true, true, true, false),
    ('owner', 'masters.expense_heads', true, true, true, false, false),
    ('owner', 'masters.accounts', true, true, true, false, false),
    ('owner', 'sales.gatepass_register', true, false, false, false, false),
    ('owner', 'payroll.attendance', true, true, true, true, false),
    ('owner', 'masters.lists', true, true, true, false, false),
    ('manager', 'dashboard', true, false, false, false, false),
    ('manager', 'dashboard.money_cards', false, false, false, false, true),
    ('manager', 'dashboard.cost_cards', false, false, false, false, false),
    ('manager', 'operations.bora_entry', true, true, false, false, false),
    ('manager', 'operations.purchase_return', true, true, false, false, false),
    ('manager', 'operations.sizing_input', true, true, false, false, false),
    ('manager', 'operations.sizing_output', true, true, false, false, false),
    ('manager', 'operations.direct_beam_receipt', true, true, false, false, false),
    ('manager', 'operations.beam_loading', true, true, false, false, false),
    ('manager', 'operations.daily_production', true, true, false, false, false),
    ('manager', 'operations.doffing', true, true, false, false, false),
    ('manager', 'operations.loom_status', true, true, false, false, false),
    ('manager', 'operations.job_work_orders', true, true, false, false, false),
    ('manager', 'processing.process_issue', true, true, false, false, false),
    ('manager', 'processing.process_receipt', true, true, false, false, false),
    ('manager', 'processing.inhouse_packing', true, true, false, false, false),
    ('manager', 'processing.unpack', true, true, false, false, false),
    ('manager', 'processing.processor_stock', true, true, false, false, false),
    ('manager', 'inventory.stock_summary', true, false, false, false, false),
    ('manager', 'inventory.yarn_stock', true, false, false, false, false),
    ('manager', 'inventory.beam_stock', true, false, false, false, false),
    ('manager', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('manager', 'inventory.movement_history', true, false, false, false, false),
    ('manager', 'inventory.than_tools', true, true, false, false, false),
    ('manager', 'inventory.yarn_use_change', true, true, false, false, false),
    ('manager', 'inventory.stock_adjustment', false, false, false, false, false),
    ('manager', 'inventory.opening_stock', false, false, false, false, false),
    ('manager', 'inventory.waste', true, true, false, false, false),
    ('manager', 'sales.invoice', true, true, false, false, false),
    ('manager', 'sales.return', true, true, false, false, false),
    ('manager', 'sales.job_work_delivery', true, true, false, false, false),
    ('manager', 'sales.other_sales', true, true, false, false, false),
    ('manager', 'sales.dispatch_gatepass', true, true, false, false, false),
    ('manager', 'finance.payables', false, false, false, false, true),
    ('manager', 'finance.receivables', false, false, false, false, true),
    ('manager', 'finance.party_ledger', false, false, false, false, true),
    ('manager', 'finance.make_payment', false, false, false, false, true),
    ('manager', 'finance.receive_payment', false, false, false, false, true),
    ('manager', 'masters.employees', true, false, false, false, false),
    ('manager', 'payroll.earnings', false, false, false, false, true),
    ('manager', 'payroll.advances', false, false, false, false, true),
    ('manager', 'payroll.salary_sheet', false, false, false, false, true),
    ('manager', 'payroll.contract_sheet', false, false, false, false, true),
    ('manager', 'payroll.pay_worker', false, false, false, false, true),
    ('manager', 'payroll.worker_ledger', false, false, false, false, true),
    ('manager', 'payroll.rate_card', false, false, false, false, false),
    ('manager', 'masters.parties', true, true, false, false, false),
    ('manager', 'masters.qualities', true, true, false, false, false),
    ('manager', 'masters.looms', true, true, false, false, false),
    ('manager', 'masters.process_types', true, true, false, false, false),
    ('manager', 'masters.credit_limits', false, false, false, false, false),
    ('manager', 'reports.production', true, false, false, false, false),
    ('manager', 'reports.stock', true, false, false, false, false),
    ('manager', 'reports.wastage', true, false, false, false, false),
    ('manager', 'reports.processing', true, false, false, false, false),
    ('manager', 'reports.finance', false, false, false, false, true),
    ('manager', 'reports.payroll', false, false, false, false, false),
    ('manager', 'reports.cost_profit', false, false, false, false, false),
    ('manager', 'admin.users', false, false, false, false, false),
    ('manager', 'admin.roles', false, false, false, false, false),
    ('manager', 'admin.field_visibility', false, false, false, false, false),
    ('manager', 'admin.feature_control', false, false, false, false, false),
    ('manager', 'admin.field_help', false, false, false, false, false),
    ('manager', 'admin.settings', false, false, false, false, false),
    ('manager', 'admin.audit_log', false, false, false, false, false),
    ('manager', 'admin.integrity_check', false, false, false, false, false),
    ('manager', 'finance.cheque_register', true, false, false, false, false),
    ('manager', 'finance.cash_bank_book', false, false, false, false, false),
    ('manager', 'finance.daily_expenses', true, true, false, false, false),
    ('manager', 'finance.cost_sheet', false, false, false, false, false),
    ('manager', 'finance.manual_ledger', false, false, false, false, false),
    ('manager', 'masters.expense_heads', false, false, false, false, false),
    ('manager', 'masters.accounts', false, false, false, false, false),
    ('manager', 'sales.gatepass_register', false, false, false, false, false),
    ('manager', 'payroll.attendance', false, false, false, false, false),
    ('manager', 'masters.lists', false, false, false, false, false),
    ('accountant', 'dashboard', true, false, false, false, false),
    ('accountant', 'dashboard.money_cards', true, false, false, false, false),
    ('accountant', 'dashboard.cost_cards', true, false, false, false, false),
    ('accountant', 'operations.bora_entry', true, false, false, false, false),
    ('accountant', 'operations.purchase_return', true, false, false, false, false),
    ('accountant', 'operations.sizing_input', true, false, false, false, false),
    ('accountant', 'operations.sizing_output', true, false, false, false, false),
    ('accountant', 'operations.direct_beam_receipt', true, false, false, false, false),
    ('accountant', 'operations.beam_loading', true, false, false, false, false),
    ('accountant', 'operations.daily_production', true, false, false, false, false),
    ('accountant', 'operations.doffing', true, false, false, false, false),
    ('accountant', 'operations.loom_status', true, false, false, false, false),
    ('accountant', 'operations.job_work_orders', true, false, false, false, false),
    ('accountant', 'processing.process_issue', true, false, false, false, false),
    ('accountant', 'processing.process_receipt', true, false, false, false, false),
    ('accountant', 'processing.inhouse_packing', true, false, false, false, false),
    ('accountant', 'processing.unpack', true, false, false, false, false),
    ('accountant', 'processing.processor_stock', true, false, false, false, false),
    ('accountant', 'inventory.stock_summary', true, false, false, false, false),
    ('accountant', 'inventory.yarn_stock', true, false, false, false, false),
    ('accountant', 'inventory.beam_stock', true, false, false, false, false),
    ('accountant', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('accountant', 'inventory.movement_history', true, false, false, false, false),
    ('accountant', 'inventory.than_tools', true, false, false, false, false),
    ('accountant', 'inventory.yarn_use_change', true, false, false, false, false),
    ('accountant', 'inventory.stock_adjustment', true, false, false, false, false),
    ('accountant', 'inventory.opening_stock', true, false, false, false, false),
    ('accountant', 'inventory.waste', true, true, true, false, false),
    ('accountant', 'sales.invoice', true, false, false, false, false),
    ('accountant', 'sales.return', true, false, false, false, false),
    ('accountant', 'sales.job_work_delivery', true, false, false, false, false),
    ('accountant', 'sales.other_sales', true, false, false, false, false),
    ('accountant', 'sales.dispatch_gatepass', true, false, false, false, false),
    ('accountant', 'finance.payables', true, false, false, false, false),
    ('accountant', 'finance.receivables', true, false, false, false, false),
    ('accountant', 'finance.party_ledger', true, false, false, false, false),
    ('accountant', 'finance.make_payment', true, true, true, false, false),
    ('accountant', 'finance.receive_payment', true, true, true, false, false),
    ('accountant', 'masters.employees', true, true, true, false, false),
    ('accountant', 'payroll.earnings', true, true, true, false, false),
    ('accountant', 'payroll.advances', true, true, true, false, false),
    ('accountant', 'payroll.salary_sheet', true, true, true, false, false),
    ('accountant', 'payroll.contract_sheet', true, true, true, false, false),
    ('accountant', 'payroll.pay_worker', true, true, true, false, false),
    ('accountant', 'payroll.worker_ledger', true, true, true, false, false),
    ('accountant', 'payroll.rate_card', true, false, false, false, false),
    ('accountant', 'masters.parties', true, false, false, false, false),
    ('accountant', 'masters.qualities', true, false, false, false, false),
    ('accountant', 'masters.looms', true, false, false, false, false),
    ('accountant', 'masters.process_types', true, false, false, false, false),
    ('accountant', 'masters.credit_limits', false, false, false, false, false),
    ('accountant', 'reports.production', true, false, false, false, false),
    ('accountant', 'reports.stock', true, false, false, false, false),
    ('accountant', 'reports.wastage', true, false, false, false, false),
    ('accountant', 'reports.processing', true, false, false, false, false),
    ('accountant', 'reports.finance', true, false, false, false, false),
    ('accountant', 'reports.payroll', true, false, false, false, false),
    ('accountant', 'reports.cost_profit', true, false, false, false, false),
    ('accountant', 'admin.users', false, false, false, false, false),
    ('accountant', 'admin.roles', false, false, false, false, false),
    ('accountant', 'admin.field_visibility', false, false, false, false, false),
    ('accountant', 'admin.feature_control', false, false, false, false, false),
    ('accountant', 'admin.field_help', false, false, false, false, false),
    ('accountant', 'admin.settings', false, false, false, false, false),
    ('accountant', 'admin.audit_log', true, false, false, false, false),
    ('accountant', 'admin.integrity_check', true, false, false, false, false),
    ('accountant', 'finance.cheque_register', true, true, true, false, false),
    ('accountant', 'finance.cash_bank_book', true, false, false, false, false),
    ('accountant', 'finance.daily_expenses', true, true, true, false, false),
    ('accountant', 'finance.cost_sheet', true, false, false, false, false),
    ('accountant', 'finance.manual_ledger', true, true, false, false, false),
    ('accountant', 'masters.expense_heads', true, true, true, false, false),
    ('accountant', 'masters.accounts', true, true, true, false, false),
    ('accountant', 'sales.gatepass_register', false, false, false, false, false),
    ('accountant', 'payroll.attendance', false, false, false, false, false),
    ('accountant', 'masters.lists', false, false, false, false, false),
    ('viewer', 'dashboard', true, false, false, false, false),
    ('viewer', 'dashboard.money_cards', false, false, false, false, true),
    ('viewer', 'dashboard.cost_cards', false, false, false, false, false),
    ('viewer', 'operations.bora_entry', true, false, false, false, false),
    ('viewer', 'operations.purchase_return', true, false, false, false, false),
    ('viewer', 'operations.sizing_input', true, false, false, false, false),
    ('viewer', 'operations.sizing_output', true, false, false, false, false),
    ('viewer', 'operations.direct_beam_receipt', true, false, false, false, false),
    ('viewer', 'operations.beam_loading', true, false, false, false, false),
    ('viewer', 'operations.daily_production', true, false, false, false, false),
    ('viewer', 'operations.doffing', true, false, false, false, false),
    ('viewer', 'operations.loom_status', true, false, false, false, false),
    ('viewer', 'operations.job_work_orders', true, false, false, false, false),
    ('viewer', 'processing.process_issue', true, false, false, false, false),
    ('viewer', 'processing.process_receipt', true, false, false, false, false),
    ('viewer', 'processing.inhouse_packing', true, false, false, false, false),
    ('viewer', 'processing.unpack', true, false, false, false, false),
    ('viewer', 'processing.processor_stock', true, false, false, false, false),
    ('viewer', 'inventory.stock_summary', true, false, false, false, false),
    ('viewer', 'inventory.yarn_stock', true, false, false, false, false),
    ('viewer', 'inventory.beam_stock', true, false, false, false, false),
    ('viewer', 'inventory.grey_cloth_stock', true, false, false, false, false),
    ('viewer', 'inventory.movement_history', true, false, false, false, false),
    ('viewer', 'inventory.than_tools', false, false, false, false, false),
    ('viewer', 'inventory.yarn_use_change', false, false, false, false, false),
    ('viewer', 'inventory.stock_adjustment', false, false, false, false, false),
    ('viewer', 'inventory.opening_stock', false, false, false, false, false),
    ('viewer', 'inventory.waste', true, false, false, false, false),
    ('viewer', 'sales.invoice', true, false, false, false, false),
    ('viewer', 'sales.return', true, false, false, false, false),
    ('viewer', 'sales.job_work_delivery', true, false, false, false, false),
    ('viewer', 'sales.other_sales', true, false, false, false, false),
    ('viewer', 'sales.dispatch_gatepass', true, false, false, false, false),
    ('viewer', 'finance.payables', false, false, false, false, true),
    ('viewer', 'finance.receivables', false, false, false, false, true),
    ('viewer', 'finance.party_ledger', false, false, false, false, true),
    ('viewer', 'finance.make_payment', false, false, false, false, false),
    ('viewer', 'finance.receive_payment', false, false, false, false, false),
    ('viewer', 'masters.employees', false, false, false, false, false),
    ('viewer', 'payroll.earnings', false, false, false, false, false),
    ('viewer', 'payroll.advances', false, false, false, false, false),
    ('viewer', 'payroll.salary_sheet', false, false, false, false, false),
    ('viewer', 'payroll.contract_sheet', false, false, false, false, false),
    ('viewer', 'payroll.pay_worker', false, false, false, false, false),
    ('viewer', 'payroll.worker_ledger', false, false, false, false, false),
    ('viewer', 'payroll.rate_card', false, false, false, false, false),
    ('viewer', 'masters.parties', true, false, false, false, false),
    ('viewer', 'masters.qualities', true, false, false, false, false),
    ('viewer', 'masters.looms', true, false, false, false, false),
    ('viewer', 'masters.process_types', true, false, false, false, false),
    ('viewer', 'masters.credit_limits', false, false, false, false, false),
    ('viewer', 'reports.production', true, false, false, false, false),
    ('viewer', 'reports.stock', true, false, false, false, false),
    ('viewer', 'reports.wastage', true, false, false, false, false),
    ('viewer', 'reports.processing', true, false, false, false, false),
    ('viewer', 'reports.finance', false, false, false, false, true),
    ('viewer', 'reports.payroll', false, false, false, false, false),
    ('viewer', 'reports.cost_profit', false, false, false, false, false),
    ('viewer', 'admin.users', false, false, false, false, false),
    ('viewer', 'admin.roles', false, false, false, false, false),
    ('viewer', 'admin.field_visibility', false, false, false, false, false),
    ('viewer', 'admin.feature_control', false, false, false, false, false),
    ('viewer', 'admin.field_help', false, false, false, false, false),
    ('viewer', 'admin.settings', false, false, false, false, false),
    ('viewer', 'admin.audit_log', false, false, false, false, false),
    ('viewer', 'admin.integrity_check', false, false, false, false, false),
    ('viewer', 'finance.cheque_register', true, false, false, false, false),
    ('viewer', 'finance.cash_bank_book', false, false, false, false, false),
    ('viewer', 'finance.daily_expenses', true, false, false, false, false),
    ('viewer', 'finance.cost_sheet', false, false, false, false, false),
    ('viewer', 'finance.manual_ledger', false, false, false, false, false),
    ('viewer', 'masters.expense_heads', false, false, false, false, false),
    ('viewer', 'masters.accounts', false, false, false, false, false),
    ('viewer', 'sales.gatepass_register', false, false, false, false, false),
    ('viewer', 'payroll.attendance', false, false, false, false, false),
    ('viewer', 'masters.lists', false, false, false, false, false)
on conflict (role, sub_menu) do nothing;

-- custom roles: every other new page starts unticked
insert into public.role_permission (role, sub_menu)
select r.role, i.sub_menu from public.app_role r cross join public.permission_item i
where not r.built_in
on conflict (role, sub_menu) do nothing;

alter table public.role_flag
    add column approve_advance boolean not null default false,
    add column manage_features boolean not null default false,
    add column manage_fields boolean not null default false,
    add column edit_field_help boolean not null default false;
update public.role_flag set approve_advance = true, manage_features = true, manage_fields = true, edit_field_help = true
where role = 'owner';

create or replace function private.has_flag(p_flag text) returns boolean
language sql stable security definer set search_path = '' as $$
    select coalesce((
        select case p_flag
                           when 'override_credit_limit' then f.override_credit_limit
                           when 'view_costs_profit' then f.view_costs_profit
                           when 'view_salaries' then f.view_salaries
                           when 'approve_large_expense' then f.approve_large_expense
                           when 'lock_month' then f.lock_month
                           when 'approve_advance' then f.approve_advance
                           when 'manage_features' then f.manage_features
                           when 'manage_fields' then f.manage_fields
                           when 'edit_field_help' then f.edit_field_help
                           else false end
        from public.role_flag f where f.role = private.current_app_role()), false)
$$;

-- saved gatepasses stay readable under the v3 pages
alter policy gatepass_read on public.gatepass
    using ((select private.has_perm('sales.dispatch_gatepass', 'view'))
        or (select private.has_perm('sales.gatepass_register', 'view')));
alter policy gatepass_event_read on public.gatepass_event
    using ((select private.has_perm('sales.dispatch_gatepass', 'view'))
        or (select private.has_perm('sales.gatepass_register', 'view')));

-- same functions as before, now naming the nine flags (grants are kept by "create or replace")
create or replace function public.sf_my_profile() returns jsonb
language plpgsql stable security definer set search_path = '' as $$
declare
    v_user public.app_user;
begin
    select * into v_user from public.app_user where user_id = (select auth.uid());
    if v_user.user_id is null then
        return jsonb_build_object('status', 'unknown');
    end if;
    if private.current_app_role() is null then       -- inactive user or retired role
        return jsonb_build_object('status', 'inactive');
    end if;
    return jsonb_build_object(
        'status', 'ok',
        'user_id', v_user.user_id,
        'full_name', v_user.full_name,
        'role', v_user.role,
        'must_change_password', v_user.must_change_password,
        'permissions', coalesce((
            select jsonb_agg(jsonb_build_object('sub_menu', p.sub_menu, 'can_view', p.can_view, 'can_add', p.can_add,
                                                'can_edit', p.can_edit, 'can_cancel', p.can_cancel)
                             order by p.sub_menu)
            from public.role_permission p where p.role = v_user.role), '[]'::jsonb),
        'flags', coalesce((
            select jsonb_agg(f.flag order by f.flag)
            from public.role_flag r
            cross join lateral (values ('override_credit_limit', r.override_credit_limit),
                                       ('view_costs_profit', r.view_costs_profit),
                                       ('view_salaries', r.view_salaries),
                                       ('approve_large_expense', r.approve_large_expense),
                                       ('lock_month', r.lock_month),
                                       ('approve_advance', r.approve_advance),
                                       ('manage_features', r.manage_features),
                                       ('manage_fields', r.manage_fields),
                                       ('edit_field_help', r.edit_field_help)) as f(flag, held)
            where r.role = v_user.role and f.held), '[]'::jsonb));
end $$;

create or replace function public.sf_admin_copy_role(p_from text, p_name text) returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(null);
    v_name    text := btrim(p_name);
    v_role    text := btrim(regexp_replace(lower(btrim(p_name)), '[^a-z0-9]+', '_', 'g'), '_');
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    if not exists (select 1 from public.app_role r where r.role = p_from and r.active) then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such role to copy');
    end if;
    if coalesce(v_role, '') !~ '^[a-z][a-z0-9_]{1,39}$' then
        return jsonb_build_object('status', 'rejected', 'reason', 'name: 2 to 40 characters, starting with a letter');
    end if;
    insert into public.app_role (role, name, copied_from) values (v_role, v_name, p_from);
    insert into public.role_permission (role, sub_menu, can_view, can_add, can_edit, can_cancel)
    select v_role, p.sub_menu, p.can_view, p.can_add, p.can_edit, p.can_cancel
    from public.role_permission p where p.role = p_from;
    insert into public.role_flag (role, override_credit_limit, view_costs_profit, view_salaries,
                                  approve_large_expense, lock_month,
                                  approve_advance, manage_features, manage_fields, edit_field_help)
    select v_role, f.override_credit_limit, f.view_costs_profit, f.view_salaries, f.approve_large_expense, f.lock_month,
           f.approve_advance, f.manage_features, f.manage_fields, f.edit_field_help
    from public.role_flag f where f.role = p_from;
    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Permission change', 'app_role', v_role,
            jsonb_build_object('copied_from', p_from, 'name', v_name));
    return jsonb_build_object('status', 'applied', 'role', v_role);
exception when unique_violation then
    return jsonb_build_object('status', 'rejected', 'reason', 'a role with this name already exists');
end $$;

create or replace function public.sf_admin_set_permissions(p_role text, p_rows jsonb, p_flags jsonb, p_reason text)
returns jsonb
language plpgsql security definer set search_path = '' as $$
declare
    v_refusal text := private.owner_change_refusal(coalesce(p_reason, ''));
    v_old     jsonb;
    v_old_f   jsonb;
begin
    if v_refusal is not null then
        return jsonb_build_object('status', 'rejected', 'reason', v_refusal);
    end if;
    if p_role = 'owner' then
        return jsonb_build_object('status', 'rejected', 'reason', 'the Owner role cannot be changed');
    end if;
    perform 1 from public.app_role r where r.role = p_role and r.active for update;
    if not found then
        return jsonb_build_object('status', 'rejected', 'reason', 'no such role');
    end if;
    if exists (select 1 from jsonb_to_recordset(p_rows) as x(sub_menu text)
               where not exists (select 1 from public.permission_item i where i.sub_menu = x.sub_menu))
       or exists (select 1 from jsonb_object_keys(p_flags) k where k not in (
               'override_credit_limit', 'view_costs_profit', 'view_salaries', 'approve_large_expense', 'lock_month',
               'approve_advance', 'manage_features', 'manage_fields', 'edit_field_help'))
    then
        return jsonb_build_object('status', 'rejected', 'reason', 'unknown permission');
    end if;

    select coalesce(jsonb_agg(to_jsonb(p) - 'role' - 'is_setting' order by p.sub_menu), '[]'::jsonb) into v_old
    from public.role_permission p
    where p.role = p_role and p.sub_menu in (select x.sub_menu from jsonb_to_recordset(p_rows) as x(sub_menu text));
    select to_jsonb(f) - 'role' into v_old_f from public.role_flag f where f.role = p_role;

    insert into public.role_permission as p (role, sub_menu, can_view, can_add, can_edit, can_cancel)
    select p_role, x.sub_menu, x.can_view, x.can_add, x.can_edit, x.can_cancel
    from jsonb_to_recordset(p_rows)
        as x(sub_menu text, can_view boolean, can_add boolean, can_edit boolean, can_cancel boolean)
    on conflict (role, sub_menu) do update
        set can_view = excluded.can_view, can_add = excluded.can_add,
            can_edit = excluded.can_edit, can_cancel = excluded.can_cancel;

    insert into public.role_flag (role) values (p_role) on conflict (role) do nothing;
    update public.role_flag f set
        override_credit_limit = coalesce((p_flags ->> 'override_credit_limit')::boolean, f.override_credit_limit),
        view_costs_profit     = coalesce((p_flags ->> 'view_costs_profit')::boolean, f.view_costs_profit),
        view_salaries         = coalesce((p_flags ->> 'view_salaries')::boolean, f.view_salaries),
        approve_large_expense = coalesce((p_flags ->> 'approve_large_expense')::boolean, f.approve_large_expense),
        lock_month            = coalesce((p_flags ->> 'lock_month')::boolean, f.lock_month),
        approve_advance       = coalesce((p_flags ->> 'approve_advance')::boolean, f.approve_advance),
        manage_features       = coalesce((p_flags ->> 'manage_features')::boolean, f.manage_features),
        manage_fields         = coalesce((p_flags ->> 'manage_fields')::boolean, f.manage_fields),
        edit_field_help       = coalesce((p_flags ->> 'edit_field_help')::boolean, f.edit_field_help)
    where f.role = p_role;

    insert into public.audit_log (user_id, action, entity, entity_id, detail)
    values ((select auth.uid()), 'Permission change', 'app_role', p_role,
            jsonb_build_object('old', v_old, 'new', p_rows, 'old_flags', v_old_f, 'new_flags', p_flags,
                               'reason', btrim(p_reason)));
    return jsonb_build_object('status', 'applied');
exception when not_null_violation or invalid_text_representation then
    return jsonb_build_object('status', 'rejected', 'reason', 'every permission needs true or false');
end $$;
