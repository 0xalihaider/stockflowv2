# Permission matrix (built-in roles)

!!! note "Generated page"

    Written by `tools/docs_reference.py` from `domain/permissions.py`. Do not edit it by hand.


Letters: **V** view, **A** add, **E** edit, **C** cancel. `(setting)` means off until the Owner switches it on. These are the shipped defaults; the Owner can change roles.

## Screens and actions

| Row | Permission keys | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- | --- |
| Dashboard: operations cards | `dashboard` | V | V | V | V |
| Dashboard: money cards | `dashboard.money_cards` | V | V (setting) | V | V (setting) |
| Dashboard: cost, salary, worker cards | `dashboard.cost_cards` | V | no access | V | no access |
| Operations: all sub-menus | `operations.bora_entry`, `operations.purchase_return`, `operations.sizing_input`, `operations.sizing_output`, `operations.direct_beam_receipt`, `operations.beam_loading`, `operations.daily_production`, `operations.doffing`, `operations.loom_status`, `operations.job_work_orders` | A V E C | A V | V | V |
| Processing: all sub-menus | `processing.process_issue`, `processing.process_receipt`, `processing.inhouse_packing`, `processing.unpack`, `processing.processor_stock` | A V E C | A V | V | V |
| Inventory: views | `inventory.stock_summary`, `inventory.yarn_stock`, `inventory.beam_stock`, `inventory.grey_cloth_stock`, `inventory.movement_history` | V | V | V | V |
| Inventory: Than Tools, Yarn Use Change | `inventory.than_tools`, `inventory.yarn_use_change` | A V E C | A V | V | no access |
| Inventory: Stock Adjustment, Opening Stock | `inventory.stock_adjustment`, `inventory.opening_stock` | A V E C | no access | V | no access |
| Inventory: Waste Disposal | `inventory.waste` | A V E C | A V | A V E | V |
| Sales: Invoice, Return, Job Work Delivery, Other Sales | `sales.invoice`, `sales.return`, `sales.job_work_delivery`, `sales.other_sales` | A V E C | A V | V | V |
| Sales: Dispatch Gatepass | `sales.dispatch_gatepass` | A V E C | A V | V | V |
| Sales: override credit limit | — | Yes | No | No | No |
| Finance: Payables, Receivables, Ledger (view) | `finance.payables`, `finance.receivables`, `finance.party_ledger` | V | V (setting) | V | V (setting) |
| Finance: Make / Receive Payment | `finance.make_payment`, `finance.receive_payment` | A V E C | A V (setting) | A V E | no access |
| Finance: Cheques, Cash and Bank, Expenses, Cost Sheet, Manual ledger | — | as v2 | as v2 | as v2 | as v2 |
| Payroll: Employees (names, jobs, looms) | `masters.employees` | A V E | V | A V E | no access |
| Payroll: pay rates, earnings, advances, sheets, Pay Worker, Worker Ledger | `payroll.earnings`, `payroll.advances`, `payroll.salary_sheet`, `payroll.contract_sheet`, `payroll.pay_worker`, `payroll.worker_ledger` | A V E C | — (setting) | A V E | no access |
| Payroll: Contract Rate Card | `payroll.rate_card` | A V E | no access | V | no access |
| Masters: Parties, Qualities, Looms, Process Types, Designs | `masters.parties`, `masters.qualities`, `masters.looms`, `masters.process_types` | A V E | A V | V | V |
| Masters: credit limits, rates | `masters.credit_limits` | E | no access | no access | no access |
| Reports: production, stock, wastage, processing | `reports.production`, `reports.stock`, `reports.wastage`, `reports.processing` | V | V | V | V |
| Reports: finance | `reports.finance` | V | — (setting) | V | — (setting) |
| Reports: payroll, cost and profit | `reports.payroll`, `reports.cost_profit` | V | no access | V | no access |
| Admin: Users, Roles, Field Visibility, Feature Control, Field Help, Settings | `admin.users`, `admin.roles`, `admin.field_visibility`, `admin.feature_control`, `admin.field_help`, `admin.settings` | A V E | no access | no access | no access |
| Admin: Audit Log, Integrity Check | `admin.audit_log`, `admin.integrity_check` | V | no access | V | no access |
| Finance: Cheque Register status | `finance.cheque_register` | A V E | V | A V E | V |
| Finance: Payment Invoices | `finance.payment_invoices` | A V E C | A V | A V E | no access |
| Finance: Payment Approval | `finance.payment_approval` | V E | no access | no access | no access |
| Finance: Cash and Bank Book | `finance.cash_bank_book` | A V E C | no access | A V E C | no access |
| Finance: Daily Expenses | `finance.daily_expenses` | A V E C | A V | A V E | V |
| Finance: Monthly Cost Sheet | `finance.cost_sheet` | A V | no access | V | no access |
| Finance: Purchase Bill | `finance.payables` | A V E C | no access | A V E C | no access |
| Finance: Manual ledger entry | `finance.manual_ledger` | A V E C | no access | A V | no access |
| Masters: Expense Heads, Accounts (dropped from v3) | `masters.expense_heads`, `masters.accounts` | A V E | no access | A V E | no access |
| Sales: Gatepass Register | `sales.gatepass_register` | V | no access | no access | no access |
| Payroll: Attendance | `payroll.attendance` | A V E C | no access | no access | no access |
| Masters: Lists | `masters.lists` | A V E | no access | no access | no access |

## Permission flags

| Flag | Owner | Manager | Accountant | Viewer |
| --- | --- | --- | --- | --- |
| `override_credit_limit` | yes | no | no | no |
| `view_costs_profit` | yes | no | yes | no |
| `view_salaries` | yes | no | yes | no |
| `approve_large_expense` | yes | no | no | no |
| `lock_month` | yes | no | no | no |
| `approve_advance` | yes | no | no | no |
| `manage_features` | yes | no | no | no |
| `manage_fields` | yes | no | no | no |
| `edit_field_help` | yes | no | no | no |
