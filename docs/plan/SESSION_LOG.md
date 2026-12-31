# StockFlow Session Log (newest first; append only)

## 2026-12-27: documentation finalization (Operations, Processing, Inventory)

- **Done:** known-defects register rewritten in English and Hinglish; developer checklist, screenshot notes and `docs/manual/Documentation_QA_Report.md` updated; build tooling fixes (brand file check, fixed Last Verified Date, `validate_pack` skips `docs/manual/`). No application or test code changed; no roadmap step changed status.
- **Checks:** pytest 5 failed, 1895 passed, 102 skipped, 1 deselected (hangs); 4 failures and the hang come from the uncommitted weaving checks, the PDF test fails on `8810ced` too (offscreen Qt on Windows has no fonts). ruff, format, mypy clean; validate_pack 676/676. Server SQL and Deno not run (tools not on PATH).
- **Open:** 17 client answers, 10 defects, native Hinglish review. `docs/manual/`, `tools/docs_*` and `public/` are not in git.

## 2026-12-24: weaving links
- **Steps:** none changed status.
- **Changed:** `ops/weaving_checks.py` (new), weaving, sizing, direct beam, queries, sales, finance, masters and stock report; switch `weaving_checks`; settings `beam_pickup_alert_pct`, `beam_unwoven_alert_pct`, `pick_counter_tolerance_pct`; server 20270193 (not applied to `stockflowdev`); `tests/test_weaving_bridges.py`, `supabase/tests/zz_weaving_checks_test.sql`.
- **Checks:** see STATUS.
- **Next session first:** apply 20270193 to `stockflowdev` when the owner agrees.

## 2026-12-24: acceptance tests for every phase
- **Steps:** MS, PF, PY, OP, PC, IV, 7, 8, 10, 11, 12 DONE; P13-01 to 04, 06 to 08 and P14-07, 09, 10, 11, 14 DONE.
- **Changed:** `tests/test_accept_*.py`, `tools/gen_parity_test.py` (now also compares the two Integrity Checks), server 20270181 to 20270192 (applied to `stockflowdev` the same day), app fixes listed in STATUS, PD-97.
- **Checks:** pytest 1877 passed, 101 skipped; server SQL passed; ruff, mypy clean; validate_pack 676/676; Linux package built.
- **Next session first:** check screens by eye; push when the owner confirms.

## 2026-12-24: testing pass
Ran the whole suite and fixed every failure (first run: 37 failed, 27 errors). Added migrations 20270179 and 20270180 (not applied to stockflowdev), a Detail View fixture with every document type, broken-row tests for all 21 integrity checks, and `tests/test_every_screen.py`. Final: 1609 passed, 101 skipped, then 9 more in the new file; server SQL passed. No ROADMAP status changed. Nothing committed.
Later: applied 20270179 and 20270180 to stockflowdev, built pages on first open (start-up 29 s to 1.3 s), fixed the dashboard card overlap, ran Deno tests, benchmark, a live download and a Linux build.

## 2026-12-23: coding gaps closed, no tests
- **Steps:** evidence updated for P8-59, P7-02, P7-10, P7-21, P7-25, IV-13, IV-18, MS-04, P13-04, P14-14 (all still CODED (untested)).
- **Changed:** `ops/final_cost.py`, sales, job work delivery, Received Now receipt, challans, Sales Invoice page, Detail View, opening steps, server 20270176 to 20270178.
- **Checks:** ruff, mypy, help texts 1138/1138, validate_pack 676/676. No tests run.
- **Next session first:** the testing pass.

## 2026-12-23: IV-10, P7-23, Phases 13 and 14 coded without tests
- **Steps:** IV-10, P7-23, P13-01 to P13-08, P14-01 to 03, 07 to 11, 13, 14: CODED (untested). P14-04, 05, 06, 12, 15, 16: TODO (manual).
- **Changed:** waste sale (`ops/waste.py`, `ops/service.py`, server 20270175), sales tax hidden when off, `services/backup.py`, Settings Backup tab, release settings, icon, build scripts, benchmark, `docs/ROLLBACK.md`, `CHANGELOG.md`, `tests/test_golden.py`, `tests/test_release.py`.
- **Checks:** ruff and mypy on src, validate_pack 676/676. No tests run (user). `tools/make_icon.py` was run.
- **Next session first:** the testing pass.

