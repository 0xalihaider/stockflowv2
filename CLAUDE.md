cla# CLAUDE.md: StockFlow ERP

StockFlow is a desktop ERP for a Pakistani power-loom weaving factory. It follows PRD v3 (21 Dec 2026), which has ten modules:

1. **Dashboard**
2. **Operations**: Bora Entry (no gatepass), Yarn Purchase Return, sizing, Direct Beam Receipt, beams, Daily Production, Doffing (which creates contract earnings), Loom Status Board, Job Work Orders.
3. **Processing**: printing and packing at outside processors or in-house.
4. **Inventory**: yarn, beams, and cloth by stage (grey, printed, packed, fents). It also covers waste and Waste Disposal, Than Tools, Yarn Use Change, Stock Adjustment and Opening Stock.
5. **Sales**: invoices for grey, printed and packed cloth; the **Dispatch Gatepass**, which is the only gatepass; returns; job-work delivery; Other Sales.
6. **Finance**: bills, partial payments, cheques, cash and bank, expenses, monthly cost sheet.
7. **Workers and Payroll**: salary and contract workers, rate card, attendance, advances and loans, pay sheets, Worker Ledger (khata).
8. **Masters**
9. **Reports**
10. **Admin**: users and roles, Field Visibility, Feature Control, Field Help in English and Urdu, Audit Log, Integrity Check, Settings.

Every list opens a Detail View, and every optional feature has a switch with a defined "off" behaviour. The app is built for real client deployment and must work **fully offline and fully online**: Windows first (installer), Linux supported.

## Where we are (read first)

@docs/plan/STATUS.md
Full plan: docs/plan/ROADMAP.md. History: docs/plan/SESSION_LOG.md.
Rules: at session start, read STATUS.md and continue the IN PROGRESS step, or else NEXT STEP; work on
one step at a time; never skip a step whose dependencies are not DONE; before ending (or when I say
"wrap up"), run the checks, then update ROADMAP.md (status + evidence + summary), STATUS.md, and add a
SESSION_LOG entry. Never mark DONE without proof.

## Sources of truth (in order)

1. `docs/prd/StockFlow-PRD-v3.md` (PRD v3, 21 Dec 2026; it replaces v2 and can be read on its own). The PDF copy (`StockFlow-PRD-v3.pdf`) is the client-facing version, and if the Markdown and the PDF differ, the PDF wins. **The PRD wins every conflict.**
   - `docs/prd/StockFlow-FieldGuide-v2.md` (High-Level Field Guide v2.0, PDF `StockFlow-HighLevel-v2.pdf`) lists the fields of each sub-menu. It ranks below the PRD; the known differences are in `V3_DELTA.md` §D2.
   - `docs/prd/V3_DELTA.md` maps every v2 → v3 change to rule IDs, built code and roadmap steps. It is a map and decides nothing.
   - `docs/prd/archive/` holds PRD v2. It is history only; do not build from it.
2. `docs/adr/` decisions: ADR-0001 (stack and offline-first architecture), ADR-0002 (conflicts and offline users), ADR-0003 (document pipeline) and ADR-0004 (PRD v3 adoption: Feature Control, Field Visibility, retiring v2 features, processing stock places).
3. Rule files at the repo root: `BUSINESS_RULES.md`, `FORMULAS_REFERENCE.md`, `INVENTORY_RULES.md`, `FINANCIAL_RULES.md`, `PERMISSIONS_REFERENCE.md`, `OFFLINE_SYNC_RULES.md`.
4. Skills in `.claude/skills/` (procedures; they cite rule IDs instead of restating rules). Generic skills (`loom-management-expert`, `manufacturing-erp-business-logic-expert`, `desktop-erp-architecture-expert`) give background and options; StockFlow rules win over them.
5. `OPEN_QUESTIONS.md`: everything not decided.

If two of these disagree, follow the higher one and add a PD item to `OPEN_QUESTIONS.md`. Never fix a disagreement silently.

## Stack (ADR-0001)

