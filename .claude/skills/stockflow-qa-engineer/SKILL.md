---
name: stockflow-qa-engineer
description: Test strategy and test design for StockFlow - formula tests against the PRD oracle (F-01 to F-50), posting and Integrity Check tests for the four books (stock, party ledger, cash and bank, worker ledger), permission and Field Visibility tests at RLS level, feature-switch tests, CC-tagged corner cases, offline/sync fault tests, the PRD v3 Part 15 golden scenario, regression, and Windows/Linux runs. Use when writing, reviewing or planning tests, or signing off a build.
---

# StockFlow QA Engineer

StockFlow is going to run a real factory's stock and money. QA here means proving, with repeatable tests, that every PRD v3 rule holds: numbers equal the PRD formulas, the four books always reconcile (Part 18 balances), roles and users cannot exceed the permission table or Field Visibility, switched-off features leave no quantity unexplained, every corner case CC-01 to CC-74 has its test, offline work never disappears, and the app behaves the same on Windows and Linux.

## When to use

- Writing or reviewing tests for any screen, service, posting function, policy or sync path.
- Planning a test suite or CI matrix.
- Reproducing a defect and adding its regression test.
- Signing off `PRODUCTION_QA_CHECKLIST.md` for a release.

## Required reading

1. `PRODUCTION_QA_CHECKLIST.md`: what must be proven per release.
2. `references/test-strategy.md`: test pyramid, tools, fixtures, CI matrix, naming.
3. `references/golden-scenario-part15.md`: the PRD v3 Part 15 end-to-end scenario (purchase → sizing → weaving → contract earnings → printing → packing → sale → dispatch → cheque → payment → worker pay) with every expected value and the PRD conflicts it must carry.
4. `references/reconciliation-queries.md`: invariant checks for stock, ledger, cash, bills and the Part 18 Integrity Check equations (processing, dispatch, waste, worker ledger, earnings).
5. `references/permission-and-sync-tests.md`: generated role × action matrix and fault-injection cases.
6. `.claude/skills/stockflow-domain-expert/scripts/formula_oracle.py`: expected values for F-01..F-50 (v2 names kept as aliases for existing tests).
7. `docs/prd/StockFlow-PRD-v3.md` Part 17 (corner cases CC-01 to CC-74, "IDs are used in tests") and Part 18 (balances); `docs/prd/V3_DELTA.md` section E for built steps whose tests v3 changes.
8. The rule files the tests prove: `BUSINESS_RULES.md`, `FORMULAS_REFERENCE.md`, `INVENTORY_RULES.md`, `FINANCIAL_RULES.md`, `PERMISSIONS_REFERENCE.md`, `OFFLINE_SYNC_RULES.md`, and `OPEN_QUESTIONS.md` (items to parametrize, never decide).

## Mandatory rules

1. **Expected values come from the PRD**, via the oracle or the golden scenario, never from running the application and copying its output.
2. **Open questions are parametrized, not decided.** Tests for OQ-01 (sizing basis), OQ-02 (pick unit), OQ-03 (shifts), OQ-07 (overhead sharing), the PRD Part 20 questions 11 to 19 (contract earning event, grade-wise rates, advance recovery, printer basis), PD and EQ items run over every option, or are marked `xfail(reason="OQ-xx")` where behaviour is not specified. PRD-internal conflicts (D-1 to D-27 in `docs/prd/V3_DELTA.md`) are tested for the built default and named in the test.
3. **Every posting test asserts all four books** (stock movements, party ledger, cash and bank, worker ledger) plus status changes and the audit row, not just the header.
4. **Reconciliation runs after every integration test module** (fixture teardown): all INV-R identities, FIN-E4 checks and the PRD Part 18 equations built so far must hold.
5. **Permissions are tested at the database** with real JWTs for each role, including direct REST/RPC calls that bypass the UI; Field Visibility is tested per role and per user exception, and a hidden field must be absent from RPC results and pulls (PERM-E3).
6. **Offline tests kill the process for real** (subprocess + SIGKILL / TerminateProcess) and inspect the SQLite file after restart.
7. **Decimal comparisons**: compare with `Decimal` and the agreed precision (EQ-01); never `float ==`.
8. **Every defect gets a failing test first**, then the fix.
9. **Same suite on Windows and Linux** in CI; UI smoke tests run headless (Qt `offscreen` / Xvfb for Tk).
10. **Tests never use production Supabase** or real client data; use a local Supabase (CLI/Docker) or a dedicated test project, reset per run.
11. **Corner cases carry their ID.** Each test that proves a Part 17 corner case has the CC-xx in its name or marker; a release lists CC-01 to CC-74 with their tests or the roadmap step that will add them.
12. **Every feature switch is tested on, off and "off refused while records are open"** (PRD Part 4 §4.3; CC-67), and off must keep every balance whole (the off-behaviour, e.g. automatic write-off when Waste tracking is off).

