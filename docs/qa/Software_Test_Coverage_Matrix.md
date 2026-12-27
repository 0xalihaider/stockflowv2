# StockFlow test coverage matrix

Date: 27-12-2026. Working tree on `phase-3-6` (base `8810ced`, uncommitted changes).
Generated from a traced test run, a server SQL run with an insert trigger, and an edit/cancel sweep.

## How to read

- **App create / edit / cancel**: successful calls made by the automated Python tests (count). Fixtures inflate create counts; only zero versus non-zero is meaningful.
- **Refused**: calls the app rejected during tests (validation, permission, dependency).
- **Server**: the entry type was inserted or updated on a throwaway PostgreSQL by the SQL tests.
- **Sweep**: saved entries re-saved unchanged, then cancelled, with net books compared. `edit 1/5` means 4 of 5 were refused or failed, mostly because later entries use them. Zero successes means the operation is refused by design or every sample had a later use. Two types failed an invariant: Stock Adjustment (BUG-13) and Final Settlement (BUG-14).
- No entry type was tested by a person clicking through the screen, or against the real Supabase server.

## 1. Entry types (53)

| Entry | Code | App create | App edit | App cancel | Refused | Server | Sweep |
|---|---|---|---|---|---|---|---|
| Bora Entry | `bora_entry` | 657 | 23 | 11 | 144 | posted | edit 4/58 / cancel 4/58 |
| Sizing Input | `sizing_input` | 379 | 2 | 6 | 65 | posted | edit 0/62 / cancel 0/62 |
| Sizing Output | `sizing_output` | 368 | 5 | 4 | 77 | posted | edit 4/62 / cancel 4/62 |
| Client Beams | `client_beams` | 71 | 1 | 2 | 32 | posted | edit 0/16 / cancel 0/16 |
| Beam Loading | `beam_loading` | 445 | 1 | 3 | 44 | posted | edit 4/72 / cancel 4/72 |
| Beam Finished | `beam_finish` | 93 | 1 | 6 | 17 | posted | edit 4/4 / cancel 4/4 |
| Daily Production | `production` | 598 | 3 | 5 | 58 | posted | edit 4/4 / cancel 1/48 |
| Doffing | `doffing` | 373 | 4 | 7 | 61 | posted | edit 4/4 / cancel 4/4 |
| Loom Status | `loom_state` | 72 | 1 | 2 | 48 | posted | not run |
| Job Work Order | `job_order` | 78 | 11 | 2 | 48 | posted | edit 4/4 / cancel 2/21 |
| Make Payment | `payment` | 19 | 2 | 4 | 32 | posted | edit 0/3 / cancel 0/3 |
| Job Work Delivery | `job_work_delivery` | 61 | **none** | 3 | 14 | posted | edit 4/4 / cancel 4/4 |
| Waste Sale | `waste_sale` | 46 | 2 | 5 | 26 | posted | not run |
| Stock Adjustment | `stock_adjustment` | 50 | 1 | 1 | 20 | posted | edit 3/4 / cancel 3/4 |
| Debit Note | `debit_note` | **none** | **none** | **none** | 2 | posted | edit 0/1 / cancel 0/1 |
| Earning Adjustment | `earning_adjustment` | 45 | **none** | **none** | 13 | posted | edit 4/4 / cancel 4/4 |
| Attendance | `attendance` | 41 | **none** | **none** | 16 | posted | edit 3/4 / cancel 4/4 |
| Advance / Loan | `advance` | 67 | **none** | 2 | 18 | posted | edit 4/9 / cancel 4/9 |
| Advance Write-off | `advance_write_off` | 38 | **none** | **none** | 7 | posted | edit 1/1 / cancel 1/1 |
| Salary Sheet | `salary_sheet` | 46 | **none** | 1 | 14 | posted | edit 4/4 / cancel 4/4 |
| Contract Pay Sheet | `contract_sheet` | 39 | **none** | **none** | 17 | posted | edit 2/2 / cancel 2/2 |
| Pay Worker | `pay_worker` | 49 | **none** | 3 | 12 | posted | edit 0/6 / cancel 4/4 |
| Final Settlement | `final_settlement` | 39 | **none** | **none** | 3 | posted | edit 0/2 / cancel 1/2 |
| Yarn Purchase Return | `yarn_return` | 44 | 1 | 2 | 22 | posted | edit 4/4 / cancel 4/4 |
| Direct Beam Receipt | `direct_beam` | 44 | **none** | 2 | 12 | posted | edit 4/4 / cancel 4/4 |
| Beam Transfer | `beam_transfer` | 40 | **none** | 3 | 9 | posted | not run |
| Bana Issue to Loom | `bana_issue` | 39 | 1 | 2 | 10 | posted | edit 1/1 / cancel 1/1 |
| Client Yarn Return | `client_yarn_return` | 40 | **none** | 1 | 2 | posted | edit 0/2 / cancel 0/2 |
| Send for Processing | `process_issue` | 78 | 1 | 2 | 25 | posted | edit 3/14 / cancel 3/14 |
| Receive from Processing | `process_receipt` | 74 | 1 | 3 | 27 | posted | edit 4/4 / cancel 4/4 |
| In-house Packing | `inhouse_packing` | 50 | 1 | 3 | 22 | posted | not run |
| Unpack / Re-process | `unpack` | 44 | **none** | 2 | 16 | posted | not run |
| Waste Disposal | `waste_disposal` | 58 | **none** | 2 | 26 | posted | edit 4/4 / cancel 4/4 |
| Than Tools | `than_tool` | 44 | 2 | 2 | 15 | posted | edit 2/3 / cancel 3/3 |
| Yarn Use Change | `use_change` | 39 | **none** | **none** | 15 | posted | edit 2/2 / cancel 2/2 |
| Opening Yarn | `opening_yarn` | 128 | **none** | **none** | 7 | posted | edit 4/4 / cancel 4/4 |
| Opening Beams | `opening_beams` | 38 | **none** | **none** | 7 | posted | edit 0/1 / cancel 0/1 |
| Opening Grey Cloth | `opening_than` | 134 | **none** | **none** | 7 | posted | edit 4/25 / cancel 4/25 |
| Opening Printed, Packed and Fents | `opening_lot` | 221 | **none** | **none** | 7 | posted | edit 4/8 / cancel 4/8 |
| Opening Waste | `opening_waste` | 130 | **none** | **none** | 9 | posted | edit 4/4 / cancel 4/4 |
| Sales Invoice | `sales_invoice` | 103 | 3 | 4 | 40 | posted | edit 4/24 / cancel 4/24 |
| Other Sales | `other_sale` | 55 | 2 | 5 | 20 | posted | edit 4/4 / cancel 4/4 |
| Dispatch Gatepass | `dispatch_gatepass` | 73 | **none** | 2 | 22 | posted | edit 4/5 / cancel 4/5 |
| Left Gate | `gate_left` | 44 | **none** | 1 | 13 | posted | edit 0/6 / cancel 4/4 |
| Sales Return | `sales_return` | 60 | **none** | 2 | 10 | posted | edit 4/4 / cancel 4/4 |
| Purchase Bill | `purchase_bill` | 67 | 1 | 2 | 21 | posted | edit 4/4 / cancel 4/4 |
| Receive Payment | `receipt` | 89 | 1 | 2 | 16 | posted | edit 4/4 / cancel 4/4 |
| Cheque Status | `cheque_status` | 54 | **none** | 2 | 14 | posted | edit 0/8 / cancel 4/7 |
| Manual Ledger Entry | `ledger_entry` | 39 | **none** | 1 | 10 | posted | edit 1/1 / cancel 1/1 |
| Account Transfer | `account_transfer` | 40 | 1 | 2 | 14 | posted | edit 1/1 / cancel 1/1 |
| Daily Cash Closing | `cash_closing` | 41 | **none** | 2 | 14 | posted | edit 2/2 / cancel 2/2 |
| Expense | `expense` | 75 | 3 | 4 | 19 | posted | edit 4/4 / cancel 4/4 |
| Lock Month | `month_lock` | 43 | **none** | **none** | 6 | posted | edit 0/3 / cancel 0/3 |

