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

- `masters_q01`: Settings defaults (PRD §9.4), Quality Q-01, loom L-07 (Normal Power Loom, RPM 140), parties Example Cotton Mills (supplier, credit 30 days), Example Sizing (sizing unit), Example Textiles (buyer, limit 300,000, 30 days), Example Traders (job-work client), accounts Cash in Hand and Meezan Bank (opening 550,000 on 01-12-2026), employees Akram (weaver, per pick 0.12), Rafiq (fitter, 40,000 monthly).
- `users`: owner, manager1, accountant1, viewer1 (+ custom Guard) with JWTs.
- `settings_variant`: parametrize OQ options.
- Clean database per test module; golden scenario uses a fresh database.

## Naming

`test_<doc>_<rule-id>_<behaviour>` e.g. `test_bora_br21_blocks_rate_zero_for_own`, `test_payment_fin06_oldest_first_allocation`, `test_perm_manager_cannot_cancel_sales_invoice_rls`.

## CI matrix

```yaml
strategy:
  matrix:
    os: [windows-latest, ubuntu-latest]     # plus the client's Linux distro image if different (EQ-09)
    python: ["3.10", "3.12"]                # brief: Python 3.10 or newer
env:
  QT_QPA_PLATFORM: offscreen
```

Postgres-level tests need Docker; on Windows runners run them against a hosted test project or run only the SQLite/local layers and keep PostgreSQL tests on Linux.

## Regression

- Each bug: test reproducing it with the issue id in the name; must fail on the old commit.
- Keep a `regression/` folder; never delete a regression test without a recorded reason.

## Data for scale

Generate a synthetic year: 40 looms × 2 shifts × 365 days production rows (~29,000), 1,000 thans/month, 300 parties, 5,000 ledger lines, to run performance and reconciliation at realistic volume.