## 2026-12-23: Phase 12 coded without tests
- **Steps:** P12-01 to P12-07: CODED (untested).
- **Changed:** `ui/pages/settings.py`, `ui/pages/audit_log.py`, `services/audit_log.py`, `services/letterhead.py`, printouts and report headers, `domain/money.py` rounding, Dashboard awaiting-dispatch alert, server migration 20270174, `tests/test_permission_matrix.py`, `supabase/tests/zz_permission_matrix_test.sql`.
- **Checks:** ruff, format, mypy. No tests run (user). Server SQL never executed. Neither page opened.
- **Choices:** logo stored inside the setting; rounding applies to lists, totals, PDF and print; offline Audit Log shows this PC only.
- **Next session first:** Phase 13, or the testing pass.

## 2026-12-23: Phase 11 coded without tests
- **Steps:** P11-01 to P11-22: CODED (untested).
- **Changed:** new `services/reports/` (44 reports), `ui/pages/reports.py`, `ui/main_window.py`. No migration.
- **Checks:** ruff, format, mypy, report field keys exist. No tests run (user). No report page opened.
- **Choices:** Gate reports under Reports > Stock; aging basis picked on screen; Profit by Sale Type shares an invoice's cost over its lines by amount.
- **Partial:** report columns have no field help.
- **Next session first:** Phase 12, or the testing pass.

## 2026-12-23: Phase 10 coded without tests
- **Steps:** P10-01 to P10-04, P10-07 to P10-13: CODED (untested).
- **Changed:** `services/dashboard.py`, `ui/pages/dashboard.py`, server migration 20270173, card field keys and help, settings `unsold_stock_days` and `dashboard_pending_exits`.
- **Checks:** ruff, format, mypy, help-text check, validate_pack. No tests run (owner). Server SQL never executed.
- **Partial:** Integrity Alerts reads the newest server run only; first load time not measured.
- **Next session first:** Phase 11, or the testing pass.

## 2026-12-23: Phase 8 coded without tests
- **Steps:** P8-03 to P8-06, P8-10 to P8-39, P8-54, P8-55, P8-57 to P8-64: CODED (untested).
- **Changed:** `services/ops/finance.py`, `finance_queries.py`, `ui/pages/finance.py`, server migration 20270172, finance field keys and help, two integrity checks. No local migration.
- **Checks:** ruff, format, mypy, help-text check, validate_pack 676/676. No tests run (owner). Server SQL never executed.
- **Partial:** P8-59 does not rewrite processed-lot costs or mark invoices provisional; the Cost Sheet page has no notes or last-month figures.
- **Next session first:** Phase 10, or the testing pass.

## 2026-12-23: Phase PF coded; tests postponed
- **Steps:** DONE: PF-03, PF-06, PF-07, PF-08, PF-09, PF-14, PF-15, PF-16, PF-17. CODED (untested): PF-10, PF-11, PF-12, PF-18, PF-19, PF-20, PF-21, PF-22. MS-01 and MS-02 in progress. Overall 197 DONE and 8 CODED of 436 active steps (45% done).
- **Decision (owner):** skip tests for now, write the code of the phases first, then one testing pass of 1 to 2 days. Steps coded this way are "CODED (untested)": they count as a met dependency but are not DONE.
- **Changed:** local migrations 0031 to 0036; server migrations 20270137 to 20270143; Feature Control, Field Visibility, Field Help, Integrity Check and Approvals screens; shared list component with Excel and PDF export (`openpyxl` added); Detail View for every built document and master; `tools/check_help_text.py` (CI and `RELEASE_CHECKLIST.md`); `tests/conftest.py` (cause of the two intermittent page tests fixed); `OPEN_QUESTIONS.md` (PD-91 to PD-96); `docs/plan/`.
- **Tests:** last full run, at the end of PF-17: pytest 1111 passed, 1 skipped (no staging Supabase); server SQL passed. After that, for PF-19 only: its 16 tests and the server SQL checks passed; the full pytest was stopped. The other seven CODED steps have no tests. ruff, format and mypy clean after each.
- **Never run by any test:** local migrations 0034, 0035, 0036; server migrations 20270141, 20270142, 20270143.
- **Server:** nothing applied to `stockflowdev`. Nothing committed; all work is in the working tree of `phase-3-6`.
- **Next session first:** finish MS-01 and MS-02, then MS-03. In the testing pass, run the server SQL checks and the full pytest before writing new tests.