| Area      | Choice                                                                                                            |
| --------- | ----------------------------------------------------------------------------------------------------------------- |
| Python    | 3.14 (`.python-version`), managed by **uv** (`pyproject.toml`, committed `uv.lock`)                               |
| UI        | PySide6 6.12, Qt Widgets, model/view; all I/O off the UI thread (`ui/workers.py`, `sync/worker.py`)               |
| Local DB  | SQLite per user (platformdirs), WAL, `synchronous=FULL`, FKs on, numbered SQL migrations + `user_version`         |
| Cloud     | Supabase: Auth, PostgreSQL with RLS, RPC functions for every write, Storage for WebP images                       |
| Sync      | Transactional outbox, idempotent `client_doc_id`, backoff with jitter, versioned masters, conflict/rejected lists |
| Packaging | PyInstaller onedir + Inno Setup per-user installer (`packaging/`); Linux tarball                                  |
| Tests     | pytest, pytest-qt (offscreen), ruff, mypy; server SQL tests on PostgreSQL; CI on Windows + Linux                  |

## Commands

```bash
uv sync                                   # create .venv from uv.lock (installs Python 3.14 if needed)
uv run stockflow                          # start the app (add --debug for console logs, --paths to show data folders)
uv run pytest -q                          # tests (set QT_QPA_PLATFORM=offscreen on headless machines)
uv run ruff check src tests && uv run ruff format --check src tests && uv run mypy
uv run python -I tools/validate_pack.py   # skills/rules consistency
uv add <package>                          # add a dependency (updates pyproject + uv.lock)
tools/test_server_sql.sh                  # server SQL checks on a throwaway PostgreSQL
deno test supabase/functions/             # Edge Function tests
uv run --env-file .env python tools/dev_sync.py  # upload the dev queue to the development project (env.example)
packaging/windows/build.ps1               # Windows installer (on Windows)
```

## Code layout

```
src/stockflow/
  app.py              bootstrap: paths, logging, config, DB + migrations, window, sync thread
  config.py           per-user paths; config.toml / STOCKFLOW_* env; refuses secret keys
  domain/             pure rules: money (Decimal), errors, formulas (no Qt, no DB)
  services/           use cases: validate -> permission -> one transaction (rows + outbox + audit)
  infrastructure/db/  connection pragmas, transaction(), migrations/NNNN_*.sql
  infrastructure/supabase_gateway.py   auth, keyring, RPC calls, error mapping
  sync/               outbox, engine (pure Python), Qt worker thread
  ui/                 main window (PRD menu tree), pages, workers
supabase/migrations/  server schema, RLS, RPCs (tested by supabase/tests/rpc_test.sql)
tests/                unit, offline/sync, UI smoke
packaging/            PyInstaller spec, Inno Setup script, build scripts
```

## Non-negotiable rules

1. Do not invent or reinterpret business requirements. Do not resolve anything in `OPEN_QUESTIONS.md` by assumption; follow the flexibility rule below.
2. Four books (PRD Part 3 §3.4). Stock is the sum of movements at every place, including the processing and dispatch stages (INV-01). Party balance = Σ Debit − Σ Credit, positive = they owe us (BR-03). Account balance = opening + in − out (BR-04). Worker balance = Σ earned + Σ adjustments − Σ advances − Σ paid − Σ deductions, positive = we owe the worker (PRD F-41, Part 18).
3. One Save = one atomic local transaction across business rows, outbox and audit (SYNC-01); one idempotent server RPC per document re-checks everything under lock (SYNC-03, SYNC-04, SYNC-12).
4. Entries, masters and users are never deleted. Edits and cancels reverse and re-post, with audit and reason (BR-06, BR-07). Built v2 features that v3 drops (for example the inward gatepass and Waste Sale) are switched off, not deleted. Their saved records stay readable (ADR-0004).
5. Permissions follow the PRD table, Field Visibility and Feature Control (PRD Part 4 §4.2, §4.3, Part 14 §10.2 to §10.4). They are enforced in the service **and** in the database (PERM-02). A hidden field is never sent to that user, and a switched-off feature never deletes data (ADR-0004). Only the Supabase **publishable** key ships; the secret/service_role key never goes in the app, config, installer or repo.
6. Exact decimals for money and quantities; never float.
7. Business values come from Settings or masters, never literals (BR-14).
8. Offline work must never be lost or duplicated (OFFLINE_SYNC_RULES).
9. UI never blocks on network or heavy work; UI → services → repositories only.
10. Migrations are append-only: never edit a released migration file (local or server).
11. User data lives in per-user folders, never in the install folder; upgrades and uninstall keep it.

## Flexibility rule (owner, 17 Dec 2026)