**No successful edit in any app test (28):** Job Work Delivery, Debit Note, Earning Adjustment, Attendance, Advance / Loan, Advance Write-off, Salary Sheet, Contract Pay Sheet, Pay Worker, Final Settlement, Direct Beam Receipt, Beam Transfer, Client Yarn Return, Unpack / Re-process, Waste Disposal, Yarn Use Change, Opening Yarn, Opening Beams, Opening Grey Cloth, Opening Printed, Packed and Fents, Opening Waste, Dispatch Gatepass, Left Gate, Sales Return, Cheque Status, Manual Ledger Entry, Daily Cash Closing, Lock Month.

**No successful cancel in any app test (13):** Debit Note, Earning Adjustment, Attendance, Advance Write-off, Contract Pay Sheet, Final Settlement, Yarn Use Change, Opening Yarn, Opening Beams, Opening Grey Cloth, Opening Printed, Packed and Fents, Opening Waste, Lock Month.

Some types are cancel-only by design (Cheque Status, Debit Note through its parent).

## 2. Masters

| Master | Create | Update | Deactivate | Refused |
|---|---|---|---|---|
| quality | 684 | **none** | **none** | 9 |
| employee | 855 | 6 | 3 | 9 |
| loom | 780 | 82 | **none** | 7 |
| process_type | 39 | **none** | **none** | 1 |
| design | 44 | **none** | **none** | **none** |
| packing_spec | 63 | **none** | **none** | 1 |
| expense_head | 98 | 1 | 1 | 3 |
| account | 766 | **none** | **none** | 2 |
| list_item | 9 | 11 | 5 | 24 |
| rate_card | 693 | **none** | **none** | 1 |

