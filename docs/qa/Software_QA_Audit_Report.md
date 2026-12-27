# StockFlow software QA audit

Date: 27-12-2026. Branch `phase-3-6` at `8810ced` plus uncommitted work.

## 1. Verdict

**Not ready for client delivery.** Most automated checks pass, but: entries can be made to produce wrong stock and
wrong ownership, the app has never uploaded an entry to the real server, the Windows installer has never been run, and
the current working tree has 5 failing tests and 1 hanging test.

## 2. Method and limits

- Full Python suite with line and branch coverage; the hanging test run alone with a timeout.
- Server: 109 migrations and all SQL tests on a throwaway PostgreSQL 16 (bundled `pgserver` in the scratch folder, with
  time zone data added); three concurrency scripts; Edge Function tests with deno.
- Repro scripts in `tools/docs_*.py` rerun on temporary databases with screenshot saving switched off.
- New probes: hostile input, duplicates, dates, edit and cancel of saved entries with book comparison, server grants,
  sign-in limiter.
- Not done: clicking through screens by hand, visual review, real server, real printers, installers, clean machines,
  Urdu review, large-data rerun.
- Probe scripts were temporary and are not in the repository.

## 3. Test results (fresh)

| Check | Result |
|---|---|
| Python suite, hanging test deselected | **1,895 passed, 5 failed, 102 skipped, 1 deselected**; 484 s; exit 1 |
| Hanging test alone | **Hangs**; stopped by timeout in a modal warning box |
| Coverage | 89.4% lines and branches |
| Server SQL (all test files) and 3 lock scripts | Passed. All entry types are posted by these tests |
| Edge Functions | 12 passed, 0 failed |
| ruff, ruff format, mypy (171 files), validate_pack | Passed |
| Speed budgets (this PC) | Cold start 0.24 s, 40 saves 0.33 s, stock and ledger 0.01 s |

The counts equal the earlier figures. The 5 failures and the hang are analysed in `Pending_Test_Cases.md` section 1:
3 failures and the hang come from the new weaving warnings (BUG-15), 1 test is outdated, 1 is a Windows test
environment problem. 99 of the 102 skips are permission rows where the role may add; 2 need a staging project.

The server tests were previously reported as blocked on this PC. They ran in this audit.

## 4. What works, what fails, what is untested

**Passed (runtime):** formulas against the PRD oracle; golden scenario; save and rollback; idempotent upload against
the test server; role permissions in app and server; row-level security on every public table and no direct write
grants; duplicate lot, beam and loom numbers refused; cancel refused where later entries depend (except BUG-13 and
BUG-14); NaN, negative and tiny numbers refused.

**Failed:** see the bug register. 21 application defects and 1 test defect.

**Weakly tested:** 28 entry types have no successful edit in any app test and 13 none for cancel. This audit's sweep
covered many of them and found BUG-13 and BUG-14. Low-covered screens: Final Settlement (25%), Field Help page (65%),
Audit Log page (66%).

**Not tested:** real server, installers, printing hardware, manual UI, Urdu display, upgrades of a real database,
server restore.

**Old reports:** P1, P2, PD-98, PD-99, F2 to F6 reproduced. F7 confirmed in source. Unpack, Stock Adjustment and
In-house Packing line problems are part of BUG-04. The doffing warning and modal box are BUG-15. The PDF failure is
BUG-18.

## 5. Bugs

| Severity | Count | IDs |
|---|---|---|
| P0 | 0 found | |
| P1 | 4 | BUG-13, 02, 01, 03 |
| P2 | 12 | BUG-12, 06, 07, 14, 15, 17, 22, 04, 05, 08, 10, 19 |
| P3 | 5 application, 1 test | BUG-09, 11, 16, 20, 21; BUG-18 |

Also 7 risks recorded in project notes were not reverified; two could be P1 (supplier advance used twice offline,
incomplete balances under PD-91).

## 6. Readiness by area

| Area | State |
|---|---|
| Backend | Locally verified. Real server not verified for any saved entry |
| Permissions | Passed in tests. Open: PD-91, BUG-12, offline limits |
| Database integrity | Holds in tests. Broken by BUG-13 and BUG-14; wrong data possible through BUG-01, 02, 03 |
| Uncommitted work | Never run in CI; breaks tests; build risks BUG-17 and BUG-22 |
| Installer and platforms | Not verified |
| Client decisions | Open: see the fix plan, group 4 |

## 7. Required before delivery

`Pre_Production_Fix_Plan.md`, group 1 and the gate at its end.

## 8. Files and safety

Created: this folder, `docs/qa/` (5 files). One short entry was added to `docs/plan/STATUS.md` and
`docs/plan/SESSION_LOG.md`, as the project rules ask. No other file in the repository changed. Nothing committed or pushed. No production or
development server was contacted. Tools downloaded into the scratch folder or the uv cache: `pgserver`, `tzdata`,
`deno`, `pytest-cov`, `pytest-timeout`.
