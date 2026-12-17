# StockFlow Roadmap

The single source of progress from the starter to a production release. Requirements: `docs/prd/StockFlow-PRD-v2.md` (it wins every conflict). Open items: `OPEN_QUESTIONS.md`.

## How to use this file

- **Status:** TODO, IN PROGRESS, DONE, or BLOCKED (OQ/PD/EQ id). DONE only when "Done when" is proven; Evidence names files, test names or commit ids.
- **Every step also has to pass:** `uv run pytest -q`, ruff check and format, mypy, `uv run python -I tools/validate_pack.py`, and `supabase/tests` when server SQL changes.
- **Screen steps** follow `stockflow-feature-builder`, split into: data (local + server migration, RLS, RPC, pull), service (one-transaction save, applier, tests), page (UI test). Document screens add an edit/cancel step (BR-06).
- **Blocked behaviour has its own row**, so the rest of the screen can go ahead. If a new gap is found: add it to `OPEN_QUESTIONS.md`, build the most flexible version, and list it under Flexible options. Use BLOCKED only if no flexible version is possible.
- **Order change from the PRD phase list:** settings storage, number series, gatepass records and bill/allocation tables are in Phase 3 because Phases 4 and 5 need them (BR-14, BR-08, BR-22, BR-70). Their screens stay in their own phases.
- **Skills:** FB = `stockflow-feature-builder`, DE = `stockflow-domain-expert`, TI = `stockflow-transaction-integrity`, OS = `stockflow-offline-sync`, SE = `stockflow-security-engineer`, DA = `stockflow-desktop-architect`, QA = `stockflow-qa-engineer`, RE = `stockflow-release-engineer`, PE = `stockflow-performance-engineer`. Dependencies are step IDs.

## Progress summary

| Phase | Name | Done | Total | In progress | Blocked | % done |
| --- | --- | --- | --- | --- | --- | --- |
| 0 | Foundation in the starter | 17 | 17 | 0 | 0 | 100% |
| 1 | Auth and roles | 19 | 19 | 0 | 0 | 100% |
| 2 | Sync completion | 18 | 18 | 0 | 0 | 100% |
| 3 | Shared books and shared services | 0 | 15 | 0 | 0 | 0% |
| 4 | Masters (PRD Part 10) | 0 | 19 | 0 | 0 | 0% |
| 5 | Operations (PRD Part 5) | 0 | 42 | 0 | 0 | 0% |
| 6 | Inventory (PRD Part 6) | 0 | 22 | 0 | 0 | 0% |
| 7 | Sales (PRD Part 7) | 0 | 23 | 0 | 0 | 0% |
| 8 | Finance (PRD Part 8) | 0 | 60 | 0 | 0 | 0% |
| 9 | Gate (PRD Part 9) | 0 | 11 | 0 | 0 | 0% |
| 10 | Dashboard (PRD Part 4) | 0 | 9 | 0 | 0 | 0% |
| 11 | Reports (PRD Part 11) | 0 | 17 | 0 | 0 | 0% |
| 12 | Admin: Settings and Audit (PRD Part 12) | 0 | 7 | 0 | 0 | 0% |
| 13 | Golden scenario (PRD Part 13) | 0 | 6 | 0 | 0 | 0% |
| 14 | Packaging and release | 0 | 16 | 0 | 0 | 0% |
| | **Overall** | **54** | **301** | **0** | **0** | **18%** |

The release step (P14) requires every step DONE or deferred in writing by the client.

## Next 5 steps

1. **P3-01** (TODO): Settings storage and service.
2. **P3-11** (TODO): Formulas F-01 to F-35 tested against the oracle.
3. **P3-03** (TODO): Stock movement tables.
4. **P3-04** (TODO): Ledger line table.
5. **P3-05** (TODO): Account and cash line tables.

## Blocked by client

**Nothing is blocked.** On 17 Dec 2026 the project owner decided: where something is incomplete, build a flexible version that can be changed later, and offline login must work. No item below is a final client answer; each one stays open in `OPEN_QUESTIONS.md` until confirmed.

### Flexible options

"Built by default" is what the steps build; the other options must be reachable from the place named without rewriting saved data, unless marked "new work".

**Added beyond the PRD** (check these with the client): For Month on Purchase Bill (PD-09), client beam receipt (PD-15), expense approval (PD-17), User Name sign-in (PD-21), opening entry screen (PD-22), print templates (PD-23), Paid Now on Waste Sale (PD-24), job work order field (PD-25), bounce charge (PD-27), B-grade settings (PD-28), optional sales tax (OQ-08), server function for users (EQ-11), linking a dashboard-made sign-in from the Users page (EQ-11), a limit on recorded failed logins (5 per name in 15 minutes, 100 an hour) and the same 5-failure pause on User Name sign-in, and a developer-only STOCKFLOW_DEV_ROLE that the built app ignores.

| Item | Question | Built by default | Other options | Where to change | Steps |
| --- | --- | --- | --- | --- | --- |
| OQ-01 | Sizing charged per beam or per lb? | Both per beam and per lb | Either | Party / Sizing Input Rate Basis | P3-11, P5-09 |
| OQ-02 | Pick rates per meter or per yard? | Per pick per meter | Per pick per yard | Settings: pick rate unit | P3-11, P7-18, P8-50 |
| OQ-03 | How many shifts and hours? | Morning and Night, 12 h | Any shifts and hours | Settings: shifts | P5-23 |
| OQ-04 | May a Manager record payments and receipts? | Manager cannot record payments | Allow | Roles and Permissions | P1-13, P8-08 |
| OQ-05 | May the Viewer see money cards and finance reports? | Viewer sees no money cards or finance reports | Allow | Roles and Permissions | P1-13, P10-01 |
| OQ-06 | Warn or block over-limit buyers by default? | Warn | Block | Settings default; per party | P4-01 |
| OQ-07 | Share overheads by meters or picks? | By meters | By picks | Settings: overhead sharing | P8-58 |
| OQ-08 | Is GST charged on invoices? | Tax off | Single rate added on top | Settings: sales tax | P7-21 |
| OQ-09 | More than one company or location? | One company, one location; keys reserved | Multi-company later (new work) | Data model | P3-03 |
| PD-01 | Scope of the bana wastage warning | Bana warning per beam | Per entry; per period | Settings | P5-25 |
| PD-02 | Beam cost example rounds early | Full precision | See EQ-01 | Settings: rounding | applies where cited by rules |
| PD-03 | Cost Sheet example includes recipe wastage | Actual movements | None offered (field formula) | n/a | P8-54 |
| PD-04 | Than cost examples disagree | Than cost from latest Cost Sheet; blank before the first | Updated on month lock | n/a | P5-30 |
| PD-05 | Doffing weight example units | Entered weight in kg | None needed | n/a | applies where cited by rules |
| PD-06 | When is bana wastage posted to Waste? | Bana waste posted at Beam Finished | Per entry; at doffing | Settings | P5-27, P13-06 |
| PD-07 | Paid Now / Received Now for a Manager | Paid/Received Now follows payment permission | Anyone who can add the document | Settings | P5-06, P7-10 |
| PD-08 | Who sees Cost per Meter and Expenses cards? | Cards follow view_costs_profit / view_salaries | Show to more roles | Roles and Permissions | P10-08, P10-09 |
| PD-09 | Purchase Bill has no For Month field | New optional For Month field, default bill month | Change per bill | Purchase Bill | P8-57 |
| PD-10 | Month split for weaver wages | Wages by production date | By sheet date | Settings | P8-56 |
| PD-11 | Wastage on partial sizing receipts | Wastage when the order closes | Running figures shown meanwhile | n/a | P5-16 |
| PD-12 | Which overdue-block days value wins? | Party value overrides Settings | Leave party blank to use Settings | Party / Settings | P7-08 |
| PD-13 | Supplier limit warning threshold | Warn over supplier limit; extra threshold off | Set a threshold | Settings | P5-07 |
| PD-14 | Return on a paid invoice: advance or refund? | Excess becomes advance | Refund by payment | Sales Return | P7-16 |
| PD-15 | No screen to receive client beams | Client beam receipt added | Leave unused | Operations | P5-42 |
| PD-16 | Who may finish a beam or set Stopped/Repair? | Owner and Manager (Add) | Any roles | Roles and Permissions | P5-21, P5-36 |
| PD-17 | Large-expense approval flow | Warn only | Require Owner approval | Settings | P8-39 |
| PD-18 | Into Account role for cheques | Money in at Cleared, to Deposited To | Into Account kept as a note | Cheque Register | P8-18 |
| PD-19 | Meezan Bank example balances | Balances computed from lines | None needed | n/a | P13-03 |
| PD-20 | Where is the overtime factor set? | OT factor 1 | Any factor | Settings | P8-48 |
| PD-21 | User Name vs email sign-in | User Name or email | Email only | Users | P1-15 |
| PD-22 | Opening stock and opening advances | Owner-only opening entry screen | Spreadsheet import later (new work) | Inventory | P6-22 |
| PD-23 | Print layouts: invoice, gatepass, than label | Simple default templates | Client's own layouts | Print templates; label size in Settings | P5-33, P7-11, P9-11 |
| PD-24 | Waste Sale Paid Now has no fields | New optional Paid Now and account | Leave blank | Waste Sale | P6-17 |
| PD-25 | No link from Bora Entry to a job work order | New optional job work order field | Leave blank | Bora Entry, client beams | P5-41, P11-10 |
| PD-26 | Who may add purchase bills, transfers, cash closing? | Owner and Accountant may add | Any roles | Roles and Permissions | P8-03, P8-27, P8-30 |
| PD-27 | Cheque bounce charge fields and posting | Optional charge, default 0 | Any amount | Cheque Register | P8-20 |
| PD-28 | B-grade deduction switch and penalty field | B-grade deduction off | On, penalty per meter | Settings | P8-53 |
| EQ-01 | Precision and rounding | Store full precision, show 2 places | Places; round per line or total | Settings | P14-14 |
| EQ-02 | Offline document numbers | No device code (BE-0045) | Device code per PC (BE-A-0045) | Settings per PC | P3-02, P14-09 |
| EQ-03 | How many PCs write offline at once? | Several PCs offline, server re-checks | Single writing PC (same build) | Deployment | P14-09 |
| EQ-04 | Aging from invoice date or due date? | Aging from invoice date | From due date | Settings | P11-12 |
| EQ-05 | Offline credit-limit behaviour | Follow party Warn/Block, server re-checks | Block all over-limit sales offline | Settings | P7-09 |
| EQ-06 | Offline login | **Decided: offline login works**, 3 days since last online sign-in | Other day limit | Settings | P1-16 |
| EQ-07 | Local data encryption | Protected by OS user account, not encrypted | SQLCipher later (new work) | Build | P14-10 |
| EQ-08 | Backup schedule, retention, holder | Daily local backup, 30 days, plus Supabase backups | Schedule, days, folder | Settings | P14-11 |
| EQ-09 | Supported OS versions | Windows 10/11, Ubuntu 22.04+, Debian 12+ | Edit the list | Release checklist | P14-12 |
| EQ-10 | Day boundary for night shifts | Production date = shift start date | Day-start hour; edit date | Settings | P5-28 |
| EQ-11 | Server component to create users and reset passwords | In-app creation through a server function | Create in Supabase dashboard | Deployment | P1-14 |
| EQ-12 | Code-signing certificate | Unsigned with checksums | Sign when a certificate exists | Build config | P14-13 |
| PD-29 | Who holds the special flags by default? | Owner all; Accountant costs and salaries | Any role | Roles and Permissions | P1-02, P1-13 |
| PD-30 | May a custom role manage users and roles? | Owner only | Grant to other roles (new work) | Server RPCs | P1-10, P1-12 |