## 2026-12-22: Phase 6R complete
- **Steps:** P6R-02 to P6R-19 done (Phase 6R 19/19). Also PF-01, PF-02, PF-04, PF-05, PF-13, MS-05, MS-06, MS-07 and OP-13. Overall 188 of 436 active steps (43%).
- **Changed:** local migrations 0020 to 0030; server migrations 20270115 to 20270136; `services/feature_service.py`, `field_service.py`, `detail_service.py`, `services/ops/` (`board.py`, `debit_note.py` new); `ui/challan.py`, `ui/pages/detail_view.py`, `loom_status.py`, Lists page; `tools/gen_parity_test.py`, `tools/test_server_sql.sh`, `ci.yml` (stock upgrade check); tests; `OPEN_QUESTIONS.md` (PD-82 to PD-90); `docs/plan/`.
- **Tests:** pytest 960 passed, 1 skipped (no staging Supabase); ruff, format, mypy and validate_pack 676/676 clean; server SQL passed on PostgreSQL 17. Staging, Linux package and Deno tests not run.
- **Decisions:** the PF, MS and OP steps above were brought forward because Phase 6R steps needed them. Choices made on open points are in ROADMAP "Flexible options"; none is a client answer.
- **Server:** nothing applied to `stockflowdev`. Nothing committed; all work is in the working tree of `phase-3-6`.
- **Next session first:** PF-03. Ask the client PD-82 (double-beam loom) and PD-83 (finishing a beam).

## 2026-12-21: P6R-02 (in progress)
- **Steps:** P6R-02 written, not closed (no PostgreSQL on this PC).
- **Changed:** migration `20270115000000_permissions_v3.sql`, `tests/test_permission_migration.py`, `supabase/tests/roles_test.sql`, `setperm_test.sql`.
- **Tests:** pytest 605 passed, 1 skipped; ruff, mypy, validate_pack clean. Server SQL not run.
- **Next session first:** `tools/test_server_sql.sh`, then close P6R-02.

## 2026-12-21: P6R-01
- **Steps:** P6R-01 done (Sonnet subagent, reviewed).
- **Changed:** `domain/menu.py`, `domain/permissions.py`, `ui/pages/roles.py`, `ui/setup_dialog.py`, permission and UI tests, `supabase/tests/permissions_test.sql`.
- **Tests:** pytest 603 passed, 1 skipped; ruff, format, mypy, validate_pack 676/676. Server SQL not run.
- **Decisions:** Gatepass Register, Attendance and Lists are Owner only (PD-51). Code not committed.
- **Next session first:** P6R-02.

## 2026-12-21: re-plan for PRD v3
- **Steps:** none closed. ROADMAP rebuilt for PRD v3: 465 rows in 22 phases, 160 DONE (IDs, status and evidence unchanged), 29 Superseded by v3 (P6-22, P8-40 to P8-53, P8-56, P9-01 to P9-11, P10-05, P10-06), 276 TODO. New phases 6R, PF, MS, PY, OP, PC, IV; Sales, Finance, Dashboard, Reports, Admin, Golden and Packaging re-scoped to v3.
- **Changed:** `docs/plan/ROADMAP.md` (CC column, menu and V3_DELTA coverage tables, "How to run a step with Sonnet", Flexible options with OQ-10 to OQ-19, PD-42 to PD-81, EQ-13, "Answered by PRD v3"), `docs/plan/STATUS.md`, `SKILLS_README.md` (four new skill reference files). Earlier in the session: PRD v3 and Field Guide Markdown copies, V3_DELTA, ADR-0004, rule files, OPEN_QUESTIONS, skills and `tools/validate_pack.py`.
- **Tests:** no app code changed. Roadmap checked by script: summary totals equal row counts; every dependency exists, none cyclic, no TODO depends on a superseded step; every TODO has v3 §, Depends, Skills and Done when; all 72 sub-menus of Part 3 §3.1 and every non-"keep" V3_DELTA row mapped; CC-01 to CC-74 each assigned; NEXT STEP and Next 5 have all dependencies DONE. `pytest` fails one permission test (known, P6R-01).
- **Decisions:** Payroll phase placed before Operations and Processing (Doffing and In-house Packing post contract earnings); Dispatch Gatepass built on the existing gatepass tables plus a new migration; nothing committed.
- **Server:** nothing applied to `stockflowdev`.
- **Next session first:** P6R-01 with a Sonnet subagent, then P6R-04 to P6R-07.