Party is traced under its own service and is covered by `tests/test_party_master.py`.

## 3. Source files: line and branch coverage

Total 89.4% (19,339 statements, 5,540 branches). The one hanging test was excluded. Coverage shows that code ran, not that its result was checked.

| File | Coverage | Unrun lines and branches |
|---|---|---|
| `src/stockflow/__main__.py` | 0% | 18 |
| `src/stockflow/ui/pages/final_settlement.py` | 25% | 41 |
| `src/stockflow/logging_setup.py` | 32% | 13 |
| `src/stockflow/sync/runner.py` | 32% | 15 |
| `src/stockflow/ui/brand.py` | 36% | 30 |
| `src/stockflow/app.py` | 37% | 91 |
| `src/stockflow/ui/pages/placeholder.py` | 44% | 5 |
| `src/stockflow/ui/row_hover.py` | 63% | 17 |
| `src/stockflow/ui/pages/field_help.py` | 65% | 77 |
| `src/stockflow/ui/pages/audit_log.py` | 66% | 38 |
| `src/stockflow/services/ops/processing.py` | 73% | 61 |
| `src/stockflow/config.py` | 75% | 26 |
| `src/stockflow/ui/pages/pay_worker.py` | 76% | 47 |
| `src/stockflow/branding.py` | 77% | 14 |
| `src/stockflow/ui/challan.py` | 78% | 32 |
| `src/stockflow/services/ops/packing.py` | 79% | 53 |
| `src/stockflow/ui/pages/attendance.py` | 79% | 14 |
| `src/stockflow/services/ops/contract_sheet.py` | 79% | 47 |
| `src/stockflow/ui/pages/processor_stock.py` | 79% | 20 |
| `src/stockflow/ui/responsive.py` | 79% | 31 |
| `src/stockflow/services/audit_log.py` | 81% | 15 |
| `src/stockflow/services/ops/earnings.py` | 81% | 81 |
| `src/stockflow/infrastructure/supabase_gateway.py` | 81% | 60 |
| `src/stockflow/ui/pages/operations.py` | 82% | 216 |
| `src/stockflow/services/ops/salary_sheet.py` | 82% | 38 |
| `src/stockflow/services/backup.py` | 82% | 22 |
| `src/stockflow/services/ops/final_cost.py` | 82% | 22 |
| `src/stockflow/services/ops/final_settlement.py` | 82% | 30 |
| `src/stockflow/ui/pages/finance.py` | 83% | 68 |
| `src/stockflow/infrastructure/db/migrations.py` | 83% | 13 |
| `src/stockflow/ui/list_export.py` | 83% | 19 |
| `src/stockflow/domain/settings.py` | 83% | 26 |
| `src/stockflow/ui/pages/production.py` | 83% | 31 |
| `src/stockflow/services/ops/unpack.py` | 84% | 29 |
| `src/stockflow/services/ops/receipt.py` | 84% | 60 |
| `src/stockflow/ui/pages/integrity_check.py` | 84% | 22 |
| `src/stockflow/ui/pages/dashboard.py` | 84% | 21 |

