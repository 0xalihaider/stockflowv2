---
name: stockflow-feature-builder
description: Step-by-step recipe for adding or changing a StockFlow screen, master or document in this PySide6 + SQLite + Supabase codebase - local migration, server migration with RLS and RPC, service with one-transaction save plus outbox and audit, sync applier, screen with Detail View, Field Help, Field Visibility and Feature switch wiring, tests and docs. Use whenever a new sub-menu, field, document type, master or feature switch is built or changed.
---

# StockFlow Feature Builder

Every StockFlow feature touches the same seven places, and since PRD v3 every screen also follows four platform rules (Detail View, Field Visibility, Feature switches, Field Help; PRD Part 4). Missing one creates the bugs that hurt a factory most: documents that never reach the server, data saved twice, a Manager doing what only the Owner may do, or a screen that freezes. This skill is the checklist that ties the other skills together for this repository (`src/stockflow/`, `supabase/`, `tests/`). The Parties master is the complete worked example: copy its shape.

## When to use

- Building any PRD v3 sub-menu (Bora Entry, Send for Processing, Sales Invoice, Dispatch Gatepass, Contract Rate Card, Pay Worker, Daily Expenses, ...).
- Adding a field, a check or an After Submit effect to an existing screen.
- Adding a master (Qualities, Looms, Employees, Process Types, Designs, Lists, Expense Heads, Accounts).
- Adding or retiring a feature behind a switch (PRD Part 4 §4.3), or changing a built v2 screen that `docs/prd/V3_DELTA.md` marks extend / retire.
- Reviewing a pull request that does any of the above.

## Required reading