## 2026-12-18: Phase 6 (Inventory), Phase 5 closed
- **Steps:** P5-44 (cost fields kept off roles without view_costs_profit), P6-01 to P6-21, P7-17, P7-18 and P5-43 done. P6-22 not started.
- **Changed:** `services/inventory/` (filters, stock), `services/ops/inventory.py` (WasteSale, StockAdjustment, JobWorkDelivery), `services/reconciliation.py` (INV-R4, R5), `ui/pages/stock_page.py`, `ui/pages/operations.py`, `ui/main_window.py`; server migrations 20270112 (cost privacy), 20270113 (inventory), 20270114 (job delivery); parity scenario; OPEN_QUESTIONS PD-39 to PD-41.
- **Tests:** pytest 588 passed, 1 skipped; ruff, format, mypy and validate_pack 577/577 clean; server SQL passed on PostgreSQL 16 (earlier runs used 17).
- **Decisions:** Phases 3 to 5 committed locally on branch `phase-3-6` (nothing pushed); P7-17/18 brought forward, screen P7-19 stays in Phase 7.
- **Server:** nothing applied to `stockflowdev` (needs owner approval).
- **Next session first:** P6-22 (needs views for opening lots, beams and thans on both sides; opening movements use source `adjustment` because the source CHECK has no 'opening').

## 2026-12-18: Phase 5, operations
- **Steps:** P5-01 to P5-42 done; P8-01, P8-02, P8-07, P8-08, P8-09 done (needed by P5-06). P5-43 added (waits for P7-18).
- **Changed:** ADR-0003; local migration 0019; server migration 20270111 and small changes to the unapplied 20270106 and 20270107; `services/ops/`; `services/posting.py`; screens `ui/pages/document_page.py`, `operations.py`, `production.py`, `loom_board.py`, `payables.py`, `sizing_output.py`; `ui/label.py`; `tools/gen_parity_test.py`; tests; `OPEN_QUESTIONS.md` (PD-36 to PD-38); `docs/plan/`.
- **Tests:** pytest 549 passed, 1 skipped; ruff, mypy, validate_pack 577/577 and server SQL (PostgreSQL 17) passed; app started on an empty data folder. Staging, Linux package and Deno not re-run.
- **Decisions:** ADR-0003 (one document pipeline).
- **Server:** nothing applied to `stockflowdev`.
- **Next session first:** P6-01. Apply 20270102 to 20270111 to `stockflowdev` if the owner agrees, then try a Bora Entry between two PCs.

## 2026-12-18: Phase 4, masters
- **Steps:** P4-01 to P4-19 done. Phase 4 is 19/19.
- **Changed:** local migrations 0017 and 0018, server migration 20270110, `services/masters.py`, `services/party_service.py`, `ui/pages/master_page.py`, `ui/pages/parties.py`, `ui/forms.py`, `ui/main_window.py`, sync and conflict registrations, `domain/settings.py` (two settings), tests, `OPEN_QUESTIONS.md` (PD-33 to PD-35), `docs/plan/`.
- **Tests:** pytest 448 passed, 1 skipped; ruff, mypy, validate_pack and server SQL (PostgreSQL 17) passed.
- **Decisions:** none.
- **Server:** nothing applied to `stockflowdev`.
- **Next session first:** P5-01. Apply 20270102 to 20270110 to `stockflowdev` if the owner agrees.

## 2026-12-18: Phase 3 started
- **Steps:** P3-01 to P3-15 done. Phase 3 is 15/15.
- **Changed:** local migrations 0012 to 0016, server migrations 20270104 to 20270109, books, posting, pull, reconciliation, formulas, form widgets, PC duties, duplicate warnings, local migration 0011, server migration 20270103, `infrastructure/db/connection.py` (`DECTEXT`), `services/number_series.py`, local migration 0010, `domain/settings.py`, `services/settings_service.py`, local migration 0009, server migration 20270102, `sync/worker.py`, `services/conflict_service.py`, `services/auth_service.py`, `ui/pages/conflicts.py`, tests, `OPEN_QUESTIONS.md` (PD-31, PD-32), `docs/plan/`.
- **Tests:** pytest 380 passed, 1 skipped; ruff, mypy, validate_pack and server SQL (PostgreSQL 17) passed.
- **Decisions:** none.
- **Server:** nothing applied to `stockflowdev`.
- **Next session first:** P4-01. Apply 20270102 to 20270109 to `stockflowdev` if the owner agrees.

