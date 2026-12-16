---
name: stockflow-feature-builder
description: Step-by-step recipe for adding or changing a StockFlow screen, master or document in this PySide6 + SQLite + Supabase codebase - local migration, server migration with RLS and RPC, service with one-transaction save plus outbox and audit, sync applier, screen, tests and docs. Use whenever a new sub-menu, field, document type or master is built or changed.
---

# StockFlow Feature Builder

Every StockFlow feature touches the same seven places. Missing one creates the bugs that hurt a factory most: documents that never reach the server, data saved twice, a Manager doing what only the Owner may do, or a screen that freezes. This skill is the checklist that ties the other skills together for this repository (`src/stockflow/`, `supabase/`, `tests/`). The Parties master is the complete worked example: copy its shape.

## When to use

- Building any PRD sub-menu (Bora Entry, Sales Invoice, Gatepass, Daily Expenses, ...).
- Adding a field, a check or an After Submit effect to an existing screen.
- Adding a master (Qualities, Looms, Employees, Expense Heads, Accounts).
- Reviewing a pull request that does any of the above.

## Required reading

1. The PRD section for the screen (`docs/prd/StockFlow-PRD-v2.md`): fields, types, checks, After Submit list, permission row.
2. `references/file-map.md`: which file holds what, with the Parties example.
3. `references/document-template.md`: code shapes for a transactional document (header + lines + stock/ledger/cash effects).
4. Rules the feature touches: `BUSINESS_RULES.md`, `INVENTORY_RULES.md`, `FINANCIAL_RULES.md`, `PERMISSIONS_REFERENCE.md`, `OFFLINE_SYNC_RULES.md`, `FORMULAS_REFERENCE.md`; open items in `OPEN_QUESTIONS.md`.
5. `docs/adr/ADR-0001-stack-and-architecture.md` for the stack.
6. Companion skills: `stockflow-domain-expert` (formulas), `stockflow-transaction-integrity` (posting), `stockflow-offline-sync` (outbox), `stockflow-security-engineer` (RLS/RPC), `stockflow-qa-engineer` (tests).

## Mandatory rules

1. **Never invent fields or rules.** Field names, types and checks come from the PRD; anything missing becomes a PD/OQ item, not a guess.
2. **One Save = one local transaction** writing business rows, the outbox row and the audit row together (SYNC-01). Use `transaction(conn)` and `enqueue(...)`; `enqueue` refuses to run outside a transaction.
3. **One server RPC per document**, `SECURITY DEFINER`, `set search_path = ''`, idempotent by `client_doc_id`, re-checking permission and business rules (SYNC-03, SYNC-04, SYNC-12, PERM-02).
4. **RLS on every new table** in the same migration; clients get SELECT policies only.
5. **Masters carry `version`** and send `base_version` (SYNC-10); documents are append-only and changed by reversal (BR-06, BR-07).
6. **Stock, balances and totals are never stored as typed numbers**; they are sums of movements/ledger lines (INV-01, BR-03).
7. **Decimal everywhere** for money and quantities (`domain/money.py`); DECIMAL columns locally, `numeric` on the server; precision is EQ-01.
8. **Business values from Settings/masters**, never literals (BR-14).
9. **UI → services → repositories.** Pages never import `sqlite3`, `supabase` or `httpx`; slow work runs in `ui/workers.py` tasks.
10. **Migrations are append-only**: new numbered files only (`src/stockflow/infrastructure/db/migrations/NNNN_*.sql`, `supabase/migrations/<timestamp>_*.sql`).

## Procedure

1. **Spec**: copy the PRD field table into the PR description; mark each field Input / Dropdown / Calc / Linked; list checks (block or warn), After Submit effects and the permission row. Note open questions that affect it.
2. **Local migration**: add `NNNN_<feature>.sql` (tables, CHECKs, indexes, DECIMAL columns, `sync_state`, `version` for masters). Run `uv run pytest tests/test_database.py`.
3. **Server migration**: add `supabase/migrations/<timestamp>_<feature>.sql`: tables with `numeric`, RLS enabled, SELECT policy using `private.has_perm(...)`, `role_permission` rows from the PRD table, the write RPC (claim `applied_doc` first, permission check, validation, all effects, audit, store result), the pull function, grants. Extend `supabase/tests/rpc_test.sql` with allowed and denied cases.
4. **Domain + service**: formulas in `domain/` with oracle tests; a service class with `create/...` that validates, checks role, writes everything + `enqueue` + `audit` in one `transaction`, and an `apply_server_result` function; register it in `sync/worker.py` `APPLIERS`.
5. **Screen**: a page in `ui/pages/` using a model (`RowsModel` pattern) and a form; Save disabled while saving; field errors shown next to inputs; "Not yet synced" state visible (SYNC-16); add it to `MainWindow`.
6. **Tests**: service tests (happy path, each block, each warning, permissions, rollback on failure), sync tests with the fake server (applied, duplicate, conflict/rejected, retry), UI smoke test with `qtbot`, server SQL test.
7. **Docs**: update rule files only if the PRD changed; add open items to `OPEN_QUESTIONS.md`; run `uv run python -I tools/validate_pack.py`.
8. **Run everything**: `uv run ruff check src tests`, `uv run mypy`, `uv run pytest -q`, server SQL check (CI job `server-sql`).

## Validation checklist

- [ ] Every PRD field present with the PRD name; no invented field.
- [ ] Local and server migrations added (never edited old ones); RLS enabled on new server tables.
- [ ] Save writes business rows + outbox + audit in one transaction; failure leaves nothing.
- [ ] RPC idempotent (replay returns `duplicate`), re-checks role and rules, returns `applied/duplicate/conflict/rejected`.
- [ ] Applier registered; local row shows synced / conflict / rejected correctly.
- [ ] Permission row from the PRD table enforced in service and in RPC.
- [ ] No float, no literal business values, no UI-thread I/O.
- [ ] Tests added and green on Windows and Linux; validator passes.

## Failure prevention

| Tempting shortcut | Why it fails | Do instead |
| --- | --- | --- |
| Insert the row, then enqueue in a second step | Power cut between the two loses the upload | `enqueue` inside the same `transaction` |
| Direct table INSERT from the app with an RLS insert policy | Business checks bypassed; partial documents | One RPC per document |
| New random id on every retry | Server creates duplicates | `client_doc_id` fixed when the form opens |
| Store current stock / balance in a column | Drifts from movements | Sum movements / ledger lines |
| Check permissions only by hiding buttons | REST call bypasses UI | Service check + RPC check + RLS |
| Query Supabase from the page | Freezes offline, breaks layering | Page → service → local SQLite; sync worker talks to server |

## Definition of Done

The feature matches its PRD section field by field, saves atomically offline, syncs idempotently through one RPC, enforces the PRD permission row locally and on the server, shows its sync state, and has service, sync, UI and server SQL tests passing in CI on Windows and Linux, with open questions recorded instead of decided.

## PRD references

Part 3 (menu tree and the three books), Parts 4–12 (screen field tables, checks and After Submit lists), Part 12 §9.2 (permission table), Part 13 (golden scenario), Part 14 (formulas), Part 16 (open questions).