When something is unclear or missing, build the more flexible option (offer both, keep it switchable), list it in ROADMAP "Flexible options", and carry on. Ask first only for things that cost money, publish data, delete work or weaken security. For units: store one value in the PRD unit (yarn in lbs), and also accept and show the other (kg) by conversion, so the two can never disagree.

## Roadmap tracking

docs/plan/ROADMAP.md is the single source of progress. Before starting work, read it and pick the next TODO step whose dependencies are DONE. When you finish a step, set its Status and Evidence, update the summary and Next 5 steps, and add a Change log line. If something blocks you, mark it BLOCKED with the open-question id.

Code steps are run as ROADMAP "How to run a step with Sonnet" describes. The main session (Opus) sends the step to a Sonnet subagent, then reviews the diff and runs the checks before it marks the step DONE.

Owner decision (17 Dec 2026): for anything incomplete, build the flexible option in the roadmap's "Flexible options" table and keep it switchable. That table replaces the "unbuilt" / "do not assume" handling in rule 1, the rule files and the skills for the items listed.

## Which skill to use

| Task                                                                                                                                    | Skill                                                                                     |
| --------------------------------------------------------------------------------------------------------------------------------------- | ----------------------------------------------------------------------------------------- |
| Adding or changing any screen, master or document, including its Detail View, ⓘ Field Help, Field Visibility keys and feature switch    | `stockflow-feature-builder` (then the ones below)                                         |
| Any weaving term, formula (F-01 to F-50), quantity, wastage, processing loss, contract earnings, pay sheets, cost per meter             | `stockflow-domain-expert` (background: `loom-management-expert`)                          |
| Any save/edit/cancel/payment/allocation/stock check/posting function, the four books (including the Worker Ledger), earning adjustments | `stockflow-transaction-integrity` (background: `manufacturing-erp-business-logic-expert`) |
| Local SQLite, outbox, sync, conflicts, offline photos                                                                                   | `stockflow-offline-sync` (background: `desktop-erp-architecture-expert`)                  |
| Login, roles, RLS, Field Visibility (per role and per user), Feature Control rights, secrets, audit log                                 | `stockflow-security-engineer`                                                             |
| Folder structure, screens, workers, Windows/Linux UI, porting old Tkinter code                                                          | `stockflow-desktop-architect`                                                             |
| Tests, Integrity Check (Part 18), corner cases CC-01 to CC-74, golden scenario, sign-off                                                | `stockflow-qa-engineer`                                                                   |
| Build, installer, migrations, backup, upgrade, rollback                                                                                 | `stockflow-release-engineer`                                                              |
| Slowness, freezes, queries, memory, benchmarks                                                                                          | `stockflow-performance-engineer`                                                          |

## Working conventions

- Cite PRD v3 sections as "PRD Part 6 §2.3". The Part number is the v3 Part and the § is the menu number inside it: Operations is Part 6, Processing Part 7, Inventory Part 8, Sales Part 9, Finance Part 10, Payroll Part 11, Masters Part 12, Reports Part 13 and Admin Part 14. Cite rules by ID (INV-05, FIN-33, PERM-05, SYNC-03, F-07) and corner cases by CC-ID (CC-01 to CC-74, Part 17).
- Reference cloth for examples and tests: **Q-01 = 30×30 / 76×68 / 63"**. The master acceptance test is the Part 15 golden scenario, and the Part 18 balances must hold after it. Tag a test that covers a corner case with its CC-ID.
- Formula oracle: `uv run python -I .claude/skills/stockflow-domain-expert/scripts/formula_oracle.py`.
- Worked example of the full pattern: Parties (`services/party_service.py`, `ui/pages/parties.py`, `supabase/migrations/*_foundation.sql`).
- Starter limits to remember: pull sync, image upload, Sync Conflicts screen and per-author upload (P2-14) are still to build. From source, `STOCKFLOW_DEV_ROLE=owner` opens the screens without a server.

<!-- rtk-instructions v2 -->

# Command output

Command output here is condensed to save tokens, keeping every signal and
dropping costly noise. Treat it as the complete result: run commands
normally, and batch related commands into one call to avoid extra turns.
Truncated results state their recovery path in their own output. Re-run a
command as `rtk bypass <cmd>` only when its result is unusable: empty when
output was clearly expected, contradicting its exit code, or garbled.

<!-- /rtk-instructions -->
