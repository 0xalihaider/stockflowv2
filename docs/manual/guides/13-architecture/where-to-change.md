# Where to change a feature

Find what you want to change, then open the files. A change that saves something almost always needs **both** the PC side and
the server side.

| I want to change | On the PC (`src/stockflow/`) | On the server | Tests to run first |
| --- | --- | --- | --- |
| The menu or a screen's place | `domain/menu.py`, `ui/main_window.py` | Permission row if the key is new | `tests/test_every_screen.py` |
| Fields on an Operations, Processing or Sales form | `ui/pages/operations.py` | See the next row | `tests/test_operation_pages.py` |
| Fields on a Finance form | `ui/pages/finance.py` | See the next row | `tests/test_accept_pf.py` |
| The rules or calculation of an entry | The type's class in `services/ops/` | New migration with its `private.doc_...` function | `tests/test_ops_rules.py`, `tests/test_parity_sql.py` |
| How every entry is saved | `services/ops/service.py` | `sf_save_document` | `tests/test_ops_sync.py` |
| How the books are written | `services/posting.py`, `services/books.py` | `private.post_movement`, `private.post_ledger` and so on | `tests/test_posting.py`, `tests/test_books.py` |
| A formula | `domain/formulas.py` | The same formula in SQL | `tests/test_formulas.py` and the formula oracle |
| A master (party, quality, loom ...) | `services/masters.py` or `services/party_service.py`; `ui/pages/master_page.py` | `sf_upsert_...` and `sf_pull_...` | `tests/test_masters.py` |
| A stock list | `services/inventory/stock.py`, `services/inventory/cloth.py`, `ui/pages/stock_page.py` | Nothing | `tests/test_inventory.py` |
| A report | `services/reports/` | Nothing | `tests/test_every_screen.py` |
| A dashboard card | `services/dashboard.py`, `ui/pages/dashboard.py` | Nothing | `tests/test_every_screen.py` |
| Payroll | `services/ops/` (`earnings.py`, `contract_sheet.py`, `salary_sheet.py`, `pay_worker.py`), `domain/pay.py` | `private.doc_...` | `tests/test_worker_ledger.py` |
| A permission | `domain/permissions.py` | New migration; run `tools/gen_permission_sql.py` | `tests/test_permission_matrix.py` |
| Which fields can be hidden | `domain/fields.py`, `services/field_service.py` | `field_def` rows | `tests/test_fields.py` |
| Help texts | `domain/field_help.py` | Nothing: the Owner's changes sync | `tools/check_help_text.py` |
| A feature switch | `domain/features.py`, `services/feature_service.py` | `private.doc_feature`, `private.feature_on` | `tests/test_features.py` |
| A setting | `domain/settings.py`, `ui/pages/settings.py` | `private.setting_ok` | `tests/test_settings.py` |
| Entry numbers | `services/number_series.py`, prefixes in `domain/settings.py` | Unique index on the number | `tests/test_number_series.py` |
| Sync, retries, conflicts | `sync/`, `services/conflict_service.py`, `services/book_sync.py` | `sf_pull_...`, `private.claim_doc` | `tests/test_offline_sync.py`, `tests/test_conflicts.py` |
| Photos | `infrastructure/images.py`, `sync/uploads.py`, `services/receipts.py` | `private.attachment_kind` | `tests/test_uploads.py` |
| Sign-in | `services/auth_service.py`, `services/offline_login.py`, `infrastructure/supabase_gateway.py` | `sf_my_profile`, `supabase/functions/name-sign-in/` | `tests/test_auth_service.py` |
| Users and roles | `services/user_admin_service.py`, `ui/pages/users.py`, `ui/pages/roles.py` | `sf_admin_...`, `supabase/functions/admin-users/` | `tests/test_users_page.py` |
| Integrity Check | `services/reconciliation.py` | `private.run_integrity` | `tests/test_integrity.py` |
| Audit Log | `services/audit_log.py` | `sf_audit_log` | `tests/test_audit_v3.py` |
| Lists, filters, export, print | `ui/list_view.py`, `ui/list_export.py` | Nothing | `tests/test_list_view.py` |
| The detail window | `services/detail_service.py`, `ui/pages/detail_view.py` | Nothing | `tests/test_detail_view.py` |
| Form sections and required marks | `ui/pages/master_layout.py`, `ui/pages/document_layout.py` | Nothing | `tests/test_master_layout.py`, `tests/test_ui_document_layout.py` |
| Colours, logo, name | `public/branding.json`, `ui/theme.py`, `ui/brand.py` | Nothing | `tests/test_branding.py` |
| Backup and restore | `services/backup.py` | Nothing | `tests/test_release.py` |
| Installer and uninstaller | `packaging/`, `services/uninstall.py` | Nothing | `tests/test_uninstall.py` |

## Important files

| File | Responsibility |
| --- | --- |
| `app.py` | Start-up order, single instance, unexpected errors, command-line actions |
| `services/ops/service.py` | `DocumentService`: save, edit, cancel, approve; `TYPES`: all document types |
| `services/ops/base.py` | What a document type must provide, and shared checks |
| `services/posting.py` | Writes and reverses book lines with ids that the server can work out too |
| `services/masters.py` | One description per master; common save, list and sync |
| `domain/permissions.py` | The permission table of the built-in roles |
| `domain/fields.py` | Every field key and its hiding rules |
| `sync/worker.py` | The sync loop; `APPLIERS` and `STREAMS` list everything that is sent and downloaded |
| `infrastructure/supabase_gateway.py` | The only file that uses the Supabase library; turns network errors into program errors |
| `ui/pages/document_page.py` | The common form and list of all entries |
| `supabase/migrations/` | The complete server. The **latest** file that defines a function is the one in force |

!!! tip "Finding the current version of a server function"

    Search all migrations for `function private.doc_bora_entry` and open the last file in the result. Earlier ones are history.

The [Technical Mapping](../../registers/technical-mapping.md) lists classes and line numbers for each screen.

## Source and verification

- `src/stockflow/domain/menu.py`: `MENU`
- `src/stockflow/services/ops/service.py`: `TYPES`, `DocumentService`
- `src/stockflow/sync/worker.py`: `APPLIERS`, `STREAMS`
- **Verified**: every test file and path in the tables exists. The choice of the first tests is a recommendation.