All other files are at 85% or higher.

## 4. Test files

| Test file | Cases | Failed | Skipped |
|---|---|---|---|
| `test_accept_corner` | 5 | 0 | 0 |
| `test_accept_iv` | 24 | 0 | 0 |
| `test_accept_ms` | 27 | 0 | 0 |
| `test_accept_op` | 16 | 0 | 0 |
| `test_accept_pc` | 23 | 0 | 0 |
| `test_accept_pf` | 17 | 0 | 0 |
| `test_accept_py` | 41 | 0 | 0 |
| `test_accept_py_pages` | 7 | 0 | 0 |
| `test_accept_s10` | 12 | 0 | 0 |
| `test_accept_s11` | 13 | 0 | 0 |
| `test_accept_s12` | 14 | 0 | 0 |
| `test_accept_s7` | 33 | 0 | 0 |
| `test_accept_s8` | 29 | 0 | 0 |
| `test_approval` | 7 | 0 | 0 |
| `test_approval_requests` | 16 | 0 | 0 |
| `test_attach_photo` | 3 | 0 | 0 |
| `test_audit_v3` | 7 | 0 | 0 |
| `test_auth_service` | 8 | 0 | 0 |
| `test_beam_finished_v3` | 18 | 0 | 0 |
| `test_beam_loading_v3` | 9 | 0 | 0 |
| `test_books` | 22 | 0 | 0 |
| `test_bora_v3` | 10 | 0 | 0 |
| `test_branding` | 8 | 0 | 0 |
| `test_conflicts` | 9 | 0 | 0 |
| `test_conflicts_screen` | 4 | 0 | 0 |
| `test_convergence` | 3 | 0 | 0 |
| `test_cost_privacy` | 2 | 0 | 0 |
| `test_database` | 6 | 0 | 0 |
| `test_deactivated_elsewhere` | 1 | 0 | 0 |
| `test_debit_note` | 14 | 0 | 0 |
| `test_dependencies` | 3 | 0 | 0 |
| `test_detail_view` | 13 | 0 | 0 |
| `test_detail_view_all` | 27 | 0 | 0 |
| `test_doffing_v3` | 17 | 3 | 0 |
| `test_duplicates` | 6 | 0 | 0 |
| `test_every_screen` | 9 | 0 | 0 |
| `test_fault_kill` | 3 | 0 | 0 |
| `test_feature_guard` | 14 | 0 | 0 |
| `test_feature_page` | 13 | 0 | 0 |
| `test_features` | 20 | 0 | 0 |
| `test_field_enforcement` | 10 | 0 | 0 |
| `test_field_forms` | 9 | 0 | 0 |
| `test_field_help` | 17 | 0 | 0 |
| `test_field_help_ui` | 15 | 0 | 0 |
| `test_field_server` | 7 | 0 | 0 |
| `test_field_visibility` | 27 | 0 | 0 |
| `test_field_visibility_page` | 12 | 0 | 0 |
| `test_forms` | 5 | 0 | 0 |
| `test_formulas` | 63 | 0 | 0 |
| `test_gateway` | 38 | 0 | 1 |
| `test_golden` | 8 | 0 | 1 |
| `test_images` | 7 | 0 | 0 |
| `test_integrity` | 38 | 0 | 0 |
| `test_inventory` | 11 | 0 | 0 |
| `test_inventory_pages` | 8 | 0 | 0 |
| `test_inventory_reconciliation` | 5 | 0 | 0 |
| `test_job_work_v3` | 10 | 0 | 0 |
| `test_legacy_gatepasses` | 4 | 0 | 0 |
| `test_legacy_waste_sale` | 6 | 0 | 0 |
| `test_list_view` | 15 | 1 | 0 |
| `test_lists` | 21 | 0 | 0 |
| `test_lists_page` | 7 | 0 | 0 |
| `test_loom_board` | 10 | 0 | 0 |
| `test_loom_status` | 14 | 0 | 0 |
| `test_looms_v3` | 11 | 0 | 0 |
| `test_master_pages` | 16 | 0 | 0 |
| `test_masters` | 24 | 0 | 0 |
| `test_money_and_config` | 7 | 0 | 0 |
| `test_no_secrets` | 2 | 0 | 0 |
| `test_number_series` | 24 | 0 | 0 |
| `test_offline_login` | 6 | 0 | 0 |
| `test_offline_sync` | 13 | 0 | 0 |
| `test_operation_pages` | 24 | 0 | 0 |
| `test_ops_delivery` | 6 | 0 | 0 |
| `test_ops_inventory` | 7 | 0 | 0 |
| `test_ops_production` | 14 | 0 | 0 |
| `test_ops_purchase` | 16 | 0 | 0 |
| `test_ops_rules` | 39 | 1 | 0 |
| `test_ops_sync` | 8 | 0 | 0 |
| `test_outbox_author` | 5 | 0 | 0 |
| `test_parity_sql` | 1 | 0 | 0 |
| `test_party_master` | 28 | 0 | 0 |
| `test_pc_duties` | 11 | 0 | 0 |
| `test_permission_matrix` | 544 | 0 | 99 |
| `test_permission_migration` | 2 | 0 | 0 |
| `test_permission_service` | 10 | 0 | 0 |
| `test_permission_ui` | 11 | 0 | 0 |
| `test_permissions` | 30 | 0 | 0 |
| `test_posting` | 13 | 0 | 0 |
| `test_production_v3` | 11 | 0 | 0 |
| `test_pull` | 4 | 0 | 0 |
| `test_pull_books` | 2 | 0 | 0 |
| `test_reconciliation` | 9 | 0 | 0 |
| `test_release` | 9 | 0 | 1 |
| `test_roles_page` | 10 | 0 | 0 |
| `test_settings` | 37 | 0 | 0 |
| `test_sign_in_ui` | 10 | 0 | 0 |
| `test_sizing_output_v3` | 8 | 0 | 0 |
| `test_sizing_v3` | 10 | 0 | 0 |
| `test_stock_movements` | 41 | 0 | 0 |
| `test_sync_worker` | 11 | 0 | 0 |
| `test_two_pcs` | 2 | 0 | 0 |
| `test_ui_smoke` | 4 | 0 | 0 |
| `test_upload_author` | 6 | 0 | 0 |
| `test_uploads` | 13 | 0 | 0 |
| `test_users_page` | 9 | 0 | 0 |
| `test_weaving_bridges` | 15 | 0 | 0 |
| `test_widget_cleanup` | 1 | 0 | 0 |
| `test_worker_ledger` | 18 | 0 | 0 |