## Phase 0: Foundation in the starter

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P0-01 | App shell: 9 PRD modules in the sidebar, status bar sync state | Part 3 §3.1 | PERM-01 | none | DA | UI smoke test sees 9 modules and the sync counts | DONE | `src/stockflow/ui/main_window.py`; `tests/test_ui_smoke.py::test_main_window_shows_prd_modules` |
| P0-02 | Per-user paths, config file/env, secret keys refused | Part 12 §9.4 | PERM-E4 | none | RE, SE | Config tests pass | DONE | `src/stockflow/config.py`; `tests/test_money_and_config.py::test_secret_keys_are_refused`, `::test_config_refuses_service_role_from_env` |
| P0-03 | Exact decimals for money and quantities; float refused | Part 14 | FIN-E3, INV-E5 | none | DE | Money test passes | DONE | `src/stockflow/domain/money.py`; `tests/test_money_and_config.py::test_float_money_is_refused` (rounding is EQ-01) |
| P0-04 | SQLite pragmas (WAL, FULL, FKs) and one-transaction helper | ADR-0001 | SYNC-02 | none | OS | Pragma, rollback and second-writer tests pass | DONE | `src/stockflow/infrastructure/db/connection.py`; `tests/test_database.py::test_connection_pragmas`, `::test_transaction_rolls_back_on_error` |
| P0-05 | Local migration runner (numbered files, user_version, newer DB refused) | ADR-0001 | SYNC-17 | P0-04 | RE | Latest/idempotent and newer-database tests pass | DONE | `src/stockflow/infrastructure/db/migrations.py`; `tests/test_database.py::test_migrations_reach_latest_and_are_idempotent`, `::test_newer_database_is_refused` |
| P0-06 | Test the automatic backup taken before a local migration | ADR-0001 | SYNC-17 | P0-05 | RE, QA | Test upgrades a populated v1 database with a second migration and restores the backup file | DONE | `tests/test_database.py::test_upgrade_backs_up_populated_database_and_backup_restores` |
| P0-07 | Outbox and audit written in the same transaction as business rows | Part 3 §3.4 | SYNC-01, SYNC-03, BR-10 | P0-04 | OS, TI | Atomicity tests pass | DONE | `src/stockflow/sync/outbox.py`; `tests/test_offline_sync.py::test_offline_create_writes_row_outbox_and_audit_together`, `::test_failed_insert_leaves_nothing_behind` |
| P0-08 | Push sync engine: ordering, backoff, duplicate, conflict, rejection | ADR-0001 | SYNC-05, SYNC-06, SYNC-07, SYNC-08, SYNC-10 | P0-07 | OS | Engine tests with fake server pass | DONE | `src/stockflow/sync/engine.py`; `tests/test_offline_sync.py` (network, duplicate, rebase, conflict, rejection, auth tests) |
| P0-09 | Sync worker on its own QThread with its own connection | ADR-0001 | SYNC-16 | P0-08 | OS, DA | A test starts the worker thread, syncs one row with a fake gateway, emits status and shuts down cleanly | DONE | `tests/test_sync_worker.py::test_worker_syncs_on_its_own_thread_and_stops_cleanly` |
| P0-10 | Supabase gateway: sign-in, keyring session, RPC error mapping | ADR-0001 | SYNC-07, SYNC-20, PERM-E4 | P0-02 | SE, OS | Tests of the error mapping pass, and sign-in + one RPC succeed against a staging project | DONE | `tests/test_gateway.py`; 17 Dec 2026 against the development project: sign-in, `sf_pull_parties` succeeded, `sf_upsert_party` answered with its own validation reason |
| P0-11 | Worked example: Parties subset (local table, service, page, applier) | Part 10 §7.1 | BR-80, SYNC-10 | P0-07, P0-01, P0-03 | FB | Service, sync and UI tests pass | DONE | `src/stockflow/services/party_service.py`, `ui/pages/parties.py`; `tests/test_offline_sync.py::test_viewer_and_manager_permissions`, `tests/test_ui_smoke.py::test_parties_page_saves_and_lists` |
| P0-12 | Server foundation: app_user, role_permission, applied_doc, audit, party RPC + pull, RLS; verified on PostgreSQL | Part 12 §9.2 | PERM-02, SYNC-03, SYNC-04 | none | SE, QA | `local_stub_auth.sql` + migrations + `rpc_test.sql` print `RPC checks passed` and `RLS checks passed` | DONE | 17 Dec 2026: `tools/test_server_sql.sh` on PostgreSQL 17.12 printed `RPC checks passed` and `RLS checks passed` |
| P0-13 | Static gates: ruff check, ruff format, mypy | ADR-0001 | SYNC-01 | none | QA | All three commands pass | DONE | Run 17 Dec 2026: clean, 25 source files typed |
| P0-14 | Formula oracle and skills/rules pack validator | Part 14 | F-01, F-35 | none | DE, QA | Both scripts pass | DONE | Run 17 Dec 2026: `formula_oracle.py` ALL FORMULA CHECKS PASSED; `tools/validate_pack.py` passed |
| P0-15 | Put the project under git; first CI run green on Windows, Linux and server-sql | ADR-0001 | SYNC-17 | P0-13 | RE, QA | CI run id recorded here with all three jobs green (needs a remote chosen by the owner) | DONE | private repo `0xalihaider/stockflowv2`; CI run 49927944133: server-sql, Windows and Linux green |
| P0-16 | Linux build script produces a tarball that starts | ADR-0001 | SYNC-17 | P0-13 | RE | `packaging/linux/build.sh` succeeds and the built app starts offscreen | DONE | 17 Dec 2026: `packaging/linux/build.sh` built the tarball; unpacked app ran offscreen, created schema v1, scheduled a retry for an unreachable server |
| P0-17 | Windows installer script produces a setup .exe | ADR-0001 | SYNC-17 | P0-15 | RE | `packaging/windows/build.ps1` succeeds on Windows or CI | DONE | CI run 49931005233 (commit 0aa060d) built `StockFlow-Setup-0.1.0.exe`; installing it is P14-04 |

## Phase 1: Auth and roles

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P1-01 | Sub-menu navigation: every PRD sub-menu has its own page slot (Parties moves under Masters) | Part 3 §3.1 | PERM-01 | P0-01 | DA | UI test opens each of the PRD sub-menus; Parties sits under Masters | DONE | `domain/menu.py`, `ui/main_window.py`; `tests/test_ui_smoke.py::test_every_prd_sub_menu_has_its_own_page` |
| P1-02 | Server permission model: full PRD permission table per sub-menu, special flags, setting cells | Part 12 §9.2 | PERM-02, PERM-12, PERM-E1 | P0-12 | SE, QA | New migration seeds every table row; SQL test compares role x row x action with PERMISSIONS_REFERENCE §2 | DONE | `supabase/migrations/20261218000000_permissions.sql`; `supabase/tests/permissions_test.sql` compares every role x row x action; `tests/test_permissions.py` pins it to PERMISSIONS_REFERENCE §2 (PostgreSQL 16.15). Not applied to the development project |
| P1-03 | Local permission cache and one service-level check used by all services | Part 12 §9.2 | PERM-E1, PERM-E5, PERM-E6 | P1-02 | SE, FB | Generated test covers role x row x action; `party_service` uses the shared check, no local role sets | DONE | `services/permission_service.py`, `domain/session.py`, local migration 0002; `tests/test_permission_service.py` (role x row x action); `party_service` uses the shared check |
| P1-04 | Custom roles: replace the four-value role constraint with a role table (copy and tick) | Part 12 §9.2 | PERM-02 | P1-02 | SE | SQL test: a Guard role can add gatepasses only | DONE | `supabase/migrations/20261219000000_custom_roles.sql`; `supabase/tests/roles_test.sql` (Guard role adds gatepasses only; retired role grants nothing) |
| P1-05 | Sign-in service: background sign-in, role and permissions loaded from app_user, sign-out; session shared with the sync worker | Part 12 §9.1 | PERM-04, SYNC-20, PERM-E5 | P1-03, P0-10, P0-09 | SE, OS, DA | Tests with fake auth: owner/inactive/wrong password; `current_role` dev shortcut removed | DONE | `services/auth_service.py`, `sf_my_profile` (migration 20261220), locked gateway sessions; `tests/test_auth_service.py`, `tests/test_gateway.py`, `supabase/tests/profile_test.sql`. `current_role` removed (source runs may set STOCKFLOW_DEV_ROLE) |
| P1-06 | Sign-in screen (email and password, first sign-in needs internet) | Part 12 §9.1 | SYNC-20, PERM-04 | P1-05 | SE, DA, FB | pytest-qt: failed and successful sign-in; UI stays responsive | DONE | `ui/sign_in.py`, `ui/controller.py`, `sync/runner.py`; `tests/test_sign_in_ui.py` (failed, successful, slow server, sign-out) |
| P1-07 | Hide menus, buttons and cost/salary columns by loaded permissions | Part 12 §9.2 | PERM-01, PERM-09 | P1-05, P1-01 | SE, DA | UI test per role: only permitted menus are visible | DONE | `ui/main_window.py`, `ui/columns.py`; `tests/test_permission_ui.py` (four roles and a Guard role). No current grid has a cost or salary column yet; screens tag theirs when built |
| P1-08 | User changes own password at first login | Part 12 §9.1 | PERM-04 | P1-06 | SE | Test: flagged user cannot reach the main window before changing the password | DONE | `ui/change_password.py`, `sf_password_changed` (migration 20261221); `tests/test_sign_in_ui.py` (no main window before the change), `supabase/tests/profile_test.sql` |
| P1-09 | Audit Login and Failed login on the server | Part 12 §9.3 | BR-10, PERM-11 | P1-05 | SE | SQL test: both actions recorded; client cannot insert arbitrary audit rows | DONE | `supabase/migrations/20261222000000_audit.sql`; `supabase/tests/audit_test.sql` (both actions recorded; no client insert; update, delete and truncate refused); `tests/test_auth_service.py`. Offline sign-ins are not recorded on the server |
| P1-10 | Admin > Users: list, role change, activate/deactivate RPCs; last active Owner protected | Part 12 §9.1 | PERM-03, PERM-04, BR-07 | P1-02 | SE, TI | SQL test: Owner only; removing the last active Owner is rejected; changes audited | DONE | `supabase/migrations/20261223000000_users.sql`; `supabase/tests/users_test.sql` (Owner only, last active Owner protected, reason required, audited) |
| P1-11 | Admin > Users page (online only) | Part 12 §9.1 | PERM-03 | P1-10, P1-07 | FB, DA | pytest-qt: list, change role, deactivate; hidden for other roles | DONE | `ui/pages/users.py`, `services/user_admin_service.py`; `tests/test_users_page.py` (list, role change, deactivate, offline, hidden for other roles) |
| P1-12 | Admin > Roles and Permissions: RPCs to copy a role and tick permissions | Part 12 §9.2 | PERM-02, PERM-12, BR-10 | P1-04, P1-10 | SE | SQL test: Owner only; permission change audited | DONE | `supabase/migrations/20261224000000_role_admin.sql`; `supabase/tests/setperm_test.sql` (Owner only, Owner role locked, reason required, old and new values audited) |
| P1-13 | Admin > Roles and Permissions page, including the (setting) cells | Part 12 §9.2 | PERM-12 | P1-12, P1-07 | FB, DA | pytest-qt: copy role and save ticks; (setting) cells start Off and are chosen at first-run setup (OQ-04, OQ-05) | DONE | `ui/pages/roles.py`, `ui/setup_dialog.py`, migration 20261225; `tests/test_roles_page.py`, `supabase/tests/setperm_test.sql`. Setting cells stay Off until the Owner ticks them |
| P1-14 | Server function (Edge Function, holds the secret key server-side) to create users and reset passwords | Part 12 §9.1 | PERM-03, PERM-04 | P1-11 | SE | Test: Owner only; other roles refused; no secret key in app, installer or repo; dashboard creation still works (EQ-11) | DONE | `supabase/functions/admin-users/` (7 Deno tests, CI job `edge-functions`), `sf_admin_password_reset` (migration 20261226), `tests/test_no_secrets.py`; dashboard creation is covered by `sf_admin_link_user`. NOT deployed; live check pending |
| P1-15 | Sign in by User Name or email | Part 12 §9.1 | PERM-04 | P1-06 | SE | Tests: both identifiers sign in; unknown name gives the same error as a wrong password (PD-21) | DONE | `supabase/functions/name-sign-in/` (5 Deno tests), gateway picks email or user name; `tests/test_gateway.py`, `tests/test_auth_service.py` (same error for unknown name and wrong password). NOT deployed; live check pending |
| P1-16 | Offline sign-in: salted slow-hash verifier in the OS keyring for users who signed in online on this PC | ADR-0001 | SYNC-20, PERM-E5 | P1-06 | SE, OS | Tests: right and wrong password offline; expired after the Settings limit (default 3 days); deactivation applies at next sync; never signed in here = refused; server session resumes when back online (EQ-06) | DONE | `services/offline_login.py` (scrypt verifier in the keyring, 3 days, app_setting `offline_login_days`), `check_current_user` at each sync; `tests/test_offline_login.py`, `tests/test_gateway.py`, `tests/test_sync_worker.py` |
| P1-17 | Sign-in screen offline path and 'offline' indicator | ADR-0001 | SYNC-20, SYNC-16 | P1-16, P1-06 | SE, DA, QA | pytest-qt: app restarted with no network signs in and saves a record | DONE | `ui/main_window.py` Offline sign-in indicator; `tests/test_sign_in_ui.py::test_restarted_without_network_the_user_signs_in_and_saves_a_record` |
| P1-18 | Admin > Users: add user and reset password | Part 12 §9.1 | PERM-03, PERM-04 | P1-14, P1-11 | SE, FB | pytest-qt: Owner adds and resets; disabled offline | DONE | `ui/pages/users.py`, `gateway.call_function`, phone via migration 20261227; `tests/test_users_page.py` (add, link dashboard sign-in, reset, disabled offline). Live check needs the deployed function |
| P1-19 | One saved session per user (keyring key per user); required before multi-user use | ADR-0002 | SYNC-22, SYNC-20 | P1-05 | SE, OS | Test: two users sign in on one PC and both sessions resume separately | DONE | `supabase_gateway.py` keyring key per user; `tests/test_gateway.py::test_two_users_on_one_pc_each_keep_their_own_session` |