## 2026-12-17 (6): Phase 2 started
- **Steps:** P2-13 to P2-18, P2-01 to P2-11 done. Phase 2 is 18/18.
- **Changed:** local migration 0003, `sync/outbox.py`, `services/party_service.py`, `tests/test_outbox_author.py`, `sync/engine.py`, `supabase_gateway.py`, `tools/dev_sync.py`, `tests/test_upload_author.py`, `docs/plan/`.
- **Tests:** pytest 218 passed, 1 skipped; ruff, mypy, validate_pack and server SQL (PostgreSQL 17) passed; staging test passed; Linux package built and started; Deno not run (unchanged).
- **Decisions:** none. Older queued rows take their author from the local audit log.
- **Server:** at the owner's request, migration 20261217 was marked applied (it was already there), 20261218 to 20261227 pushed and `admin-users` deployed to `stockflowdev`. Staging test passed. Later 20261228 and 20261229 were applied too. Then 20261230, 20261231 and 20270101.
- **Next session first:** P3-01. Try the app against the server by hand (two PCs, a refused entry).

## 2026-12-17 (5): Phase 1, auth and roles
- **Steps:** P1-01 to P1-19 done (P1-19 taken after P1-05), one commit each.
- **Changed:** sign-in, offline sign-in, permission matrix, Users and Roles pages (`src/`), migrations 20261218 to 20261227, local migration 0002, `supabase/functions/`, CI job `edge-functions`.
- **Tests:** pytest 141 passed, 1 skipped; ruff, mypy, validate_pack, server SQL and Deno tests passed; Linux package built and started.
- **Decisions (project owner):** all 19 steps; code and tests only (nothing applied or deployed to Supabase); commit per step and push.
- **Added questions:** PD-29 (who holds the special flags), PD-30 (custom roles and user management).
- **Next session first:** P2-13. Ask the owner before applying migrations to the development project.

## 2026-12-17 (5): Phase 0 complete
- **Steps:** P0-15 and P0-17 done. Phase 0 is 17/17.
- **Changed:** `.github/workflows/ci.yml` (installer can be started by hand), `packaging/windows/build.ps1` (fails on errors), `packaging/pyinstaller/stockflow.spec` (no developer tools), `README.md`, `docs/plan/`.
- **Tests:** CI green on Windows, Linux and server SQL; installer built; Linux package rebuilt and started.
- **Decisions (project owner):** push the whole project to a private repository `0xalihaider/stockflowv2`.
- **Next session first:** P1-01.

## 2026-12-17 (4): connection test and server SQL
- **Steps:** P0-10 and P0-12 done. Phase 0 is 15/17.
- **Changed:** `tests/test_gateway.py` (staging test checks the exact reason), `docs/plan/`.
- **Tests:** pytest 42 passed, 1 skipped; staging test passed with `.env`; server SQL passed on PostgreSQL 17.12, unpacked from Debian packages into a temporary folder (nothing installed).
- **Decisions:** none.
- **Next session first:** P1-01. P0-15 and P0-17 need a GitHub remote.

## 2026-12-17 (3): development env file
- **Steps:** none closed; prepares P0-10.
- **Changed:** `env.example`, `.env` (ignored by git), `tools/dev_sync.py`, `.gitignore`, `CLAUDE.md`.
- **Tests:** existing checks re-run and clean; `dev_sync.py` not yet run against a real project.
- **Next session first:** once `.env` is filled, run the staging test and `dev_sync.py`.

## 2026-12-17 (2): Phase 0
- **Steps:** P0-06, P0-09, P0-16 done; P0-10, P0-12, P0-15 advanced.
- **Changed:** `tests/test_sync_worker.py`, `tests/test_gateway.py`, `tests/test_database.py`, `infrastructure/supabase_gateway.py`, `tools/test_server_sql.sh`, `CLAUDE.md`, `docs/plan/`.
- **Tests:** pytest 42 passed, 1 skipped; ruff and mypy clean; validate_pack passed; Linux package built and started; supabase tests not run.
- **Decisions (project owner):** when unclear, choose the more flexible option; stay local (no GitHub yet); no Supabase test project yet.
- **Next session first:** run `tools/test_server_sql.sh` if PostgreSQL is installed, else P1-01.

