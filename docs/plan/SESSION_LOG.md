# StockFlow Session Log (newest first; append only)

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