## Phase 2: Sync completion

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P2-01 | Make the pull cursor safe: change_id is assigned before commit, so a slow commit can be skipped | ADR-0001 | SYNC-11 | P0-12 | OS, SE | Concurrency SQL test with two sessions shows no missed row | DONE | `20261228000000_pull_cursor.sql`; `supabase/tests/pull_cursor_check.sh` (two sessions) |
| P2-02 | Gateway pull method (call_rpc treats a list result as rejected) | ADR-0001 | SYNC-11 | P0-10 | OS | Test: list results are returned; transient and auth errors map as for push | DONE | `supabase_gateway.pull`; `tests/test_gateway.py` pull tests |
| P2-03 | Pull engine: cursors per stream, one transaction per batch, pending local edits kept | ADR-0001 | SYNC-10, SYNC-11, SYNC-18 | P2-01, P2-02 | OS | Tests: resume from cursor, crash mid-batch, server row never overwrites an unsent local edit | DONE | `sync/pull.py`; `tests/test_pull.py` (resume, crash, local edit kept) |
| P2-04 | Pull Parties, app settings of the signed-in user (role, permissions) | Part 12 §9.2 | SYNC-11, PERM-E5 | P2-03, P1-05 | OS, SE | Two local databases converge through the fake server | DONE | `20261229000000_pull_parties_text.sql`; `tests/test_convergence.py`; `supabase/tests/pull_test.sql` |
| P2-05 | Conflict service: list rejected/conflict items, resolve by edit-and-resend or cancel, audited | ADR-0001 | SYNC-08, SYNC-09, BR-10 | P2-03, P1-03 | OS, TI | Tests: resolving unblocks later edits of the record; nothing is deleted | DONE | `services/conflict_service.py`, local migration 0004; `tests/test_conflicts.py` |
| P2-06 | Sync Conflicts / Rejected screen (Owner) and status bar link | ADR-0001 | SYNC-08, SYNC-16 | P2-05, P1-01 | OS, DA | pytest-qt: reason, author, time and the clashing entry shown; retry (new ID) and cancel work | DONE | `ui/pages/conflicts.py`, local migration 0005; `tests/test_conflicts_screen.py` |
| P2-07 | Image pipeline: EXIF rotate, max side 1600, WebP 80, content-addressed file, off the UI thread | ADR-0001 | SYNC-14 | P0-04 | OS, PE | Tests on a rotated large photo check size, format and hash path | DONE | `infrastructure/images.py`; `tests/test_images.py` |
| P2-08 | Server storage bucket and policies; attachment path on the document | ADR-0001 | SYNC-15, PERM-02 | P0-12 | SE, OS | Policy test: permitted role uploads and reads, others refused | DONE | `20270101000000_attachments.sql`; `supabase/tests/attachment_test.sql` |
| P2-09 | Upload queue: idempotent upload, retry, local file removed only after confirm | ADR-0001 | SYNC-14, SYNC-15 | P2-07, P2-08, P2-03 | OS | Tests: retry after drop creates one object; missing file marked failed | DONE | `sync/uploads.py`, `supabase_gateway.upload`, local migration 0008; `tests/test_uploads.py` |
| P2-10 | Shared attach-photo widget (used by all Photo fields) | Part 5 §2.1 | SYNC-14 | P2-09 | DA | pytest-qt: attach, preview, save offline, upload later | DONE | `ui/attach_photo.py`; `tests/test_attach_photo.py` |
| P2-11 | Fault tests: process killed during save and after server commit | ADR-0001 | SYNC-01, SYNC-06 | P0-08 | QA, OS | Automated kill test: all-or-nothing on restart, no duplicate on resend | DONE | `tests/test_fault_kill.py` |
| P2-12 | A resent refused document stays refused (was marked synced) | ADR-0002 | SYNC-21, SYNC-08 | P0-08 | OS, QA | Lost-reply tests for rejected, conflict and unclear answers pass | DONE | `src/stockflow/sync/engine.py`; `tests/test_offline_sync.py::test_lost_reply_of_a_rejection_is_not_marked_synced`, `::test_lost_reply_of_a_conflict_is_not_marked_synced`, `::test_duplicate_without_original_status_is_kept` |
| P2-13 | Outbox records author and depends-on (new local migration) | ADR-0002 | SYNC-22, SYNC-24, SYNC-05 | P0-08, P0-05, P0-06 | OS, TI | Migration upgrades a database with queued rows; services set both fields | DONE | local migration 0003, `sync/outbox.py`, `services/party_service.py`; `tests/test_outbox_author.py` (upgrade of queued rows, author, depends-on) |
| P2-14 | Upload each entry only under its author's session; required before multi-user use | ADR-0002 | SYNC-22, PERM-E5 | P2-13, P1-19 | OS, SE | Test: a Manager's queued entry is never sent with the Owner's session; it waits instead | DONE | `sync/engine.py`, `supabase_gateway.call_rpc(as_user=)`; `tests/test_upload_author.py` |
| P2-15 | Hold documents that depend on a refused or waiting document | ADR-0002 | SYNC-24, SYNC-05 | P2-13 | OS | Test: a return against a refused sale is not sent until the sale is resolved | DONE | `sync/engine.py`; `tests/test_dependencies.py` |
| P2-16 | Owner approves or cancels entries of an inactive or refused author (RPC + screen) | ADR-0002 | SYNC-22, PERM-03, BR-10 | P2-14, P2-06, P1-10 | SE, OS, FB | SQL and UI tests: Owner only; both names audited; cancel keeps the record | DONE | `sf_approve_entry`, `sf_record_resolution` (20261231), local migration 0007; `supabase/tests/approval_test.sql`, `tests/test_approval.py` |
| P2-17 | Online PC removes a deactivated user's offline login and session | ADR-0002 | SYNC-20, PERM-04 | P2-04, P1-16, P1-19 | SE, OS | Test: after the pull, offline sign-in is refused | DONE | `sf_inactive_users` (20261230), `services/auth_service.py`; `tests/test_deactivated_elsewhere.py` |
| P2-18 | Two-PC clash tests through the server (both offline, one online) | ADR-0002 | SYNC-09, SYNC-24 | P2-05, P2-15 | QA, OS | First to arrive is accepted, second is in Sync Conflicts, nothing lost | DONE | `tests/test_two_pcs.py` (fake server); stale version in `supabase/tests/rpc_test.sql` |

## Phase 3: Shared books and shared services

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P3-01 | Settings storage and service (all PRD defaults, synced, versioned); screen is Phase 12 | Part 12 §9.4 | BR-14, SYNC-10 | P2-03, P1-03 | FB, SE | Tests: defaults seeded once on server; code reads them; only Owner changes | TODO |  |
| P3-02 | Document number series with an optional device code (blank = BE-0045, A = BE-A-0045), behind an interface | Part 12 §9.4 | BR-08, SYNC-13 | P3-01 | OS, TI | Tests: each prefix, no reuse after cancel or restart, two device codes never collide (EQ-02) | TODO |  |
| P3-03 | Stock movement tables (append-only, all places, owner, lot/beam/than), server + local | Part 3 §3.4; Part 6 §3.7 | INV-01, INV-02, INV-03, INV-04, INV-E3 | P0-12, P0-05 | TI, FB | Migrations pass; UPDATE and DELETE refused on movement rows; company key can be added later (OQ-09) | TODO |  |
| P3-04 | Ledger line table (append-only party Debit/Credit), server + local | Part 3 §3.4 | BR-03, FIN-E2 | P0-12, P0-05 | TI, FB | Migrations pass; balance = sum of lines; no update or delete | TODO |  |
| P3-05 | Account and cash line tables (append-only in/out), server + local | Part 3 §3.4 | BR-04, FIN-13, FIN-E2 | P0-12, P0-05 | TI, FB | Migrations pass; balance = opening + in - out | TODO |  |
| P3-06 | Bill/invoice and payment-allocation tables (derived Paid, Balance, Status) | Part 8 §5.1 | FIN-04, FIN-05, FIN-E4, FIN-E5 | P3-04 | TI | Tests: status rules; allocation locks bills on the server | TODO |  |
| P3-07 | Gatepass table and IN/OUT series used by operations documents | Part 9 | BR-70, BR-72, INV-08 | P3-02 | TI, FB | Tests: create, link to source, mark Returned | TODO |  |
| P3-08 | Shared posting helpers (local and server): movements, ledger, cash, reversal, idempotency claim | Part 3 §3.4 | BR-01, INV-E1, INV-E2, FIN-E1, FIN-E6 | P3-03, P3-04, P3-05, P3-06, P3-07 | TI, OS | Tests: a three-book document saves or rolls back whole; reversal nets to zero; replay is duplicate | TODO |  |
| P3-09 | Locked-month guard in posting (local and database) | Part 8 §5.12 | BR-11, FIN-E8 | P3-08 | TI, SE | Test: a write into a locked month is refused by the database | TODO |  |
| P3-10 | Reconciliation queries (INV-R and FIN-E4) with a test fixture and a runnable command | Part 13 | INV-R1, INV-R9, FIN-E4 | P3-08 | QA, TI | Queries report zero differences on fixtures and flag a deliberately broken row | TODO |  |
| P3-11 | domain formulas F-01 to F-35 tested against the oracle | Part 14 | F-01, F-35 | P0-03 | DE, QA | Parametrized tests match the oracle for every formula, both pick-rate units and sizing bases (OQ-01, OQ-02) | TODO |  |
| P3-12 | Shared form widgets for PRD field types and a line-grid for documents | How to read the field tables | SYNC-16 | P1-01 | DA | pytest-qt: Input, Date, Dropdown, Calc, Linked and line totals behave | TODO |  |
| P3-13 | Refused documents leave local stock and money totals until resolved | ADR-0002 | SYNC-24, INV-01 | P3-08, P2-15 | TI, OS | Test: balances return to the server's view after a refusal; the record is kept | TODO |  |
| P3-14 | PC duties setting: off / while offline (default) / always | ADR-0002 | SYNC-23 | P3-01, P3-08 | OS, FB, QA | Tests for all three values: a non-assigned PC is refused with a clear message | TODO |  |
| P3-15 | Possible-duplicate warnings (supplier bill, payment, expense, doffed roll); each screen registers its rule | ADR-0002 | SYNC-25 | P3-08, P3-12 | OS, FB | Tests: warning shows matching entry; user can still save | TODO |  |