## 2026-12-17: roadmap, conflict design, progress tracking
- **Steps:** created the roadmap; P2-12 done; P0-15 started (git initialised).
- **Changed:** `docs/plan/` (ROADMAP, STATUS, SESSION_LOG), `CLAUDE.md`, `.claude/commands/`, `OPEN_QUESTIONS.md` (PD-21 to PD-28, EQ-11, EQ-12, answer log), `OFFLINE_SYNC_RULES.md` (SYNC-13, 19 to 25), `docs/adr/ADR-0002-conflicts-and-offline-users.md`, `src/stockflow/sync/engine.py`, `tests/test_offline_sync.py`.
- **Tests:** pytest 28 passed; ruff and mypy clean; validate_pack 577/577; supabase tests not run.
- **Decisions (project owner):** flexible, switchable defaults for every open item; offline login works (3 days, ADR-0002); the server decides clashes; PC duties; entries upload only under their author.
- **Next session first:** P0-09. Ask for PostgreSQL (P0-12) and a git remote (P0-15).

## 2026-12-27: software QA audit
Tested the working tree; no application code or test changed, nothing committed. Added `docs/qa/` (5 files). Server SQL tests ran on this PC with a bundled PostgreSQL. Open: fixes need the owner's authorisation (`docs/qa/Pre_Production_Fix_Plan.md`).

## 2026-12-27: Ubuntu Actions test failure

- Fixed `client_thans`: SQLite cannot resolve the outer processed-lot alias in a subquery `GROUP BY`; group by the matching stock-movement lot expression instead.
- Added a regression test for a client-owned processed lot with positive stock.
- Tests: 14 targeted passed; full pytest 1924 passed, 101 skipped; ruff, format, mypy, validate_pack, help-text, formula, loom, ERP and sync checks passed. Secret scan and CodeQL clean.
- Commit: `f529300`.

## 2026-12-28: BUG-13 fix

- Guard in `services/ops` and migration 20270194 (trigger); tests `test_bug13_processor_adjustment.py`, `zz_processor_adjustment_test.sql`.
- pytest 1901 passed, 5 failed (same as before), 102 skipped, 1 deselected; server SQL, ruff, mypy, validate_pack passed. Not committed.
- Committed `fcd6675` (BUG-13) and `2f11e15` (closed-issue adjustment, migration 20270195). Full run: 1906 passed, the same 5 failed. Not pushed.

## 2026-12-28: offline and sync audit

- Built and installed the app; two-PC rig on local PostgreSQL; SYNC-01 fixed; differing books are flagged; six reports in `docs/qa/`.
- Not committed. Supabase CLI not logged in.

## 2026-12-28: payment authorization, Pounds, docs

- Payment authorization behind a switch that is off (PD-100): signed-copy or direct approval, every outgoing payment gated, server migration 20270197 (not applied).
- "lbs" shown as "Pounds" in the app, server messages (20270198, not applied) and manual chapters; stored values unchanged.
- User Name sign-in: a gateway 401 no longer reads as a wrong password. Factory logo stored as WebP. First-Owner steps in `supabase/README.md`.
- Manual and docs site regenerated (216 pages, 0 problems). Checks: server SQL, ruff, mypy, validate_pack 676/676 and the new tests passed. Full pytest: result not yet recorded. Not committed; Windows and screens by eye not checked.

## 2026-12-28: Contract Rates display

Quality Master's Contract Rates fixed: one line per job, basis, grade and loom type, All qualities included, hidden without View Salaries or with Contract pay off, also in Quality Info; no migration. Full pytest 1953 passed (one a temporary screenshot test, since removed), 13 failed, 101 skipped. The 13 are tests not yet updated for payment authorization, Pounds and the WebP logo.

## Pre-deployment QA run, 2026-12-28 (not committed)
pytest 1964 passed, 0 failed, 103 skipped; server SQL, 12 Edge tests, ruff, mypy, validate_pack passed; Windows PyInstaller build starts. Fixed BUG-04, 05, 12 (migration 20270199 and `name-sign-in` not applied or deployed). Report: `docs/qa/Final_QA_Report_2026-12-28.md`. This supersedes the older check results above.

## 2026-12-28: Local data tied to its Supabase project (not committed)

Old records after a project change: the local database was not tied to a server, and the app's log shows it had only connected to the first development project. Now one local database per server (SYNC-33, `services/server_scope.py`, `tests/test_server_scope.py`). No server migration. Not checked: sign-in and upload against the new project; the existing Windows build still ships the first project's `release.toml`.

## 2026-12-28: Old records after project switch, second fix (not committed)