## Procedure: testing a new document type

1. Read the PRD screen: fields, checks (block/warn), After Submit list.
2. Unit tests: each Calc field vs oracle (Q-01 numbers + edge cases from the domain calculation guide).
3. Posting tests: happy path asserting every row in the effects matrix (transaction-integrity reference) in all four books; one test per block; one per warning (saves only with confirmation); one per CC-xx the PRD lists for the screen.
4. Idempotency: submit the same `client_doc_id` twice → one document.
5. Concurrency: two parallel submits competing for the same lot/than/bill → exactly one succeeds, books reconcile.
6. Edit and cancel: books net to the new version / zero; audit has both versions and reason.
7. Permissions: run the generated matrix rows for this sub-menu; Field Visibility Hidden / View only / Editable for one role and one user exception; dependent totals hidden with their field.
7a. Platform: row opens the Detail View with all tabs (cancelled shows the CANCELLED band); every field key has English and Urdu help (CC-73); the owning switch on / off / off refused.
8. Offline: post offline, restart, sync, verify server copy; reject on server → conflict inbox.
9. Add the document to the golden or a scenario test if it is part of Part 15.

## Validation checklist

- [ ] Oracle passes and app formulas match it.
- [ ] Part 15 golden scenario passes on a clean DB.
- [ ] Reconciliation and Part 18 balances clean after the full suite.
- [ ] Every CC-xx in scope has a tagged test.
- [ ] Feature switches tested on, off and off-refused.
- [ ] Permission matrix: 0 unexpected allows, 0 unexpected denies.
- [ ] Offline fault tests pass (restart, drop, duplicate, reject, auth expiry).
- [ ] CI green on Windows and Linux.
- [ ] No test hard-codes an open-question answer.

## Failure prevention

| Weak test | Strong test |
| --- | --- |
| asserts header saved | asserts movements, ledger, cash, worker ledger, status, audit |
| checks hiding in the widget | checks the field is absent from Detail View, export and RPC output |
| tests a switch only when on | tests on, off (off-behaviour) and off refused with open records |
| uses application output as expected value | uses oracle / PRD numbers |
| mocks the database for posting tests | real SQLite / real local Postgres |
| tests permissions by hiding buttons | calls RPC with each role's JWT |
| "offline" = mocked exception | real process kill + network block |
| floats with tolerance everywhere | Decimal with defined precision |

## Definition of Done

- New behaviour has unit, posting, permission, Field Visibility, switch and (where relevant) offline tests, with CC-xx tags; reconciliation, Part 18 balances and the Part 15 golden scenario pass; tests run on Windows and Linux; open questions remain parametrized; the QA checklist items for the area are ticked with evidence.

## PRD references

PRD v3: Part 4 (platform rules), Parts 6–11 (checks and After Submit lists), Part 8 §4.1–4.2 (stock balances), Part 14 §10.2 (permission table), §10.3 (Field Visibility), §10.4 (Feature Control), §10.7 (Integrity Check), Part 15 (golden scenario and balances check), Part 16 (formulas), Part 17 (corner cases), Part 18 (balances), Part 20 (open questions).