## Phase 4: Masters (PRD Part 10)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P4-01 | Parties: remaining §7.1 fields, local + server migration, RPC update | Part 10 §7.1 | BR-80, BR-82, FIN-37 | P3-01, P3-08, P3-12, P2-04 | FB, SE, QA | All §7.1 fields exist; Over-limit Action pre-filled from a Settings default (initially Warn); SQL test passes (OQ-06) | TODO |  |
| P4-02 | Parties: service and checks; fix Decimal('1,000') crash in create; credit limit Owner only | Part 10 §7.1 | PERM-07, SYNC-10 | P4-01 | FB, SE, QA | Tests: every check and role; comma input accepted | TODO |  |
| P4-03 | Parties: opening balance posts a ledger opening entry | Part 10 §7.1 | BR-81, FIN-17 | P4-02 | TI | Tests: both directions post once; replay does not double | TODO |  |
| P4-04 | Parties: page with all fields, edit, deactivate, Current Balance and Available Credit | Part 10 §7.1 | BR-07, F-26 | P4-03 | FB, DA, QA | pytest-qt: add, edit, deactivate; balances from ledger | TODO |  |
| P4-05 | Quality Master: local migration, server migration with RLS + RPC + pull | Part 10 §7.2 | BR-83, F-01, F-02, F-03, F-04, F-05, F-06 | P3-01, P3-08, P3-12 | FB, DE, SE, QA | Quality table with inputs only (derived values calculated). `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P4-06 | Quality Master: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.2 | BR-83, F-01, F-02, F-03, F-04, F-05, F-06 | P4-05 | FB, DE, SE, QA | Service and fake-server sync tests pass: derived fields equal the Q-01 oracle values; a failed save leaves no rows | TODO |  |
| P4-07 | Quality Master: page + UI test | Part 10 §7.2 | PERM-01, SYNC-16 | P4-06 | FB, DA, QA | pytest-qt test passes: typing Q-01 inputs shows 4,788 ends and GSM 119; disallowed buttons hidden; unsynced state shown | TODO |  |
| P4-08 | Employees (pay rates kept in a separate protected table): local migration, server migration with RLS + RPC + pull | Part 10 §7.4 | BR-85, BR-07, PERM-E3 | P3-01, P3-08, P3-12 | FB, SE, QA | Employee and pay tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P4-09 | Employees (pay rates kept in a separate protected table): service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.4 | BR-85, BR-07, PERM-E3 | P4-08 | FB, SE, QA | Service and fake-server sync tests pass: Manager never receives pay rates, Accountant A V E; a failed save leaves no rows | TODO |  |
| P4-10 | Employees (pay rates kept in a separate protected table): page + UI test | Part 10 §7.4 | PERM-01, SYNC-16 | P4-09 | FB, DA, QA | pytest-qt test passes: Manager view has no pay columns; disallowed buttons hidden; unsynced state shown | TODO |  |
| P4-11 | Looms: local migration, server migration with RLS + RPC + pull | Part 10 §7.3 | BR-84, F-14 | P3-01, P3-08, P3-12, P4-10 | FB, DE, SE, QA | Loom table; status and current beam derived. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P4-12 | Looms: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.3 | BR-84, F-14 | P4-11 | FB, DE, SE, QA | Service and fake-server sync tests pass: max meters per hour 3.14 for L-07 with Q-01; a failed save leaves no rows | TODO |  |
| P4-13 | Looms: page + UI test | Part 10 §7.3 | PERM-01, SYNC-16 | P4-12 | FB, DA, QA | pytest-qt test passes: RPM default follows loom type; efficiency target from Settings; disallowed buttons hidden; unsynced state shown | TODO |  |
| P4-14 | Expense Heads: local migration, server migration with RLS + RPC + pull | Part 10 §7.5 | BR-86, BR-07 | P3-01, P3-08, P3-12 | FB, TI, OS, SE, QA | Head table seeded with the §5.8 starting list. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P4-15 | Expense Heads: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.5 | BR-86, BR-07 | P4-14 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: Group and Include in Cost per Meter saved; a failed save leaves no rows | TODO |  |
| P4-16 | Expense Heads: page + UI test | Part 10 §7.5 | PERM-01, SYNC-16 | P4-15 | FB, DA, QA | pytest-qt test passes: add and deactivate; disallowed buttons hidden; unsynced state shown | TODO |  |
| P4-17 | Cash and Bank Accounts: local migration, server migration with RLS + RPC + pull | Part 10 §7.6 | BR-87, BR-04, BR-07 | P3-01, P3-08, P3-12, P3-05 | FB, TI, OS, SE, QA | Account fields on the account table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P4-18 | Cash and Bank Accounts: service (one-transaction save + outbox + audit), applier, pull | Part 10 §7.6 | BR-87, BR-04, BR-07 | P4-17 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: balance = opening + in - out; a failed save leaves no rows | TODO |  |
| P4-19 | Cash and Bank Accounts: page + UI test | Part 10 §7.6 | PERM-01, SYNC-16 | P4-18 | FB, DA, QA | pytest-qt test passes: add account; Current Balance shown; disallowed buttons hidden; unsynced state shown | TODO |  |

## Phase 5: Operations (PRD Part 5)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P5-01 | Bora Entry (header, lines, lots, stock, supplier bill, ledger, gatepass in): local migration, server migration with RLS + RPC + pull | Part 5 §2.1 | BR-20, BR-21, BR-22, FIN-01, INV-07, F-11, F-12, F-23 | P4-04, P3-08, P3-11 | FB, TI, OS, SE, QA | Entry, line and lot tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-02 | Bora Entry (header, lines, lots, stock, supplier bill, ledger, gatepass in): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.1 | BR-20, BR-21, BR-22, FIN-01, INV-07, F-11, F-12, F-23 | P5-01 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: example gives +500/+500 lbs, bill 300,000 due 31-12-2026, no bill for job work, every block; a failed save leaves no rows | TODO |  |
| P5-03 | Bora Entry (header, lines, lots, stock, supplier bill, ledger, gatepass in): page + UI test | Part 5 §2.1 | PERM-01, SYNC-16 | P5-02, P3-12 | FB, DA, QA | pytest-qt test passes: example entry saved offline; totals calculated; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-04 | Bora Entry: supplier bill photo | Part 5 §2.1 | SYNC-14, SYNC-15 | P5-03, P2-10 | OS, FB | Test: photo saved offline and attached after sync | TODO |  |
| P5-05 | Bora Entry: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.1; Part 12 §9.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-03 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-06 | Bora Entry: Paid Now / Paid From creates a payment | Part 5 §2.1 | FIN-11 | P5-03, P8-09 | FB, TI, SE | Posts allocated payment and cash out; shown to roles with payment permission, switch to allow anyone who can add (PD-07) | TODO |  |
| P5-07 | Bora Entry: supplier limit warning and optional high-balance threshold | Part 5 §2.1; Part 8 §8.0 | FIN-36 | P5-03 | FB, QA | Tests: warns over limit; limit 0 = no check; threshold blank = off (PD-13) | TODO |  |
| P5-08 | Sizing Input (order, stock to At sizing, returnable gatepass out): local migration, server migration with RLS + RPC + pull | Part 5 §2.2 | BR-23, INV-05 | P5-03, P4-07 | FB, TI, OS, SE, QA | Sizing Input table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-09 | Sizing Input (order, stock to At sizing, returnable gatepass out): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.2 | BR-23, INV-05 | P5-08 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 448.8 needed, 51.2 spare, block over lot balance, warn short yarn, rate basis per beam and per lb (OQ-01); a failed save leaves no rows | TODO |  |
| P5-10 | Sizing Input (order, stock to At sizing, returnable gatepass out): page + UI test | Part 5 §2.2 | PERM-01, SYNC-16 | P5-09 | FB, DA, QA | pytest-qt test passes: only Tana lots with balance listed; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-11 | Sizing Input: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-10 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-12 | Sizing Output (beams, returns, wastage, sizing bill, gatepass in): local migration, server migration with RLS + RPC + pull | Part 5 §2.3 | BR-24, FIN-02, INV-07, F-07, F-08, F-09, F-10 | P5-10 | FB, TI, OS, SE, QA | Sizing Output and beam tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-13 | Sizing Output (beams, returns, wastage, sizing bill, gatepass in): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.3 | BR-24, FIN-02, INV-07, F-07, F-08, F-09, F-10 | P5-12 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: example gives 224.4 per beam, waste 13.2, bill 40,000, input Closed, returnable marked Returned, every block; a failed save leaves no rows | TODO |  |
| P5-14 | Sizing Output (beams, returns, wastage, sizing bill, gatepass in): page + UI test | Part 5 §2.3 | PERM-01, SYNC-16 | P5-13 | FB, DA, QA | pytest-qt test passes: two beam rows with live wastage and pick-up; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-15 | Sizing Output: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.3 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-14 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-16 | Sizing Output: partial receipt (running figures provisional, wastage at close) | Part 5 §2.2, §2.3 | BR-24, F-08 | P5-14 | FB, TI, QA | Two partial receipts close the order with correct wastage (PD-11) | TODO |  |
| P5-17 | Beam Loading (beam to loom, loom Running): local migration, server migration with RLS + RPC + pull | Part 5 §2.4 | BR-25 | P5-14, P4-13, P4-10 | FB, TI, DE, QA | Load table and beam/loom state. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-18 | Beam Loading (beam to loom, loom Running): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.4 | BR-25 | P5-17 | FB, TI, DE, QA | Service and fake-server sync tests pass: block non-ready beam or busy loom; expected finish about 24-12-2026; a failed save leaves no rows | TODO |  |
| P5-19 | Beam Loading (beam to loom, loom Running): page + UI test | Part 5 §2.4 | PERM-01, SYNC-16 | P5-18 | FB, DA, QA | pytest-qt test passes: only Ready beams and free looms listed; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-20 | Beam Loading: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.4 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-19 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-21 | Beam Finished (unwoven tana to Waste, loom to Beam change) | Part 5 §2.4 | BR-26 | P5-19 | FB, TI | Owner and Manager (Add permission, editable per role) finish a beam; loom can be loaded again (PD-16) | TODO |  |
| P5-22 | Daily Production (grid per shift; bana and tana movements, efficiency): local migration, server migration with RLS + RPC + pull | Part 5 §2.5 | BR-27, INV-05, F-13, F-15, F-16, F-17, F-19 | P5-19, P3-01 | FB, TI, DE, OS, QA | Production table with unique loom/date/shift. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-23 | Daily Production (grid per shift; bana and tana movements, efficiency): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.5 | BR-27, INV-05, F-13, F-15, F-16, F-17, F-19 | P5-22 | FB, TI, DE, OS, QA | Service and fake-server sync tests pass: 79.7% and 86.9% example, -32.4 m beam, three blocks, shifts from Settings (OQ-03); a failed save leaves no rows | TODO |  |
| P5-24 | Daily Production (grid per shift; bana and tana movements, efficiency): page + UI test | Part 5 §2.5 | PERM-01, SYNC-16 | P5-23 | FB, DA, QA | pytest-qt test passes: enter all looms for one shift by keyboard; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-25 | Daily Production: bana over-use warning per beam | Part 5 §2.5; Part 14 F-18 | BR-27, F-18 | P5-24 | DE, FB | Test: warning computed per beam as §2.5 states (PD-01); per-row figure is information | TODO |  |
| P5-26 | Daily Production: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.5 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-24 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-27 | Post bana wastage to Waste stock (timing from Settings) | Part 5 §2.5; Part 6 §3.1; Part 13 | INV-R3, INV-R6 | P5-24, P5-21 | TI, QA | Tests for per entry, at doffing and at Beam Finished (default); no double posting when switched (PD-06) | TODO |  |
| P5-28 | Night shift crossing midnight: production date rule | Part 5 §2.5 | BR-27 | P5-24 | FB, QA | Default is shift start date; day-start hour in Settings; date stays editable (EQ-10) | TODO |  |
| P5-29 | Doffing (than entry to grey cloth, traceability, GSM check): local migration, server migration with RLS + RPC + pull | Part 5 §2.6 | BR-28, INV-07, INV-R8 | P5-24 | FB, TI, DE, QA | Than table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-30 | Doffing (than entry to grey cloth, traceability, GSM check): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.6 | BR-28, INV-07, INV-R8 | P5-29 | FB, TI, DE, QA | Service and fake-server sync tests pass: +100 m grade A, tana and bana lots traced, GSM warning over 5%, than cost from latest Cost Sheet or empty (PD-04); a failed save leaves no rows | TODO |  |
| P5-31 | Doffing (than entry to grey cloth, traceability, GSM check): page + UI test | Part 5 §2.6 | PERM-01, SYNC-16 | P5-30 | FB, DA, QA | pytest-qt test passes: enter a than; number shown; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-32 | Doffing: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.6 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-31 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-33 | Print the than label | Part 5 §2.6 | BR-28 | P5-31 | DA | Default template prints; label size in Settings (PD-23) | TODO |  |
| P5-34 | Loom Status Board (read only tiles): query and service | Part 5 §2.7 | BR-29, F-17 | P5-31 | DA, FB, QA | Tests pass: beam meters left, today meters, amber below target | TODO |  |
| P5-35 | Loom Status Board (read only tiles): page + UI test | Part 5 §2.7 | PERM-01 | P5-34 | DA, FB, QA | pytest-qt test passes: tiles for running and idle looms | TODO |  |
| P5-36 | Set loom Stopped / Repair by hand | Part 5 §2.7 | BR-29 | P5-35 | FB | Permission editable per role; audited (PD-16) | TODO |  |
| P5-37 | Job Work Orders (order, status, meters woven/delivered): local migration, server migration with RLS + RPC + pull | Part 5 §2.8 | BR-30, BR-05 | P5-24, P4-04 | FB, TI, OS, SE, QA | Order table; production linked for client-owned beams. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P5-38 | Job Work Orders (order, status, meters woven/delivered): service (one-transaction save + outbox + audit), applier, pull | Part 5 §2.8 | BR-30, BR-05 | P5-37 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: progress from production and delivery; Own and client stock never mix; a failed save leaves no rows | TODO |  |
| P5-39 | Job Work Orders (order, status, meters woven/delivered): page + UI test | Part 5 §2.8 | PERM-01, SYNC-16 | P5-38 | FB, DA, QA | pytest-qt test passes: create order and see progress; disallowed buttons hidden; unsynced state shown | TODO |  |
| P5-40 | Job Work Orders: edit and cancel by reversal (service, RPC, buttons) | Part 5 §2.8 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P5-39 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P5-41 | Optional job work order field on Bora Entry and beams; yarn reconciliation | Part 5 §2.8 | F-35, INV-R7 | P5-39 | TI, DE | 660 lbs example reconciles and flags over 3%; entries without an order still save (PD-25) | TODO |  |
| P5-42 | Receive ready beams from a job work client | Part 5 §2.8 | BR-30 | P5-39 | FB, TI | Beams enter stock with owner = client, no sizing bill, optional order (PD-15) | TODO |  |

## Phase 6: Inventory (PRD Part 6)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P6-01 | Stock Summary: query and service | Part 6 §3.1 | BR-40, INV-09, INV-R6 | P5-31, P3-10 | DA, FB, QA | Tests pass: cards equal movement sums; own stock value hidden without view_costs_profit | TODO |  |
| P6-02 | Stock Summary: page + UI test | Part 6 §3.1 | PERM-01 | P6-01 | DA, FB, QA | pytest-qt test passes: cards drill to movements | TODO |  |
| P6-03 | Yarn Stock: query and service | Part 6 §3.2 | INV-R1 | P5-14, P5-24 | DA, FB, QA | Tests pass: T-031 balance 38; negative row red | TODO |  |
| P6-04 | Yarn Stock: page + UI test | Part 6 §3.2 | PERM-01 | P6-03 | DA, FB, QA | pytest-qt test passes: filters by owner, lot, count, date | TODO |  |
| P6-05 | Beam Stock: query and service | Part 6 §3.3 | INV-R4 | P5-24 | DA, FB, QA | Tests pass: meters and expected cloth left | TODO |  |
| P6-06 | Beam Stock: page + UI test | Part 6 §3.3 | PERM-01 | P6-05 | DA, FB, QA | pytest-qt test passes: Ready / On loom / Finished shown | TODO |  |
| P6-07 | Grey Cloth Stock (by quality and by than): query and service | Part 6 §3.4 | INV-R5 | P5-31 | DA, FB, QA | Tests pass: both views agree | TODO |  |
| P6-08 | Grey Cloth Stock (by quality and by than): page + UI test | Part 6 §3.4 | PERM-01 | P6-07 | DA, FB, QA | pytest-qt test passes: two views with status | TODO |  |
| P6-09 | Stock Movement History: query and service | Part 6 §3.7 | INV-02, INV-09 | P3-08, P5-03 | DA, FB, QA | Tests pass: every movement with source and user | TODO |  |
| P6-10 | Stock Movement History: page + UI test | Part 6 §3.7 | PERM-01 | P6-09 | DA, FB, QA | pytest-qt test passes: reference opens the source entry | TODO |  |
| P6-11 | Waste Stock by source: query and service | Part 6 §3.5 | INV-R6 | P5-14 | DA, FB, QA | Tests pass: sizing waste 13.2 listed | TODO |  |
| P6-12 | Waste Stock by source: page + UI test | Part 6 §3.5 | PERM-01 | P6-11 | DA, FB, QA | pytest-qt test passes: lbs by source | TODO |  |
| P6-13 | Waste Sale (stock out, ledger Debit, gatepass out): local migration, server migration with RLS + RPC + pull | Part 6 §3.5 | BR-42, FIN-E1 | P6-12, P4-04 | FB, TI, OS, SE, QA | Waste sale table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P6-14 | Waste Sale (stock out, ledger Debit, gatepass out): service (one-transaction save + outbox + audit), applier, pull | Part 6 §3.5 | BR-42, FIN-E1 | P6-13 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 23 lbs x 40 = 920 debit; block over waste balance; a failed save leaves no rows | TODO |  |
| P6-15 | Waste Sale (stock out, ledger Debit, gatepass out): page + UI test | Part 6 §3.5 | PERM-01, SYNC-16 | P6-14 | FB, DA, QA | pytest-qt test passes: sale saved and listed; disallowed buttons hidden; unsynced state shown | TODO |  |
| P6-16 | Waste Sale: edit and cancel by reversal (service, RPC, buttons) | Part 6 §3.5 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P6-15 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P6-17 | Waste Sale: optional Paid Now and account | Part 6 §3.5 | BR-42 | P6-15 | FB, TI | Blank = ledger Debit only; amount = cash in (PD-24) | TODO |  |
| P6-18 | Stock Adjustment (Owner only, reason required): local migration, server migration with RLS + RPC + pull | Part 6 §3.6 | BR-41, INV-06, PERM-08 | P6-08, P6-04 | FB, TI, SE, QA | Adjustment table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P6-19 | Stock Adjustment (Owner only, reason required): service (one-transaction save + outbox + audit), applier, pull | Part 6 §3.6 | BR-41, INV-06, PERM-08 | P6-18 | FB, TI, SE, QA | Service and fake-server sync tests pass: 292 vs 295 writes -3; non-Owner refused by RPC; a failed save leaves no rows | TODO |  |
| P6-20 | Stock Adjustment (Owner only, reason required): page + UI test | Part 6 §3.6 | PERM-01, SYNC-16 | P6-19 | FB, DA, QA | pytest-qt test passes: system quantity shown; reason required; disallowed buttons hidden; unsynced state shown | TODO |  |
| P6-21 | Stock Adjustment: edit and cancel by reversal (service, RPC, buttons) | Part 6 §3.6 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P6-20 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P6-22 | Opening stock and opening worker advances (Owner only) | Part 6; Part 10 | INV-01, BR-12 | P6-20 | FB, TI | Yarn, beams, cloth, waste and advances enter as source Opening, audited, and reconcile (PD-22) | TODO |  |

## Phase 7: Sales (PRD Part 7)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P7-01 | Sales Invoice (than picking, stock out, receivable, gatepass out): local migration, server migration with RLS + RPC + pull | Part 7 §4.1 | BR-50, BR-51, F-22, F-23, INV-05 | P5-31, P4-04, P3-06 | FB, TI, OS, SE, QA | Invoice and invoice-than tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P7-02 | Sales Invoice (than picking, stock out, receivable, gatepass out): service (one-transaction save + outbox + audit), applier, pull | Part 7 §4.1 | BR-50, BR-51, F-22, F-23, INV-05 | P7-01 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 900 m @ 200 = 180,000 due 19-01-2027; same than cannot sell twice; totals unchanged while tax is off; a failed save leaves no rows | TODO |  |
| P7-03 | Sales Invoice (than picking, stock out, receivable, gatepass out): page + UI test | Part 7 §4.1 | PERM-01, SYNC-16 | P7-02 | FB, DA, QA | pytest-qt test passes: multi-select thans with live totals; disallowed buttons hidden; unsynced state shown | TODO |  |
| P7-04 | Sales Invoice: credit check Warn/Block, zero limit, Owner override with reason | Part 7 §4.1 | FIN-30, FIN-31, FIN-32, FIN-33, FIN-35, F-27, PERM-07 | P7-03 | TI, SE, QA | Tests for each table row on client and server; override audited; only Owner overrides | TODO |  |
| P7-05 | Sales Invoice: Cost of Cloth and Gross Profit, hidden without view_costs_profit | Part 7 §4.1 | BR-52, FIN-56, PERM-E3 | P7-03 | SE, DE | Manager payload contains no cost columns | TODO |  |
| P7-06 | Sales Invoice: signed bill photo | Part 7 §4.1 | SYNC-14 | P7-03, P2-10 | OS | Photo attaches after offline save | TODO |  |
| P7-07 | Sales Invoice: edit and cancel by reversal (service, RPC, buttons) | Part 7 §4.1; Part 12 §9.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P7-03 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P7-08 | Sales Invoice: block/warn on overdue invoices | Part 7 §4.1 | FIN-34 | P7-04 | TI, QA | Party days override Settings days (PD-12) | TODO |  |
| P7-09 | Offline behaviour of a risky sale (stale balance) | Part 7 §4.1 | SYNC-19 | P7-04 | OS, TI | Setting: follow party Warn/Block with server re-check (default), or block all over-limit sales offline (EQ-05) | TODO |  |
| P7-10 | Sales Invoice: Received Now / Into Account creates a receipt | Part 7 §4.1 | FIN-11, FIN-35 | P7-03, P8-15 | TI, SE | Receipt allocated to the invoice and cash in; same visibility switch as Paid Now (PD-07) | TODO |  |
| P7-11 | Print the Sales Invoice | Part 7 §4.1 | BR-51 | P7-03 | DA | Default A4 template prints; template replaceable (PD-23) | TODO |  |
| P7-12 | Sales Return (thans back to stock, ledger Credit, gatepass in): local migration, server migration with RLS + RPC + pull | Part 7 §4.2 | BR-53, FIN-E1 | P7-03 | FB, TI, OS, SE, QA | Return tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P7-13 | Sales Return (thans back to stock, ledger Credit, gatepass in): service (one-transaction save + outbox + audit), applier, pull | Part 7 §4.2 | BR-53, FIN-E1 | P7-12 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: TH-0509 returns: +100 m, credit 20,000, invoice balance reduced, reason required; a failed save leaves no rows | TODO |  |
| P7-14 | Sales Return (thans back to stock, ledger Credit, gatepass in): page + UI test | Part 7 §4.2 | PERM-01, SYNC-16 | P7-13 | FB, DA, QA | pytest-qt test passes: only thans of the chosen invoice listed; disallowed buttons hidden; unsynced state shown | TODO |  |
| P7-15 | Sales Return: edit and cancel by reversal (service, RPC, buttons) | Part 7 §4.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P7-14 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P7-16 | Sales Return against a paid invoice | Part 7 §4.2 | BR-53, FIN-07 | P7-14 | TI | Excess kept as advance (default) or refunded by payment (PD-14) | TODO |  |
| P7-17 | Job Work Delivery and Conversion Bill: local migration, server migration with RLS + RPC + pull | Part 7 §4.3 | BR-54, F-21 | P5-39, P3-06 | FB, TI, OS, SE, QA | Delivery tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P7-18 | Job Work Delivery and Conversion Bill: service (one-transaction save + outbox + audit), applier, pull | Part 7 §4.3 | BR-54, F-21 | P7-17 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 1,000 m gives 20,400; only that client's thans; per meter and per yard (OQ-02); a failed save leaves no rows | TODO |  |
| P7-19 | Job Work Delivery and Conversion Bill: page + UI test | Part 7 §4.3 | PERM-01, SYNC-16 | P7-18 | FB, DA, QA | pytest-qt test passes: thans of the client listed; disallowed buttons hidden; unsynced state shown | TODO |  |
| P7-20 | Job Work Delivery: edit and cancel by reversal (service, RPC, buttons) | Part 7 §4.3 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P7-19 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P7-21 | Optional sales tax: rate setting (off by default) and tax fields on invoice and conversion bill, migrations + RPC | Part 16 Q8 | BR-14 | P7-01, P7-17, P3-01 | FB, TI, SE, QA | Migrations and SQL tests pass; with tax off every total matches the PRD examples (OQ-08) | TODO |  |
| P7-22 | Optional sales tax: single rate added on top, posted with the invoice | Part 16 Q8 | FIN-E3 | P7-21, P7-02, P7-18 | TI, DE, QA | Tests: on and off; rate frozen on the saved document | TODO |  |
| P7-23 | Optional sales tax: fields shown only when enabled | Part 16 Q8 | PERM-01 | P7-22, P7-03, P7-19 | DA, QA | pytest-qt: hidden when off, shown with total when on | TODO |  |

## Phase 8: Finance (PRD Part 8)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P8-01 | Payables list with totals and filters: query and service | Part 8 §5.1 | FIN-04, FIN-05, F-24 | P3-06, P5-03, P5-14 | FB, TI, DA, QA | Tests pass: Paid, Balance, Days Overdue and Status derived | TODO |  |
| P8-02 | Payables list with totals and filters: page + UI test | Part 8 §5.1 | PERM-01 | P8-01 | FB, TI, DA, QA | pytest-qt test passes: filters and Pay button | TODO |  |
| P8-03 | Purchase Bill (other credit purchases): local migration, server migration with RLS + RPC + pull | Part 8 §5.1 | FIN-03 | P8-02, P4-16 | FB, TI, OS, SE, QA | Purchase bill table; Owner and Accountant by default, editable per role (PD-26); SQL test passes | TODO |  |
| P8-04 | Purchase Bill (other credit purchases): service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.1 | FIN-03 | P8-03 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 5,000 posts Credit and appears in Payables; a failed save leaves no rows | TODO |  |
| P8-05 | Purchase Bill (other credit purchases): page + UI test | Part 8 §5.1 | PERM-01, SYNC-16 | P8-04 | FB, DA, QA | pytest-qt test passes: form with bill photo; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-06 | Purchase Bill: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.1 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-05 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-07 | Make Payment with oldest-first allocation and advance: local migration, server migration with RLS + RPC + pull | Part 8 §5.2 | FIN-06, FIN-07, FIN-08, FIN-09, FIN-E5, FIN-E6, F-28 | P8-02, P4-19 | FB, TI, OS, SE, QA | Payment and allocation tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-08 | Make Payment with oldest-first allocation and advance: service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.2 | FIN-06, FIN-07, FIN-08, FIN-09, FIN-E5, FIN-E6, F-28 | P8-07 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: partial, over-payment, advance reuse, two payments cannot over-pay; Manager right is a setting (OQ-04); a failed save leaves no rows | TODO |  |
| P8-09 | Make Payment with oldest-first allocation and advance: page + UI test | Part 8 §5.2 | PERM-01, SYNC-16 | P8-08 | FB, DA, QA | pytest-qt test passes: allocation grid editable; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-10 | Make Payment: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.2 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-09 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-11 | Receivables list with credit-limit percentage: query and service | Part 8 §5.3 | FIN-04, FIN-05 | P7-03 | FB, TI, DA, QA | Tests pass: invoices, conversion bills and waste sales listed | TODO |  |
| P8-12 | Receivables list with credit-limit percentage: page + UI test | Part 8 §5.3 | PERM-01 | P8-11 | FB, TI, DA, QA | pytest-qt test passes: over-limit shown red | TODO |  |
| P8-13 | Receive Payment with allocation and advance: local migration, server migration with RLS + RPC + pull | Part 8 §5.4 | FIN-06, FIN-07, FIN-10, BR-55 | P8-12, P4-19 | FB, TI, OS, SE, QA | Receipt tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-14 | Receive Payment with allocation and advance: service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.4 | FIN-06, FIN-07, FIN-10, BR-55 | P8-13 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: 100,000 leaves 80,000 Partly Paid; cheque moves no cash; a failed save leaves no rows | TODO |  |
| P8-15 | Receive Payment with allocation and advance: page + UI test | Part 8 §5.4 | PERM-01, SYNC-16 | P8-14 | FB, DA, QA | pytest-qt test passes: allocation grid; cheque fields appear; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-16 | Receive Payment: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.4 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-15 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-17 | Cheque Register and status changes (Cleared, Bounced, Cancelled): local migration, server migration with RLS + RPC + pull | Part 8 §5.6 | FIN-12, FIN-E7 | P8-15, P8-09 | FB, TI, OS, SE, QA | Cheque and status-event tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-18 | Cheque Register and status changes (Cleared, Bounced, Cancelled): service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.6 | FIN-12, FIN-E7 | P8-17 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: cleared moves bank (Deposited To, PD-18); bounce restores ledger and bill in both directions; a failed save leaves no rows | TODO |  |
| P8-19 | Cheque Register and status changes (Cleared, Bounced, Cancelled): page + UI test | Part 8 §5.6 | PERM-01, SYNC-16 | P8-18 | FB, DA, QA | pytest-qt test passes: status change with date; days to cheque date; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-20 | Cheque bounce charge | Part 8 §5.6 | FIN-12 | P8-19 | TI | Optional amount, default 0, posts to the party ledger; audited (PD-27) | TODO |  |
| P8-21 | Party Ledger statement with header figures: query and service | Part 8 §5.5 | FIN-18, F-25, F-26 | P8-09, P8-15 | FB, TI, DA, QA | Tests pass: running balance and opening for a date range | TODO |  |
| P8-22 | Party Ledger statement with header figures: page + UI test | Part 8 §5.5 | PERM-01 | P8-21 | FB, TI, DA, QA | pytest-qt test passes: rows open their source | TODO |  |
| P8-23 | Party Ledger: manual entry (opening balances, corrections) | Part 8 §5.5 | FIN-17 | P8-22 | TI, SE | Owner/Accountant only per table; reason required; audited | TODO |  |
| P8-24 | Party Ledger: print and PDF | Part 8 §5.5 | FIN-18 | P8-22 | DA | Test: PDF contains the statement columns and closing balance | TODO |  |
| P8-25 | Cash and Bank Book: query and service | Part 8 §5.7 | FIN-13, F-29 | P8-09, P8-15 | FB, TI, DA, QA | Tests pass: running balance per account from cash lines | TODO |  |
| P8-26 | Cash and Bank Book: page + UI test | Part 8 §5.7 | PERM-01 | P8-25 | FB, TI, DA, QA | pytest-qt test passes: account and date filter | TODO |  |
| P8-27 | Account Transfer: local migration, server migration with RLS + RPC + pull | Part 8 §5.7 | FIN-14 | P8-26 | FB, TI, OS, SE, QA | Transfer table; Owner and Accountant add, editable per role (PD-26). `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-28 | Account Transfer: service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.7 | FIN-14 | P8-27 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: one out and one in, same amount; a failed save leaves no rows | TODO |  |
| P8-29 | Account Transfer: page + UI test | Part 8 §5.7 | PERM-01, SYNC-16 | P8-28 | FB, DA, QA | pytest-qt test passes: small transfer form; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-30 | Daily Cash Closing: local migration, server migration with RLS + RPC + pull | Part 8 §5.7 | FIN-15 | P8-26 | FB, TI, OS, SE, QA | Closing table; Owner and Accountant add, editable per role (PD-26). `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-31 | Daily Cash Closing: service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.7 | FIN-15 | P8-30 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: expected vs counted difference logged; a failed save leaves no rows | TODO |  |
| P8-32 | Daily Cash Closing: page + UI test | Part 8 §5.7 | PERM-01, SYNC-16 | P8-31 | FB, DA, QA | pytest-qt test passes: enter counted cash; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-33 | Account Transfer: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.7 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-29 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-34 | Daily Cash Closing: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.7 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-32 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-35 | Daily Expenses (multi-row, For Month, on credit): local migration, server migration with RLS + RPC + pull | Part 8 §5.8 | FIN-16 | P4-16, P4-19, P8-02, P4-13 | FB, TI, OS, SE, QA | Expense table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-36 | Daily Expenses (multi-row, For Month, on credit): service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.8 | FIN-16 | P8-35 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: cash out or payable bill; large-expense warning for Manager; a failed save leaves no rows | TODO |  |
| P8-37 | Daily Expenses (multi-row, For Month, on credit): page + UI test | Part 8 §5.8 | PERM-01, SYNC-16 | P8-36 | FB, DA, QA | pytest-qt test passes: day grid with total and bill photo; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-38 | Daily Expenses: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.8 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-37 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-39 | Large expense approval by the Owner | Part 8 §5.8 | FIN-16 | P8-37 | FB, SE | Setting off = warn only (default); on = expense posts nothing until approved (PD-17) | TODO |  |
| P8-40 | Advances to workers: local migration, server migration with RLS + RPC + pull | Part 8 §5.11 | FIN-44 | P4-10, P4-19 | FB, TI, OS, SE, QA | Advance table. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-41 | Advances to workers: service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.11 | FIN-44 | P8-40 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: cash out, balance, never in Cost Sheet; a failed save leaves no rows | TODO |  |
| P8-42 | Advances to workers: page + UI test | Part 8 §5.11 | PERM-01, SYNC-16 | P8-41 | FB, DA, QA | pytest-qt test passes: advance with instalment; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-43 | Advances: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.11 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-42 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-44 | Staff Salaries (create sheet, post, pay): local migration, server migration with RLS + RPC + pull | Part 8 §5.9 | FIN-40, FIN-41, FIN-42, F-30, F-31, PERM-09 | P8-42 | FB, TI, SE, DE, QA | Sheet and row tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-45 | Staff Salaries (create sheet, post, pay): service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.9 | FIN-40, FIN-41, FIN-42, F-30, F-31, PERM-09 | P8-44 | FB, TI, SE, DE, QA | Service and fake-server sync tests pass: 37,333 earned, advance reduced, payment writes cash out; hidden roles get nothing; a failed save leaves no rows | TODO |  |
| P8-46 | Staff Salaries (create sheet, post, pay): page + UI test | Part 8 §5.9 | PERM-01, SYNC-16 | P8-45 | FB, DA, QA | pytest-qt test passes: create sheet, enter days, pay all; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-47 | Staff Salaries: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.9 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-46 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-48 | Salary overtime hours and amount | Part 8 §5.9 | F-31 | P8-46 | FB, DE | OT factor in Settings, default 1 (PD-20) | TODO |  |
| P8-49 | Weaver Wages from production: local migration, server migration with RLS + RPC + pull | Part 8 §5.10 | FIN-43, F-19, F-20 | P5-24, P8-42 | FB, TI, SE, DE, QA | Wage sheet tables. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P8-50 | Weaver Wages from production: service (one-transaction save + outbox + audit), applier, pull | Part 8 §5.10 | FIN-43, F-19, F-20 | P8-49 | FB, TI, SE, DE, QA | Service and fake-server sync tests pass: 24,480 picks x 0.12 = 2,937.60; per meter and daily; both rate units (OQ-02); a failed save leaves no rows | TODO |  |
| P8-51 | Weaver Wages from production: page + UI test | Part 8 §5.10 | PERM-01, SYNC-16 | P8-50 | FB, DA, QA | pytest-qt test passes: pick period, review, pay; disallowed buttons hidden; unsynced state shown | TODO |  |
| P8-52 | Weaver Wages: edit and cancel by reversal (service, RPC, buttons) | Part 8 §5.10 | BR-06, PERM-05, PERM-06, INV-E3, FIN-E2 | P8-51 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P8-53 | Weaver Wages: B-grade deduction | Part 8 §5.10 | FIN-43 | P8-51 | FB, DE | Settings switch (default off) and penalty per meter (PD-28) | TODO |  |
| P8-54 | Cost Sheet: meters, yarn and sizing cost from actual movements | Part 8 §5.12 | FIN-50, FIN-51, FIN-52, F-32 | P5-24, P5-14 | DE, TI | Tests: actual movements, tana meters converted by beam yarn (PD-03); job-work meters separate | TODO |  |
| P8-55 | Cost Sheet: expense heads, salaries, other income, totals and profit estimate | Part 8 §5.12 | FIN-52, FIN-53, FIN-56, F-32, F-33 | P8-54, P8-37, P8-46, P6-15, P7-19, P7-03 | DE, TI | Tests: cost per meter and profit from fixtures; hidden without view_costs_profit | TODO |  |
| P8-56 | Cost Sheet: weaver wages line | Part 8 §5.10, §5.12 | FIN-43 | P8-55, P8-51 | DE, TI | By production date (default) or sheet date (PD-10) | TODO |  |
| P8-57 | Cost Sheet: purchase bills; optional For Month on the bill | Part 8 §5.1, §5.12 | FIN-03 | P8-55, P8-05 | DE, TI | For Month defaults to the bill date month and can be changed (PD-09) | TODO |  |
| P8-58 | Cost per meter by quality with overhead sharing setting | Part 8 §5.12 | FIN-54 | P8-55 | DE | Tests for both sharing options (OQ-07) | TODO |  |
| P8-59 | Lock Month: freeze, copy cost to thans, Owner unlock | Part 8 §5.12 | FIN-55, BR-11 | P8-55, P3-09 | TI, SE | Tests: edits in a locked month refused until unlocked; than cost copied | TODO |  |
| P8-60 | Monthly Cost Sheet page | Part 8 §5.12 | FIN-50, PERM-01 | P8-58, P8-59 | DA, FB | pytest-qt: month pick, breakdown, notes, Lock visible to Owner only | TODO |  |

## Phase 9: Gate (PRD Part 9)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P9-01 | Gatepass Inward (hand-made, gate record only): local migration, server migration with RLS + RPC + pull | Part 9 | BR-71, BR-73, INV-08 | P3-07, P4-04 | FB, TI, OS, SE, QA | Manual gatepass fields. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P9-02 | Gatepass Inward (hand-made, gate record only): service (one-transaction save + outbox + audit), applier, pull | Part 9 | BR-71, BR-73, INV-08 | P9-01 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: no stock movement; Entered with time; a failed save leaves no rows | TODO |  |
| P9-03 | Gatepass Inward (hand-made, gate record only): page + UI test | Part 9 | PERM-01, SYNC-16 | P9-02 | FB, DA, QA | pytest-qt test passes: guard enters and confirms; disallowed buttons hidden; unsynced state shown | TODO |  |
| P9-04 | Gatepass Outward (hand-made, returnable, Left Gate): local migration, server migration with RLS + RPC + pull | Part 9 | BR-71, BR-72, BR-73 | P9-03 | FB, TI, OS, SE, QA | Outward fields. `tests/test_database.py` passes; `rpc_test.sql` has allowed, denied and duplicate cases and passes | TODO |  |
| P9-05 | Gatepass Outward (hand-made, returnable, Left Gate): service (one-transaction save + outbox + audit), applier, pull | Part 9 | BR-71, BR-72, BR-73 | P9-04 | FB, TI, OS, SE, QA | Service and fake-server sync tests pass: returnable defaults and Pending status; Checked By recorded; a failed save leaves no rows | TODO |  |
| P9-06 | Gatepass Outward (hand-made, returnable, Left Gate): page + UI test | Part 9 | PERM-01, SYNC-16 | P9-05 | FB, DA, QA | pytest-qt test passes: guard marks Left Gate; disallowed buttons hidden; unsynced state shown | TODO |  |
| P9-07 | Gatepass Register: query and service | Part 9 | BR-72, BR-73 | P9-06, P5-14, P7-03 | DA, FB, QA | Tests pass: filters for returnable pending and not left | TODO |  |
| P9-08 | Gatepass Register: page + UI test | Part 9 | PERM-01 | P9-07 | DA, FB, QA | pytest-qt test passes: automatic passes link to their entry | TODO |  |
| P9-09 | Guard role: add gatepasses and mark Left Gate only | Part 12 §9.2 | PERM-E6 | P9-08, P1-04, P1-13 | SE, QA | Permission test on client and server for the Guard role | TODO |  |
| P9-10 | Gatepasses: edit and cancel by reversal (service, RPC, buttons) | Part 9; Part 12 §9.2 | BR-06, PERM-05 | P9-06 | TI, SE, FB, QA | Tests: cancel nets every book to zero; edit keeps both versions in audit; reason required; Manager refused; server RPC refuses the same cases | TODO |  |
| P9-11 | Print a gatepass | Part 9 | BR-70 | P9-08 | DA | Default template prints; template replaceable (PD-23) | TODO |  |

## Phase 10: Dashboard (PRD Part 4)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P10-01 | Dashboard: They Owe Us, We Owe, Due This Week, Overdue From Buyers | Part 4 | FIN-05, PERM-12 | P8-02, P8-12, P1-01 | DA, PE | Card values equal the queries on fixtures; Viewer by setting (OQ-05) | TODO |  |
| P10-02 | Dashboard: Cash in Hand, Bank Balance, Pending Cheques, Buyers Over Credit Limit | Part 4 | BR-04, FIN-12 | P8-26, P8-19, P7-04 | DA | Card values equal the books on fixtures | TODO |  |
| P10-03 | Dashboard: Sales This Month, Meters This Month | Part 4 | BR-13 | P7-03, P7-14, P5-24 | DA | Returns are subtracted; month boundary tested | TODO |  |
| P10-04 | Dashboard: Pending Boras, Pending Sizings, Looms Running/Stopped/Idle, Pending Sales | Part 4 | BR-29 | P6-02, P5-35 | DA | Counts match fixtures; 30-day than age | TODO |  |
| P10-05 | Dashboard: Today's Gatepasses, Pending Exits | Part 4 | BR-73 | P9-08 | DA | Counts match fixtures | TODO |  |
| P10-06 | Dashboard: who-owes-us / we-owe lists with Pay / Receive buttons | Part 4 | BR-03 | P8-09, P8-15, P10-01 | DA | Button opens the payment screen with the party chosen | TODO |  |
| P10-07 | Dashboard: card visibility per role and first load time | Part 4; Part 12 §9.2 | PERM-01, PERM-12 | P10-01, P10-02, P10-03, P10-04, P10-05, P1-07 | SE, PE, QA | Test per role; load within performance budget | TODO |  |
| P10-08 | Dashboard: Cost per Meter (month to date) card | Part 4 | FIN-56 | P8-55, P10-07 | DA, SE | Needs view_costs_profit; editable per role (PD-08) | TODO |  |
| P10-09 | Dashboard: Expenses This Month card | Part 4 | FIN-42 | P8-37, P8-46, P10-07 | DA, SE | Needs view_salaries; editable per role (PD-08) | TODO |  |

## Phase 11: Reports (PRD Part 11)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P11-01 | Report framework: date range, filters, totals, print, permission flags | Part 11 | BR-90, BR-91 | P3-12, P1-03 | DA, FB | Test report renders, totals and hides flagged columns | TODO |  |
| P11-02 | Report export to PDF and Excel | Part 11 | BR-90 | P11-01 | DA | Exported files reopen with the same totals; runs off the UI thread | TODO |  |
| P11-03 | Report: Daily Production and Loom Efficiency | Part 11 (8.x) | BR-90, F-15 | P11-02, P5-24 | DE, DA, QA | figures match fixtures vs target | TODO |  |
| P11-04 | Report: Weaver Performance and Stop Analysis | Part 11 (8.x) | BR-91 | P11-02, P5-24, P5-31, P8-51 | DE, DA, QA | B-grade %, stop minutes by reason; wages hidden without permission | TODO |  |
| P11-05 | Report: Beam Report | Part 11 (8.x) | F-10 | P11-02, P5-31 | DE, DA, QA | per beam lot, loom, meters, thans, used vs expected | TODO |  |
| P11-06 | Report: Yarn Stock and Ageing; Beam and Stock Movements | Part 11 (8.x) | INV-R1 | P11-02, P6-04, P6-06, P6-10 | DE, DA, QA | age = today - bora date | TODO |  |
| P11-07 | Report: Grey Cloth Stock, Ageing and Stock Value | Part 11 (8.x) | BR-91 | P11-02, P6-08, P8-55 | DE, DA, QA | age from doff date; value hidden without view_costs_profit | TODO |  |
| P11-08 | Report: Sizing Wastage | Part 11 (8.x) | F-08, F-09 | P11-02, P5-14 | DE, DA, QA | per sizing party | TODO |  |
| P11-09 | Report: Bana Wastage | Part 11 (8.x) | F-18 | P11-02, P5-24 | DE, DA, QA | issued vs expected per loom and quality | TODO |  |
| P11-10 | Report: Job Work Reconciliation | Part 11 | F-35 | P5-41, P11-02 | DE, QA | Per client order identity holds (PD-25) | TODO |  |
| P11-11 | Report: Party Balances | Part 11 (8.x) | BR-03 | P11-02, P8-22 | DE, DA, QA | balance and % of limit | TODO |  |
| P11-12 | Report: Receivable and Payable Aging | Part 11 (8.x) | F-34, BR-92 | P11-02, P8-12, P8-02 | DE, DA, QA | buckets for both basis settings (EQ-04) | TODO |  |
| P11-13 | Report: Cheque Report; Cash and Bank daily/monthly | Part 11 (8.x) | FIN-12, F-29 | P11-02, P8-19, P8-26 | DE, DA, QA | totals match books | TODO |  |
| P11-14 | Report: Expenses by Head; Salaries and Wages | Part 11 (8.x) | FIN-42 | P11-02, P8-37, P8-46, P8-51 | DE, DA, QA | by head and For Month; salary hidden without view_salaries | TODO |  |
| P11-15 | Report: Monthly Cost Sheet and Cost per Meter by Quality | Part 11 (8.x) | BR-91, F-32 | P11-02, P8-60 | DE, DA, QA | equals the Cost Sheet page | TODO |  |
| P11-16 | Report: Sales by buyer/quality/month and Profit by Month | Part 11 (8.x) | F-33 | P11-02, P7-05, P7-14, P8-55 | DE, DA, QA | average rate and profit; hidden without view_costs_profit | TODO |  |
| P11-17 | Report: Sales Tax (shown only when tax is enabled) | Part 16 Q8 | BR-90 | P7-22, P11-02 | DE, DA, QA | Totals equal tax on invoices | TODO |  |

## Phase 12: Admin: Settings and Audit (PRD Part 12)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P12-01 | Settings page: factory name, address, NTN, logo | Part 12 §9.4 | BR-14 | P3-01, P1-01, P2-10 | FB, DA | pytest-qt: saved and used by report headers | TODO |  |
| P12-02 | Settings page: operating defaults, alerts, shifts, targets, pick unit, overhead sharing | Part 12 §9.4 | BR-14, PERM-05 | P3-01, P1-01 | FB, DA, QA | Each value changes the behaviour that reads it | TODO |  |
| P12-03 | Settings page: number series prefixes | Part 12 §9.4 | BR-08 | P3-02, P12-02 | FB | New prefix applies to new documents only | TODO |  |
| P12-04 | Manager can edit own entries same day (default Off) | Part 12 §9.2, §9.4 | PERM-05 | P12-02, P5-05, P7-07 | SE, TI, QA | Tests: off refuses; on allows own entry same day only, on server too | TODO |  |
| P12-05 | Audit Log: append-only on server, read RPC, old and new values, reason | Part 12 §9.3 | PERM-10, PERM-11, BR-10 | P3-08 | SE | SQL test: no role can update or delete; Owner and Accountant read | TODO |  |
| P12-06 | Audit Log page with filters | Part 12 §9.3 | PERM-10 | P12-05, P1-01 | FB, DA | pytest-qt: read-only list; hidden for Manager and Viewer | TODO |  |
| P12-07 | Permission matrix test over every screen and RPC | Part 12 §9.2 | PERM-E1, PERM-E6 | P9-08, P8-60, P12-06, P6-20 | QA, SE | Generated test green at service and RLS level | TODO |  |

## Phase 13: Golden scenario (PRD Part 13)

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P13-01 | Golden fixtures: masters for Q-01, parties, looms, employees, accounts | Part 13 | BR-12 | P4-07, P4-13, P4-10, P4-19, P4-04 | QA, DE | Fixture loads on a fresh database | TODO |  |
| P13-02 | Golden steps 1-6 (BE-0045 to TH-0510) offline | Part 13 | BR-09, INV-R1, INV-R4 | P13-01, P5-31 | QA | Every stock, money and status value of steps 1-6 asserted (except bana waste) | TODO |  |
| P13-03 | Golden steps 7-10 (SA-0033, cheque, PAY-0090) | Part 13 | F-25, FIN-10, FIN-12 | P13-02, P8-19, P8-09, P7-04 | QA | Balances -100,000, -40,000, 80,000; bank from lines (PD-19) | TODO |  |
| P13-04 | Backward and forward trace from TH-0505 with users | Part 13 | BR-09 | P13-03 | QA | Trace test reaches INV-7781 and RCV-0051 | TODO |  |
| P13-05 | Golden data synced to a staging project and reconciled on server and second PC | Part 13 | SYNC-04, SYNC-11, INV-R9, FIN-E4 | P13-03, P10-07, P3-10, P2-14, P2-16, P3-13, P2-18 | QA, OS | Server and pulled database match; reconciliation shows zero differences | TODO |  |
| P13-06 | Golden assertions for waste: +9.8 bana and total 23.0 lbs | Part 13 | INV-R6 | P13-02, P5-27 | QA | Waste equals 23.0 after Beam Finished under the default timing (PD-06) | TODO |  |

## Phase 14: Packaging and release

| ID | Step | PRD section | Rule IDs | Depends on | Skills to use | Done when (testable) | Status | Evidence |
| --- | --- | --- | --- | --- | --- | --- | --- | --- |
| P14-01 | Performance benchmarks on reference factory hardware | ADR-0001 | SYNC-16 | P13-03 | PE | Cold start, 40-loom save, stock and ledger load within budgets | TODO |  |
| P14-02 | Release configuration (URL + publishable key), staging and production projects | ADR-0001 | PERM-E4 | P13-05 | RE, SE | Secret scan of installer and repo is clean; migrations applied to staging | TODO |  |
| P14-03 | Versioning, changelog, icon and version resource | ADR-0001 | SYNC-17 | P0-15 | RE | Version shown in app and installer matches the tag | TODO |  |
| P14-04 | Windows installer on a clean VM: install, first run, Bora with photo, sync, uninstall | ADR-0001 | SYNC-14 | P0-17, P14-02, P14-03, P13-05 | RE, QA | RELEASE_CHECKLIST §3 results recorded; data kept | TODO |  |
| P14-05 | Linux build verified on a clean machine | ADR-0001 | SYNC-14 | P0-16, P14-02, P14-03 | RE, QA | Built on the oldest supported system (not this Debian 13 PC, glibc 2.41); same steps on a clean VM; data in per-user folder | TODO |  |
| P14-06 | Path, Urdu user name and 100/125/150% scaling checks | Part 12 §9.4 | SYNC-17 | P14-04 | QA, DA | PRODUCTION_QA_CHECKLIST §6 lines recorded | TODO |  |
| P14-07 | Backup and restore from the app and by script, server dump restore drill | ADR-0001 | SYNC-17 | P13-05, P0-06 | RE | Restore then reconciliation passes, including images | TODO |  |
| P14-08 | Upgrade test with unsynced outbox rows; rollback plan | ADR-0001 | SYNC-17 | P14-04, P14-07 | RE, QA | Rows survive and sync; previous installer reinstall tested | TODO |  |
| P14-09 | Several PCs writing offline: device code in numbers and server re-check | ADR-0001 | SYNC-09, SYNC-13 | P3-02, P13-05, P3-14, P2-18 | OS, TI | Two PCs sync with no duplicate numbers; PC duties and twopc tests pass on a staging project (EQ-02, EQ-03) | TODO |  |
| P14-10 | Restrict local data to the Windows/Linux user; keep an encryption switch point | ADR-0001 | SYNC-20 | P14-04 | SE, RE | Permissions test passes; encryption is not built (EQ-07) | TODO |  |
| P14-11 | Scheduled daily local backup with retention | ADR-0001 | SYNC-17 | P14-07 | RE | Daily backup, 30 days kept, folder and days in Settings (EQ-08) | TODO |  |
| P14-12 | Verify the OS list | ADR-0001 | SYNC-17 | P14-05, P14-04 | RE, QA | Windows 10 and 11, Ubuntu 22.04+, Debian 12+ pass the install test; list editable (EQ-09) | TODO |  |
| P14-13 | Optional code signing in the build | ADR-0001 | SYNC-17 | P14-04 | RE | Signs when a certificate is configured; otherwise publishes SHA-256 checksums (EQ-12) | TODO |  |
| P14-14 | Precision and rounding from Settings | Part 14 | FIN-E3, INV-E5 | P13-03 | DE, QA | Full precision stored; places and line/total rounding switchable; posted documents never rewritten (EQ-01) | TODO |  |
| P14-15 | PRODUCTION_QA_CHECKLIST.md completed with evidence and signed | Part 13 | PERM-E6, INV-R9 | P13-04, P12-07, P14-01, P14-06, P2-11, P14-09, P3-15, P2-17 | QA | Every line has a test id or report; sign-off table filled | TODO |  |
| P14-16 | RELEASE_CHECKLIST.md completed; client delivery and post-install smoke | ADR-0001 | PERM-03, SYNC-17 | P14-15, P14-08, P14-04 | RE | Sign-off table filled; checksums published; every step is DONE or deferred in writing; Flexible options reviewed with the client | TODO |  |

## Change log

| Date | What changed |
| --- | --- |
| 17 Dec 2026 | Roadmap created from a read of the PRD, rules and code. 11 of 301 steps DONE (checked by running tests, ruff, mypy, validator and oracle). Server SQL, CI and installers not verified. Added PD-21 to PD-28, EQ-11 and EQ-12 to `OPEN_QUESTIONS.md`. |
| 17 Dec 2026 | Owner decision: flexible defaults for every open item, offline login in scope. All blocked steps moved to TODO; added steps for optional sales tax and the offline and user screens. |
| 17 Dec 2026 | ADR-0002 (clashes and offline users): added P1, P2 and P3 steps; offline login limit 3 days. Fixed a resent refused document being marked synced (P2 step DONE, 28 tests pass). |
| 17 Dec 2026 | Added STATUS.md, SESSION_LOG.md and the /start, /wrap-up, /status commands; git initialised (P0-15 IN PROGRESS); Next 5 limited to steps whose dependencies are DONE. |
| 17 Dec 2026 | Phase 0: P0-06, P0-09, P0-16 DONE (43 tests: 42 pass, 1 staging test skipped). Gateway error mapping fixed. Flexibility rule added to CLAUDE.md. Kept local: no GitHub, no Supabase project. |
| 17 Dec 2026 | P0-10 and P0-12 DONE (development project connection; server SQL on PostgreSQL 17). Phase 0 is 15/17, not complete: P0-15 and P0-17 open. |
| 17 Dec 2026 | **Phase 0 complete (17/17).** P0-15: private GitHub repo and green CI. P0-17: Windows installer built on CI; developer tools excluded from builds. |
| 17 Dec 2026 | **Phase 1 complete (19/19).** Sign-in (online and offline), the full permission table, custom roles, Users and Roles pages, two Edge Functions. Added PD-29 and PD-30. Server migrations 20261218 to 20261227 and both functions are NOT applied to the development project yet. |
| 17 Dec 2026 | P2-13 DONE: the outbox records author and depends-on (local migration 0003). Phase 2 is 2/18. |
| 17 Dec 2026 | P2-14 DONE: each entry uploads only under its author's session. Phase 2 is 3/18. |
| 17 Dec 2026 | P2-15 DONE. Phase 2 is 4/18. |
| 17 Dec 2026 | P2-01 DONE. Phase 2 is 5/18. |
| 17 Dec 2026 | P2-02 DONE. Phase 2 is 6/18. |
| 17 Dec 2026 | P2-03 DONE. Phase 2 is 7/18. |
| 17 Dec 2026 | P2-04 DONE. Phase 2 is 8/18. |
| 17 Dec 2026 | P2-05 DONE. Phase 2 is 9/18. |
| 17 Dec 2026 | P2-06 DONE. Phase 2 is 10/18. |
| 17 Dec 2026 | P2-17 DONE. Phase 2 is 11/18. |
| 17 Dec 2026 | P2-16 DONE. Phase 2 is 12/18. |
| 17 Dec 2026 | P2-18 DONE. Phase 2 is 13/18. |
| 17 Dec 2026 | P2-11 DONE. Phase 2 is 14/18. |
| 17 Dec 2026 | P2-07 DONE. Phase 2 is 15/18. |
| 17 Dec 2026 | P2-08 DONE. Phase 2 is 16/18. |
| 17 Dec 2026 | P2-09 DONE. Phase 2 is 17/18. |
| 17 Dec 2026 | P2-10 DONE. Phase 2 is 18/18. |