The first version of the per-server database still showed old records: this PC runs from `.devdata` (`STOCKFLOW_HOME`), a build without scoping had already signed in to the new project on that database, and "any one sign-in" then adopted it. Now the uploaders of the database must all be signed in for the server (key `bound_server`). Checked headless on the real `.devdata` and with the rebuilt `dist/StockFlow` on AppData: both open an empty database for `pxaylcnpmfnvkeajyaiu`. Open: sign-in and upload by a person; installer not rebuilt; migration 20270200 not applied to that project.

## Master implementation, Phase 1, 2026-12-28 (not committed)
Resume from `docs/qa/MASTER_IMPLEMENTATION_ROADMAP.md`. Done: SYNC-03 on non-Owner PCs (migration 20270200), PD-91 warning, BUG-16, 20, 21. pytest 1976 passed, 103 skipped; server SQL passed; ruff, mypy clean. Waiting on the owner: PD-91, BUG-09/10/11, server migrations.

## 2026-12-28: master implementation, Phases 2 to 4

Audit log delete guard (0059), PD-98 test, two-connection posting check, SYNC-04 and SYNC-07 fixed. pytest 1980 passed,
103 skipped; server SQL, ruff, mypy passed. Nothing committed or deployed. Next: SYNC-08, then Phase 5.

## 2026-12-28: SYNC-08

Held entries are listed in Sync conflicts. pytest 1986 passed, 103 skipped; ruff and mypy clean on the last run. Nothing committed or deployed. Next: SYNC-09, then Phase 5.

## Master implementation, SYNC-09 and security audit, 2026-12-29 (not committed)

SYNC-09 fixed; a PGRST202 fault in the line comparison fixed. pytest 1992 passed, 103 skipped; ruff, mypy clean.
Local audit: `docs/qa/Security_Audit_2026-12-29.md`. The `dist/` build of 28 Dec 23:59 predates these two fixes: do not
ship it; rebuild after review.

## Security hardening, 2026-12-29 (not committed)

SEC-01, 02, 05, 07 fixed locally; migrations 20270201 and 20270202 written, not applied; `name-sign-in` not deployed.
pytest 1994 passed, 103 skipped; server SQL, 14 Edge tests, ruff, mypy passed. Reports: `docs/qa/Security_Audit_2026-12-29.md`,
`Uninstaller_Audit_2026-12-29.md`, `Local_Encryption_Assessment_2026-12-29.md`. Do not ship `dist/`: it predates this.

## Readiness pass, 2026-12-29 (not committed)

Fixed: BUG-23 (opening a receivable bill froze the program) and BUG-24 (a damaged database could not be restored).
pytest 2003 passed, 103 skipped; ruff, mypy clean. Open list: `docs/qa/Production_Readiness_2026-12-29.md`.
`dist/` predates both fixes: do not ship it.

## Engineering and form layout pass, 2026-12-29 (not committed)

Two parallel workstreams: engineering (Other Sales freeze, single instance, damaged-database and restore safety,
uninstaller keeps backups, photo retry, unused Pillow removed, PD-91 analysis) and screens (sections, required marks and
closed groups on 50 document forms; no field lost or added). pytest 2020 passed, 103 skipped; ruff, format, mypy,
validate_pack 676/676. Server SQL and Edge tests not rerun. Not ready: `docs/qa/Production_Readiness_2026-12-29.md`.
Run `uv sync` before building; `dist/` is stale.

## PD-91 policy and development deployment, 2026-12-29 (not committed)

Money is no longer hidden from Manager or Accountant (temporary; PERMISSIONS_REFERENCE §7). Sales Invoice, Pay Worker,
payments, cheque and expense screens were driven with seeded data on the Windows renderer. pytest 2027 passed, 103
skipped; ruff, format, mypy, validate_pack, server SQL (local PostgreSQL 16) and docsite link check passed.
The owner confirmed `pxaylcnpmfnvkeajyaiu` (name `stockflowdev`; the CLI labels its environment "production") is the
development project. Migrations 20270200 to 20270203 applied; `admin-users` and `name-sign-in` deployed. Not yet done:
sign-in and the hosted checks in `docs/qa/Verification_Plan_Windows_and_Staging.md`, any installer test.

## Windows installer verification, 2026-12-29 (not committed)

Built and installed the program with a test AppId; upgrade, schema step, backup and restore passed. Found and fixed: crash on a damaged database when a server is configured; `--debug` logging headers. pytest 2029 passed, 103 skipped. Not ready: signed-in and offline checks of the installed program, clean PC, production project. See `docs/qa/Production_Readiness_2026-12-29.md`.

