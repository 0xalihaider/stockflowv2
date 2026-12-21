# Test Strategy

## Pyramid

| Level | Scope | Tools | Runs |
| --- | --- | --- | --- |
| Unit | domain formulas, service recalculation, validators | pytest, hypothesis (property tests for allocations and balances) | every commit, < 30 s |
| Posting | each document's posting on SQLite (local) and on PostgreSQL (RPC) | pytest + local Supabase (`supabase start`) or Postgres container | every commit |
| Integration | multi-document flows, golden scenario, reconciliation | pytest | every commit / nightly |
| Permission | role × action matrix via JWT | pytest + supabase-py with test users | every commit touching SQL/permissions; nightly |
| Sync / fault | kill, network drop, duplicate, reject, auth expiry | pytest + subprocess + toxiproxy or firewall rule | nightly |
| UI smoke | each screen opens, saves a valid form, shows blocks | pytest-qt (offscreen) or Tk under Xvfb | nightly, release |
| Install | clean VM install/upgrade | release skill scripts | release |
| Performance | budgets | performance skill benchmarks | nightly, release |

## Fixtures

- `masters_q01`: Settings defaults (PRD v3 Part 14 §10.8), Quality Q-01, loom L-07 (Normal Power Loom, RPM 140, weavers by shift Akram / Nadeem), parties Example Cotton Mills (supplier, credit 30 days), Example Sizing (sizing unit), Example Printers (printer), Example Textiles (buyer, limit 300,000, 30 days), Example Traders (job-work client), accounts Cash in Hand and Meezan Bank (opening 550,000 on 01-12-2026), employees Akram and Nadeem (contract weavers), Bilal (contract packer), Rafiq (fitter, 40,000 monthly salary); Contract Rate Card Q-01 A Rs 20/m, packing Rs 15/piece; Process Types Printing (Rs 30 per meter received, 6%) and Packing (1%); design D-214 Blue. The v2 per-pick weaver wage (0.12) is only an optional rate-card basis now (F-20).
- `switches`: all PRD Part 4 §4.3 switches on by default; parametrize off for switch tests.
- `users`: owner, manager1, accountant1, viewer1 (+ custom Guard) with JWTs.
- `settings_variant`: parametrize OQ options.
- Clean database per test module; golden scenario uses a fresh database.

## Naming

`test_<doc>_<rule-id or CC-id>_<behaviour>` e.g. `test_bora_br21_blocks_rate_zero_for_own`, `test_payment_fin06_oldest_first_allocation`, `test_perm_manager_cannot_cancel_sales_invoice_rls`, `test_doffing_cc55_blocks_missing_rate`.

## CI matrix

```yaml
strategy:
  matrix:
    os: [windows-latest, ubuntu-latest]     # plus the client's Linux distro image if different (EQ-09)
    python: ["3.14"]                        # .python-version (ADR-0001)
env:
  QT_QPA_PLATFORM: offscreen
```

Postgres-level tests need Docker; on Windows runners run them against a hosted test project or run only the SQLite/local layers and keep PostgreSQL tests on Linux.

## Regression

- Each bug: test reproducing it with the issue id in the name; must fail on the old commit.
- Keep a `regression/` folder; never delete a regression test without a recorded reason.

## Data for scale

Generate a synthetic year: 40 looms × 2 shifts × 365 days production rows (~29,000), 1,000 thans/month with their contract earnings, 300 parties, 200 workers with weekly pay, processing issues and receipts, 5,000 ledger lines, to run performance and reconciliation at realistic volume.