## 5. Audit areas A to H

Status words: **Passed** (runtime), **Failed** (runtime), **Source** (read in code only), **Not tested**, **Blocked**, **Decision** (needs business approval).

| Area | Item | Status | Evidence or gap |
|---|---|---|---|
| A Functional | Create | Passed | All 53 entry types and 10 masters, section 1 and 2 |
| A | Read, Detail View | Failed | `test_detail_view_all` passes, but IDs are shown (BUG-04, BUG-05) |
| A | Update | Partly tested | Many types have no edit test (section 1). BUG-02 |
| A | Delete | Passed | Nothing is deleted; cancel reverses. Gaps in section 1 |
| A | Search, filter, list | Passed | `test_list_view`, except PDF text offscreen (BUG-18). Column chooser not remembered |
| A | Add Line, multiple rows | Passed (scripted) | `test_forms`, `test_operation_pages`. Not clicked by a person |
| A | Dropdowns | Passed (scripted) | BUG-16 (free looms use today's state) |
| A | Save and cancel on screen | Failed | BUG-07: unexpected errors are not shown |
| B Validation | Required, type, negative, NaN, tiny | Passed | Probes: NaN, -5 and 1e-9 refused |
| B | Very large values | Failed | BUG-06 |
| B | Duplicates | Failed / Decision | BUG-01 (invoice). Party names accept duplicates (DEC-09). Lot, beam, loom numbers refused |
| B | Maximum values | Failed / Decision | Wastage 500%, loom efficiency 900% accepted (BUG-06, DEC-10) |
| B | Dates | Decision | Year 1900 and 2099 accepted; backdating before stock arrived accepted (DEC-07, DEC-08) |
| B | Dependent fields | Passed | Existing tests; quality range warnings present |
| C Business logic | F-01 to F-50 formulas | Passed | `test_formulas` against the PRD oracle |
| C | Stock movements, balances | Failed | BUG-02, BUG-03, BUG-08 to BUG-11, BUG-13 |
| C | Books after edit and cancel | **Failed** | BUG-13 (stock at processor), BUG-14 (inactive worker with a balance). No other failure in the sweep |
| C | Golden scenario | Passed | `test_golden` |
| C | Cost per meter, month lock | Passed in tests | Provisional cost from an earlier month is new and uncommitted (DEC-11) |
| D Database | Migrations local and server | Passed | 109 server files applied on an empty database; `test_database` |
| D | Upgrade of existing data | Partly tested | `stock_upgrade_check` passed. No upgrade of a real installed database |
| D | Rollback, atomic save | Passed | `test_posting`, `test_fault_kill` |
| D | Foreign keys, ownership | Failed | BUG-03 (owner of opening waste) |
| E Integration | Operations, Processing, Inventory, Sales, Finance | Passed | Golden scenario and reconciliation tests |
| E | App and server produce the same result | Passed locally | `zz_parity_test.sql`. Not proved for the newest weaving rules |
| E | Real server sync | **Not tested** | No entry has ever been uploaded to the real server |
| F Permissions | Owner, Manager, Accountant, Viewer in app | Passed | `test_permission_matrix` (99 skips are rows where the role may add) |
| F | Server enforcement | Passed | `zz_permission_matrix_test.sql`, `permissions_test.sql`; no table without RLS; no direct write grants |
| F | Custom roles, hidden fields | Passed in tests / Decision | PD-91 open. Field Visibility gaps listed in STATUS |
| F | Sign-in limiter | Failed | BUG-12 |
| F | 2 tests needing staging | Blocked | No staging project |
| G Output | PDF, challan, statement | Passed (file made) | Content not compared with a signed sample |
| G | Real printer, label printer | **Not tested** | No hardware |
| G | Uploads (photos, logo) | Passed in tests | Not against real Storage |
| G | Export, help import | Passed in tests | Importing an old help sheet overwrites newer edits (BUG-21) |
| H Performance | Startup, 40 saves, stock, integrity | Passed | 0.24 s, 0.33 s, 0.01 s, 0.09 s on this PC |
| H | 1,000 more saves | Measured | 6.80 s, no budget defined |
| H | 50,000 movements | Not rerun | Earlier figure 30 s, on the UI thread (BUG-19) |
| H | Reports after months are locked | Not tested | Cost lookup timed only with no locked month (0.008 s per 1,000 thans) |
| H | Concurrent users | Partly tested | Server lock scripts and `test_two_pcs` passed. No two real PCs |
| H | Empty database, bad state | Passed | `test_every_screen`, `test_ui_smoke` |
| Platform | Windows installer, clean Windows, clean Linux | **Not tested** | CI has never built this code |