## Signed-in verification on the development project, 2026-12-29 (not committed)

Offline entry, upload, WebP, figures across three copies, roles and integrity passed. Open P1: User Name sign-in fails hosted (fix written: migration 20270204 and `name-sign-in`, not applied or deployed); synced receipts cannot be viewed. Not ready. Report: `docs/qa/Production_Readiness_2026-12-29.md`; data: `docs/qa/TEST_Data_Log_2026-12-29.md`.

## Receipt viewing and PD-91 amounts, 2026-12-29 (not committed)

Built: receipts open from any authorized PC, on demand and offline afterwards; Manager and Accountant entry amounts
(migration 20270205, not applied). Build tests 2036 passed, 103 skipped; server SQL passed. Checked with the packaged
program, not an installed one. Open: apply 20270204 and 20270205 and redeploy `name-sign-in` (owner approval); Manager
amounts stay empty after sync until then. See `docs/qa/Production_Readiness_2026-12-29.md`.

**Incident, 05:16:** the real installation's program files were overwritten with this unreleased build. Its data is unchanged (schema 56). Do not start it before deciding: it would upgrade the data to 59. See the report.

## Final verification, version 0.2.0, 2026-12-29 (not committed)

Fixed BUG-09, 10, 11, 19, SEC-11, installer, build script and restore faults. pytest 2043 passed, 103 skipped; server
SQL, ruff, mypy, validate_pack passed; install, upgrade, restore and uninstall checked with a test identity. **Not
ready:** migrations 20270204 to 20270207 and `name-sign-in` not on the server, no production project, no Linux, clean
PC or signed-in check of this build. Report: `docs/qa/Final_Verification_2026-12-29.md`.

## Development deployment and release pass, 2026-12-29 (not committed)

Migrations 20270204 to 20270207 applied to development and `name-sign-in` deployed (version 3), after a verified dump.
Found P1: any user could create a payment invoice by direct call; fixed by migration 20270208, **not applied**.
pytest 2043 passed, 103 skipped; server SQL, 14 Edge tests, ruff, mypy passed; test installer checks passed.
**RED:** no production project, 0208 not applied, installed program not signed in, no clean PC, uncommitted.
Report: `docs/qa/Final_Verification_2026-12-29.md`.

Update: migration 20270208 applied to development and verified through the API. Still RED: no production project.

## Documentation portal, 2026-12-29 (not committed)

Guides added in `docs/manual/guides/` (site: 426 pages, 0 link problems); screen chapters corrected; client name masked
in 228 screenshots. Report and suspected defects: `docs/manual/guides/21-verification/index.md`. Fix first: Sizing Input
crashes on an Opening Stock yarn lot. Do not run `tools/gen_docs.py`: it overwrites the corrected manual.

## 2026-12-30: client feedback (Yarn Types, Lot Number rule, WhatsApp share)

Cause of missing types: `YARN_TYPES` tuple in the Bora grid, Bora service, Quality Master and server. Now all read the
Lists master. Added per-type Lot Number rule (app, service, server) and share links (hashed token, expiry, revoke,
`share-entry` function). Server SQL checks run on Windows on a portable PostgreSQL 16; Deno 18 passed. Nothing
deployed or committed.

## Weight units and development deployment, 2026-12-30 (not committed)

Each Bora Entry line has its own Weight Unit (PD-103); typed values are kept and converted once to Pounds
(`domain/units.py`, migration 20270211). pytest 2077 passed, 103 skipped; server SQL, ruff, format, mypy passed.
Migrations 20270209 to 20270211 applied to `stockflowdev` after a dump (`~/stockflow-backups`, outside the repo) and
`share-entry` deployed; schema, grants and a rolled-back behaviour test checked there. This supersedes "not applied or
deployed" above. **Open:** signed-in sync, a committed entry, the link page on a phone, a WhatsApp send, a second PC.
Production untouched. The repo's Supabase CLI link points at **Production**: do not run `db push` from the repo.

## Minimum bag stock alerts, 2026-12-30 (not committed, not deployed)

Built: Owner-only limits per Yarn Type (setting `min_bag_stock`), alerts from the stock book (`services/min_stock.py`,
none stored), Yarn Stock > Minimum Bags, a dashboard card and a status bar warning, switch `min_bag_alerts` (PD-104).
Server migration 20270212 **not applied**; no local migration. Deploy it before shipping this build.
