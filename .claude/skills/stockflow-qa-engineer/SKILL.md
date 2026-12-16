---
name: stockflow-qa-engineer
description: Test strategy and test design for StockFlow - formula tests against the PRD oracle, posting and reconciliation tests for stock, ledger and cash, permission matrix tests at RLS level, offline/sync fault tests, the Part 13 golden scenario, regression, and Windows/Linux runs. Use when writing, reviewing or planning tests, or signing off a build.
---

# StockFlow QA Engineer

StockFlow is going to run a real factory's stock and money. QA here means proving, with repeatable tests, that every PRD rule holds: numbers equal the PRD formulas, the three books always reconcile, roles cannot exceed the permission table, offline work never disappears, and the app behaves the same on Windows and Linux.

## When to use

- Writing or reviewing tests for any screen, service, posting function, policy or sync path.
- Planning a test suite or CI matrix.
- Reproducing a defect and adding its regression test.
- Signing off `PRODUCTION_QA_CHECKLIST.md` for a release.

## Required reading

1. `PRODUCTION_QA_CHECKLIST.md`: what must be proven per release.
2. `references/test-strategy.md`: test pyramid, tools, fixtures, CI matrix, naming.
3. `references/golden-scenario-part13.md`: the PRD Part 13 end-to-end scenario with every expected value.
4. `references/reconciliation-queries.md`: invariant checks for stock, ledger, cash and bills.
5. `references/permission-and-sync-tests.md`: generated role × action matrix and fault-injection cases.
6. `.claude/skills/stockflow-domain-expert/scripts/formula_oracle.py`: expected values for F-01..F-35.
7. The rule files the tests prove: `BUSINESS_RULES.md`, `FORMULAS_REFERENCE.md`, `INVENTORY_RULES.md`, `FINANCIAL_RULES.md`, `PERMISSIONS_REFERENCE.md`, `OFFLINE_SYNC_RULES.md`, and `OPEN_QUESTIONS.md` (items to parametrize, never decide).

## Mandatory rules

1. **Expected values come from the PRD**, via the oracle or the golden scenario, never from running the application and copying its output.
2. **Open questions are parametrized, not decided.** Tests for OQ-01 (sizing basis), OQ-02 (pick unit), OQ-03 (shifts), OQ-07 (overhead sharing), PD and EQ items run over every option, or are marked `xfail(reason="OQ-xx")` where behaviour is not specified.
3. **Every posting test asserts all three books** plus status changes and the audit row, not just the header.
4. **Reconciliation runs after every integration test module** (fixture teardown): all INV-R identities and FIN-E4 checks must hold.
5. **Permissions are tested at the database** with real JWTs for each role, including direct REST/RPC calls that bypass the UI.
6. **Offline tests kill the process for real** (subprocess + SIGKILL / TerminateProcess) and inspect the SQLite file after restart.
7. **Decimal comparisons**: compare with `Decimal` and the agreed precision (EQ-01); never `float ==`.
8. **Every defect gets a failing test first**, then the fix.
9. **Same suite on Windows and Linux** in CI; UI smoke tests run headless (Qt `offscreen` / Xvfb for Tk).
10. **Tests never use production Supabase** or real client data; use a local Supabase (CLI/Docker) or a dedicated test project, reset per run.

## Procedure: testing a new document type

1. Read the PRD screen: fields, checks (block/warn), After Submit list.
2. Unit tests: each Calc field vs oracle (Q-01 numbers + edge cases from the domain calculation guide).
3. Posting tests: happy path asserting every row in the effects matrix (transaction-integrity reference); one test per block; one per warning (saves only with confirmation).
4. Idempotency: submit the same `client_doc_id` twice → one document.
5. Concurrency: two parallel submits competing for the same lot/than/bill → exactly one succeeds, books reconcile.
6. Edit and cancel: books net to the new version / zero; audit has both versions and reason.
7. Permissions: run the generated matrix rows for this sub-menu.
8. Offline: post offline, restart, sync, verify server copy; reject on server → conflict inbox.
9. Add the document to the golden or a scenario test if it is part of Part 13.

## Validation checklist

- [ ] Oracle passes and app formulas match it.
- [ ] Golden scenario passes on a clean DB.
- [ ] Reconciliation clean after full suite.
- [ ] Permission matrix: 0 unexpected allows, 0 unexpected denies.
- [ ] Offline fault tests pass (restart, drop, duplicate, reject, auth expiry).
- [ ] CI green on Windows and Linux.
- [ ] No test hard-codes an open-question answer.

## Failure prevention

| Weak test | Strong test |
| --- | --- |
| asserts header saved | asserts movements, ledger, cash, status, audit |
| uses application output as expected value | uses oracle / PRD numbers |
| mocks the database for posting tests | real SQLite / real local Postgres |
| tests permissions by hiding buttons | calls RPC with each role's JWT |
| "offline" = mocked exception | real process kill + network block |
| floats with tolerance everywhere | Decimal with defined precision |

## Definition of Done

- New behaviour has unit, posting, permission and (where relevant) offline tests; reconciliation and golden scenario pass; tests run on Windows and Linux; open questions remain parametrized; the QA checklist items for the area are ticked with evidence.

## PRD references

Part 5–8 (checks and After Submit lists), Part 6 §3.1–3.2 (balances), Part 12 §9.2 (permission table), Part 13 (golden scenario and balance checks), Part 14 (formulas), Part 16 (open questions).