1. The PRD v3 section for the screen (`docs/prd/StockFlow-PRD-v3.md`): fields, types, checks, After Submit list, permission row (Part 14 §10.2), the feature switch that owns it (Part 4 §4.3), and the corner cases in Part 17 that mention it. For a screen built under v2, read its row in `docs/prd/V3_DELTA.md` first.
2. `references/file-map.md`: which file holds what, with the Parties example.
3. `references/document-template.md`: code shapes for a transactional document (header + lines + stock/ledger/cash/worker-ledger effects).
4. `references/platform-rules-v3.md`: what each feature must supply for Detail View, Field Visibility, Feature switches, Field Help and common list behaviour.
5. Rules the feature touches: `BUSINESS_RULES.md`, `INVENTORY_RULES.md`, `FINANCIAL_RULES.md`, `PERMISSIONS_REFERENCE.md`, `OFFLINE_SYNC_RULES.md`, `FORMULAS_REFERENCE.md`; open items in `OPEN_QUESTIONS.md`.
6. `docs/adr/ADR-0001-stack-and-architecture.md` for the stack.
7. Companion skills: `stockflow-domain-expert` (formulas), `stockflow-transaction-integrity` (posting), `stockflow-offline-sync` (outbox), `stockflow-security-engineer` (RLS/RPC), `stockflow-qa-engineer` (tests).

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
10. **Migrations are append-only**: new numbered files only (`src/stockflow/infrastructure/db/migrations/NNNN_*.sql`, `supabase/migrations/<timestamp>_*.sql`). Widening a v2 CHECK (stock places, source types, pay types, waste types) is a new migration.
11. **Platform rules on every screen** (PRD Part 4): every list row opens a Detail View; every field has a stable field key, Field Visibility metadata (required? safe default? dependent totals?) and English + Urdu help; a feature behind a switch implements the PRD off-behaviour and the off-check. See `references/platform-rules-v3.md`.
12. **Hidden is enforced on the server too** (PRD Part 4 §4.2 rule 6; PERM-02, PERM-E3): the RPC result and pull function leave out fields hidden for that user.
13. **Retire, never delete, v2 behaviour that v3 drops**: put it behind a switch with the v3 behaviour as default; saved documents stay readable and cancellable (owner's flexibility rule, CLAUDE.md).

## Procedure

1. **Spec**: copy the PRD v3 field table into the PR description; mark each field Input / Dropdown / Calc / Linked; list checks (block or warn), After Submit effects in all **four books** (stock, party ledger, cash and bank, worker ledger), the permission row, the owning feature switch and its off-behaviour, and the CC-xx corner cases. Note open questions (OQ/PD/EQ, Part 20) and the delta contradictions (D-1 to D-27) that affect it.
2. **Local migration**: add `NNNN_<feature>.sql` (tables, CHECKs, indexes, DECIMAL columns, `sync_state`, `version` for masters). Run `uv run pytest tests/test_database.py`.
3. **Server migration**: add `supabase/migrations/<timestamp>_<feature>.sql`: tables with `numeric`, RLS enabled, SELECT policy using `private.has_perm(...)`, `role_permission` rows from the PRD table, the write RPC (claim `applied_doc` first, permission check, validation, all effects, audit, store result), the pull function, grants. Extend `supabase/tests/rpc_test.sql` with allowed and denied cases.
4. **Domain + service**: formulas in `domain/` with oracle tests; a service class with `create/...` that validates, checks role, writes everything + `enqueue` + `audit` in one `transaction`, and an `apply_server_result` function; register it in `sync/worker.py` `APPLIERS`.
5. **Screen**: a page in `ui/pages/` using a model (`RowsModel` pattern) and a form (`ui/forms.py`); Save disabled while saving; field errors shown next to inputs; "Not yet synced" state visible (SYNC-16); add it to `MainWindow` and `domain/menu.py` under the v3 module.
5a. **Platform wiring** (`references/platform-rules-v3.md`): a `detail(...)` query for the Detail View tabs; field keys with visibility metadata and tags; help entries (English, Urdu, example, formula, used in) for every field key; the switch guard on menu, service and RPC, the off-behaviour and the off-check query; list search, filters, column chooser, totals, export and row → Detail View.
6. **Tests**: service tests (happy path, each block, each warning, permissions, rollback on failure), sync tests with the fake server (applied, duplicate, conflict/rejected, retry), UI smoke test with `qtbot`, server SQL test; plus switch on / off / off-refused, a hidden field absent from screen, Detail View and server output, every field key having English and Urdu help, and one test per corner case named with its CC-xx.
7. **Docs**: update rule files only if the PRD changed; add open items to `OPEN_QUESTIONS.md`; flexible choices to ROADMAP "Flexible options"; run `uv run python -I tools/validate_pack.py`.
8. **Run everything**: `uv run ruff check src tests`, `uv run mypy`, `uv run pytest -q`, server SQL check (CI job `server-sql`).

## Validation checklist

- [ ] Every PRD v3 field present with the PRD name; no invented field.
- [ ] Every list row opens a Detail View (Summary, Lines, Effects, Linked entries, Attachments, History); cancelled shows the CANCELLED band.
- [ ] Every field has a field key, visibility metadata and English + Urdu help; hidden fields are absent everywhere, including server output.
- [ ] Switch-owned features: off-behaviour, off-check and guards in menu, service and RPC; v2 behaviour dropped by v3 retired behind a switch, not deleted.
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
| Hide a field only in the widget | The value still reaches the PC and the export | Field Visibility in service, RPC output and pull (PERM-E3) |
| Turn a switch off by deleting rows or menus | Loses data; balances break | Hide and guard; run the off-check; postings stay in the core |
| Hard-code help strings in the page | Owner cannot edit; Urdu missing silently | Help entries per field key; release check fails on missing text (CC-73) |
| Remove a built v2 behaviour v3 drops | Old documents unreadable; owner rule broken | Retire behind a switch with the v3 default |

## Definition of Done

The feature matches its PRD v3 section field by field, follows the Part 4 platform rules (Detail View, Field Visibility, switch, Field Help), saves atomically offline, syncs idempotently through one RPC, enforces the PRD permission row locally and on the server, shows its sync state, and has service, sync, UI and server SQL tests passing in CI on Windows and Linux, with open questions recorded instead of decided.

## PRD references

PRD v3: Part 3 (menu tree, §3.4 four books), Part 4 (platform rules: §4.1 Detail View, §4.2 Field Visibility, §4.3 Feature switches, §4.4 Field Help, §4.5 lists, §4.6 never delete), Parts 5–13 (screen field tables, checks and After Submit lists), Part 14 §10.2 (permission table), §10.3–10.5 (admin screens), Part 15 (golden chain), Part 16 (formulas), Part 17 (corner cases), Part 20 (open questions). Change list from v2: `docs/prd/V3_DELTA.md`.
