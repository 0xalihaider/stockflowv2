# Pre-deployment QA run, 2026-12-28

Windows 10, 12 threads. Local and throwaway databases only; no Supabase project was touched. Changes are not committed.

## Verdict
Code checks are green. **Not yet ready for client delivery**: see "Open" and "Not verified".

## Results
| Check | Result |
| --- | --- |
| pytest (`-n 10`, 110 s) | 1964 passed, 0 failed, 103 skipped (permission rows where the role may add; 2 need staging) |
| First run, before fixes | 1948 passed, 15 failed (stale after payment authorization, Pounds and WebP logo; one Windows encoding fault) |
| Line coverage (first run) | 90% |
| Server SQL on PostgreSQL (all migrations, RPC, RLS, locks, upgrade) | passed |
| Edge Function tests and type check | 12 passed; clean |
| ruff, format, mypy, validate_pack 676/676, Field Help 1142/1142 | clean |
| Windows PyInstaller build | built (159 MB); starts on an empty profile, 58 migrations, integrity and foreign key checks ok |
| Benchmark | cold start 0.40 s; 1000 saves 8 s |
| Dependency audit | 1 advisory: pillow 13.0.0, CVE-2026-137940 (`ImageMath`, not used by StockFlow); no newer version resolved |

## Fixed
- BUG-04: Sales Invoice and Dispatch Gatepass lines showed internal IDs.
- BUG-05: a cancelled entry's Effects tab showed internal IDs.
- BUG-12: anonymous calls could lock a user name or fill the sign-in limiter (migration 20270199 and `name-sign-in`;
  apply the migration first, then deploy the function; neither is done).
- Tests updated to built behaviour; `PERMISSIONS_REFERENCE.md` §3 and `RELEASE_CHECKLIST.md` corrected.
- BUG-17 and BUG-22 were already fixed.

## Open
- Correction: this report first listed SYNC-02/03 as open and only flagged. They had been fixed earlier for the
  Owner's PC; the gap on Manager and Accountant PCs is now closed too (`MASTER_IMPLEMENTATION_ROADMAP.md` P1.1).
- P1 when used, PD-91: hiding a money field leaves that role's payables and balances incomplete.
- P2: BUG-16 (free looms use today's state), BUG-19 (stock views load on the UI thread).
- P3: BUG-09, 10, 11 (business decisions), BUG-20, BUG-21.

## Not verified
- Real Supabase: nothing was run against it. Migrations 20270193 to 20270199 were recorded as not applied; the new
  build must not sync with a server that lacks them.
- Installer (no Inno Setup on this PC), clean-machine install and upgrade, Linux build, code signing.
- Screens and printouts by eye.
