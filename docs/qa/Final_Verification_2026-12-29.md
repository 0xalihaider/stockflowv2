# Final verification, 29 December 2026 (version 0.2.0)

## Update: migration 20270208 applied to development (approved by the owner)

This supersedes blocker 2 and step 2 of "Steps to production" below. **The decision stays RED.**

| Item | Result |
| --- | --- |
| Dump before the change | `Documents\StockFlow-server-backups\20261229-before-20270208\stockflowdev_full.dump`, 1,669,383 bytes, SHA-256 `b19c6b710c717956b2e40e5abcac17b7799f6659e6f2cf81c17e887e75ebc65b`; restored locally: 46/46 tables, 333/333 functions, 61/61 policies |
| Change | One function, one condition; grants and owner unchanged; 123 migration records, last 20270208 |
| Viewer, through the API, reactivated for the probe only | create, edit and cancel all refused with PERM; deactivated again |
| Manager, Accountant, through the API | create and cancel applied; `TEST-PI-0208-M` and `-A` remain as cancelled records |
| Owner | create applied in a rolled-back database transaction (no password, not tested through the API) |
| Tests | 2043 passed, 103 skipped in 512.11s (0:08:32); server SQL and 5 checks passed |
| Data | Business tables unchanged. Real installation and data: 308 files identical |

## Decision: RED. Deployment is not yet safe

The current source passes every check that could be run on this PC. Four things block a client deployment:

1. **No production Supabase project exists.** No client installer can be built. The development project is not a
   substitute.
2. **A P1 permission defect is still open on the development server.** A Viewer (any signed-in user) could create a
   payment invoice by calling the server directly. Fixed here by migration 20270208 with a test; **not applied**
   (needs the owner's approval).
3. **The installed program has not been signed in to a server, and no clean or client PC has run it.**
4. **The work is uncommitted on one disk.**

## Development deployment (approved by the owner, project `pxaylcnpmfnvkeajyaiu`, `stockflowdev`)

The CLI labels the project's environment "production". The owner identifies it as development.

| Item | Result |
| --- | --- |
| Full dump before any change | `Documents\StockFlow-server-backups\20261229-before-20270204\stockflowdev_full.dump`, 1,663,070 bytes, SHA-256 `866c63807189aa233bf26f642deef330a75b2a9c61e14a883265a30a048b9f90`. Holds password hashes: keep private. Storage files are not in it |
| Dump check | Archive read in full; restored into a local PostgreSQL 17: 46/46 tables identical, 332/332 functions identical ignoring carriage returns, 61/61 policies identical. The drill left out `pg_cron`, `vault` and Supabase's private `pg_attver` column option |
| Review | 0204 to 0207: one column grant, one new function, two function replacements equal to the previous definitions apart from the intended lines, one inserted row. Nothing dropped or deleted. Server had no drift. Rehearsed on the restored copy |
| Undo (forward migration only) | 0204 revoke the column grant; 0205 restore the 0203 `field_state`, drop `private.transaction_key`; 0206 restore the 0197 function; 0207 delete the `yarn_stock.opening` field |
| Applied | 20270204, 205, 206, 207 in order; 122 migration records, last 20270207 |
| Function | `name-sign-in` version 2 to 3 (`verify_jwt` off). `admin-users` unchanged at 1. Previous source saved beside the dump |
| Data changes | Only sign-in traces from the tests (`auth.users`, `private.login_attempt`, `audit_log`), then the TEST entry of the two-client run below |

Hosted sign-in and permissions, TEST accounts:

| Check | Manager | Accountant | Viewer (deactivated) |
| --- | --- | --- | --- |
| User Name sign-in / email sign-in | 200 / 200 | 200 / 200 | 200 / 200, gets no data |
| Amounts on downloaded entries | present (expenses) | present | none downloaded |
| Direct table insert and update, `admin-users`, limiter function | refused | refused | refused |

Wrong password and unknown name answer alike; the sixth try for one name is refused (429); no token is refused (401).
In a rolled-back transaction: Manager and Accountant have no entry amount hidden; Manager has 42 cost keys hidden;
Viewer has all money hidden, no add, edit or cancel permission, and cannot save a party.
Not tested hosted: the Owner role (no password available), password change, session expiry.

## Found and fixed in this pass

| # | Issue | Fix | Evidence |
| --- | --- | --- | --- |
| 1 | P1: `sf_payment_invoice` let any signed-in user create an invoice (the preparer test was NULL for a new one). Present since 0197 | Migration 20270208 | `zz_payment_invoice_add_test.sql` fails without it, passes with it. Server only until applied |
| 2 | A test installer could not run while any StockFlow was open (shared mutex name) | `/DAppMutex` option; release default unchanged | Installed beside a running source copy |

A review of every permission condition in the server functions found no other case of this kind.

## Tests on the current code (Windows 10)

| Check | Result |
| --- | --- |
| pytest | 2043 passed, 103 skipped |
| ruff, format (317 files), mypy (180 files) | clean |
| `validate_pack.py`, formula oracle, `pip-audit` | 676/676, all passed, no known vulnerabilities |
| Server SQL with all migrations including 0208, PostgreSQL 17, 5 concurrency and upgrade checks | passed |
| Edge Function tests (Deno 2.9.10) | 14 passed |

Skipped tests: 99 permission rows where the role may add (by design); 1 PDF test, offscreen has no fonts (**run on the
Windows renderer: passed**); 1 hosted sign-in and RPC test (**run against development: passed**); 1 golden scenario on
staging (**not run**: writes the whole scenario into the project and needs the Owner; missing coverage); 1 POSIX-only
file permission test.

## Two-client simulation (from source, one PC, development project)

PC A as Manager (User Name), PC B as Accountant (email), separate databases. Offline save with a photo (network blocked),
upload on reconnect, the same entry sent again without a duplicate, PC B received it once with a WebP receipt whose
content matches its name. Integrity and foreign keys ok on both. Left on the server: expense `EX-0003`, 12.34, "TEST
two-client check". This is not a physical two-PC test, and not the installed program.

## Installer (test identity, isolated data, network blocked)

| Check | Result |
| --- | --- |
| Fresh install, two starts | Sign-in screen in 1.7 s and 0.8 s, about 99 MB, schema 59, integrity ok, no outside connection |
| Upgrade from a `3bcaf6b` test install, synthetic data | 56 to 59, 135 rows unchanged |
| `--restore` of the pre-upgrade copy | Refused with 14 unsent entries; with `--force` back to 56, replaced database kept |
| Older installer over newer | Opens the newer database. **Never install older over newer** |
| Silent uninstall | Program removed, data unchanged. Interactive questions not clicked through |
| Package scan (290 files) | No `.env`, database, secret key or development address; only the dummy address and key |
| Your installation and data | 308 files identical before and after; never launched; schema 56 |

## Performance (5,000 entries, source, offscreen)

Window 0.44 s; slowest first opening 2.8 s (Opening Stock), 2.3 s (Grey Cloth Stock); 13 of 71 pages over 0.5 s;
reopening 0.45 s or less; search under 0.3 s; 532 MB after opening all pages. Not measured on factory hardware.

## Not verified

Linux (none on this PC; the test jobs are also removed from CI). Clean Windows 10 or 11. A client PC. Two physical PCs.
The installed program signed in. Production project and its sign-up setting.

## Security findings still open

SEC-03 local database not encrypted; SEC-04 name lock; SEC-06 password minimum; SEC-08 sessions; SEC-10 unsigned
installer. A deactivated user can still obtain a token (it reads nothing). Public sign-up was on in development at the
last check and was not changed. `packaging\windows\Output\StockFlow-Setup-0.1.0.exe` has the real program identity and
the development server: **do not run it**; delete it on approval.

## Installers

There is **no release installer**. These are test artifacts only:

| File | SHA-256 |
| --- | --- |
| `Documents\StockFlow-release-0.2.0-TEST-ONLY\StockFlowTest-Setup-0.2.0.exe` (test identity, dummy server) | `7f0b53c650bc721a7c86676a6d8876fe42f2ab071588813212c190ddf0492943` |
| Session scratchpad `release\StockFlow-0.2.0-VERIFY-ONLY-dummy-server-DO-NOT-RUN.exe` (real identity) | `bf303a4c9b569fd9d289d223f0d49c686ebe357f304cabb4f52e885d2456a794` |

## Testing the installer on the client's PC

This checks installing and starting only: the dummy server means nobody can sign in.

1. Confirm the PC's real StockFlow, if any, is closed and not needed for this test.
2. Copy the test installer and `.sha256` to the PC; check `Get-FileHash` against it.
3. Run it (SmartScreen: More info, Run anyway). **Untick "Start StockFlow" on the last page.**
4. In PowerShell: `$env:STOCKFLOW_HOME="$env:USERPROFILE\StockFlowTestData"; & "$env:LOCALAPPDATA\Programs\StockFlowTest\StockFlow.exe"`
5. Expect the sign-in screen. Close it. Check that the folder `StockFlowTestData` was created.
6. Uninstall "StockFlowTest" in Windows Settings; answer **No** to deleting data (that question concerns the normal
   StockFlow data folder, not the test folder). Delete `StockFlowTestData` by hand.

## Steps to production

1. Commit and push (needs approval).
2. Apply 20270208 to development (backup first) and rerun the Viewer probe.
3. Create the production project; follow `docs/DEPLOYMENT.md` sections 2 and 3: all migrations, both functions, **public
   sign-up off**, password minimum, first Owner, backups.
4. Put its URL and publishable key in `.env.production`; run `packaging\windows\build.ps1 -EnvFile .env.production`.
5. Record the SHA-256. On a clean PC: install, sign in as each role, one entry offline, sync, second PC, receipt, backup
   and restore, golden scenario sign-off.

---

# Earlier report of 29 December (before the development deployment)


## Status: NOT READY for client deployment

The local program passes every check that could be run on this PC. Deployment is not ready because no production
server exists, the development server lacks four migrations and one function update, and nothing was verified signed
in with the final build, on Linux, or on a clean Windows machine.

## 1. to 3. Issues

Found and fixed in this pass: 11. All have evidence below.

| # | Issue | Fix | Evidence |
| --- | --- | --- | --- |
| 1 | BUG-09: opening yarn in no movement column | "Opening" column; key added (local, migration 20270207) | `test_stock_status_bugs.py` |
| 2 | BUG-10: processed, split, fent thans said "Adjusted out" | Status says where the than went | same |
| 3 | BUG-11: sold waste shown among cloth | Left out of Where-Is | same |
| 4 | BUG-19: Yarn Stock and Payables froze for 2 to 3 s; the lists were read 5 to 13 times per opening | Filter refill no longer re-reads | Yarn Stock 2.7 to 0.35 s, Payables 1.7 to 0.44 s (reopen, 5,000 entries) |
| 5 | SEC-11: a temporary password could still change one's own payment draft | Migration 20270206 | SQL test fails without it, passes with it |
| 6 | Upgrade left old program files, including database steps | Installer clears `_internal` first | Installed upgrade: no old image library files |
| 7 | `build.ps1` silently packaged `.env` (development) | `-EnvFile` is now required | Run without it: refused |
| 8 | Test and real installer shared one file name (cause of the incident) | Name follows the app name | Test installer is `StockFlowTest-Setup-*` |
| 9 | Every build said 0.1.0 | Version 0.2.0 | Version test |
| 10 | `--restore` rejected the copy an upgrade writes | Accepts a database file | Installed program restored it |
| 11 | README, rollback and deployment instructions outdated or missing | Updated; new `docs/DEPLOYMENT.md` | Read against the code |

Open, needing approval, access or a decision:

| Item | Effect | Needs |
| --- | --- | --- |
| Migrations 20270204 to 20270207 and `name-sign-in` not on the server | **User Name sign-in fails on the server**; Manager amounts stay empty after sync; issue 5 open there | Owner approval |
| No production Supabase project; public sign-up is on in development | No client installer can be built | Project; sign-up off |
| Signed-in checks of the final build (four roles, two PCs, upload, receipts) | Not verified | A person signing in, or test accounts |
| Linux | Not tested at all (no Linux, WSL or Docker on this PC) | A Linux machine |
| Clean Windows 10 and 11 machine | Not tested | A PC or VM |
| Unsigned installer (SEC-10) | SmartScreen warning | Certificate (costs money) |
| SEC-03 database not encrypted, SEC-04 name lock, SEC-06 password minimum, SEC-08 sessions | Accepted or open | Owner decisions, server setting |
| PD-82, PD-83; PD-91 temporary money policy; Urdu review | Business behaviour | Client |
| First opening of Opening Stock and Grey Cloth Stock takes 2.4 to 2.8 s at 5,000 entries | Short pause once | Later work |
| About 535 MB memory after opening all 71 pages at 5,000 entries | High on a small PC | Test on factory hardware |
| Work is uncommitted, on one disk | Loss risk | Approval to commit and push |
| `packaging/windows/Output/StockFlow-Setup-0.1.0.exe` | Has the real program identity and the development server | Delete it, on approval |

## 4. and 5. Tests

| Check | Windows 10 | Linux |
| --- | --- | --- |
| pytest (run by the build script) | 2043 passed, 103 skipped | not run |
| Skips | 99 permission rows where the role may add, 2 need a staging server, others platform-only | |
| ruff, format, mypy | clean | not run |
| `validate_pack.py` | 676/676 | not run |
| Server SQL on a local PostgreSQL, with 5 concurrency and upgrade checks | passed | not run |
| Edge Function tests (functions unchanged in this pass) | 14 passed | not run |

Installed program, test identity, isolated data folders, network blocked by proxy:

| Check | Result |
| --- | --- |
| Fresh install, two starts | Sign-in screen in 1.6 s and 0.8 s, schema 59, integrity ok, no log errors, about 99 MB |
| Upgrade from a `3bcaf6b` install with synthetic data | 56 to 59, all 135 rows kept, backup written first |
| Restore with entries waiting | Refused without `--force`; with it, back to 56, current database kept |
| Old program, clean install, on the newer database | Refuses: "database version 59 is newer than this app (56)" |
| Old program installed over the new one | **Opens the newer database** (old installer leaves the new steps). Never install older over newer |
| Uninstall (silent) | Program removed, data unchanged |

The interactive uninstall questions were not clicked through in this pass.

## 6. Database and Supabase

- No hosted change was made.
- The `3bcaf6b` client's recorded payloads are accepted by the schema with all migrations (local PostgreSQL). Six of
  its older tests differ: five from deliberate changes (payment authorization, temporary password, PD-91), one needs
  data from earlier tests and fails the same way for the current test run alone.
- The old client ignores columns it does not know.
- Migrations 20270204 to 20270206 keep 1,822 rows in 43 tables identical; 20270207 only adds one field key.
- Order for the hosted project: 20270204, 205, 206, 207, then deploy `name-sign-in`. Migrations only go forward; take
  a dump first (`tools/server_backup.sh`).

## 7. Security

- Package: no `.env`, no secret or service_role key, no development address, no test files. Only the address and
  publishable key are packaged.
- `pip-audit` on the release dependencies: no known vulnerabilities. Pillow is no longer shipped (SEC-09 closed).
- Role sweep: entries saved as Manager and Accountant. The differences from the Owner are by design: a PC that may
  not see pay leaves earnings to the server, an over-limit sale by a Manager waits for Owner approval (checked in the
  server code), and write-offs are Owner only.

## 8. Performance

At 5,000 purchase entries: window 0.45 s, search 0.3 s or less, Detail View under 0.8 s. Slowest first opening 2.8 s
(Opening Stock), 15 of 71 pages over 0.5 s. Measured from source on this PC, not on factory hardware.

## 9. Installer and deployment

Verification builds point at `https://verification.invalid` and cannot connect anywhere. See `docs/DEPLOYMENT.md` for
the production steps.

## 11. Files changed in this pass

- `src/stockflow/__init__.py`, `pyproject.toml`, `uv.lock` (version; Pillow entry removed)
- `services/inventory/stock.py`, `cloth.py`, `services/backup.py`, `domain/fields.py`, `domain/field_help.py`
- `ui/pages/stock_page.py`, `payables.py`
- `supabase/migrations/20270206000000_draft_owner_temporary_password.sql`, `20270207000000_yarn_stock_opening.sql`
- `supabase/tests/zz_temporary_password_test.sql`
- `tests/test_stock_status_bugs.py` (new), `test_release.py`, `test_inventory_pages.py`
- `packaging/windows/StockFlow.iss`, `build.ps1`
- `README.md`, `CHANGELOG.md`, `docs/DEPLOYMENT.md` (new), `docs/ROLLBACK.md`, `docs/qa/`, `docs/plan/`

Nothing was committed or pushed. The working tree also holds the earlier uncommitted work.

## 12. Build

| Item | Value |
| --- | --- |
| Version | 0.2.0 |
| Program folder | `dist/StockFlow` (dummy server address) |
| Verification installer (real identity: **do not run**) | scratchpad `rel020/StockFlow-0.2.0-VERIFY-ONLY-dummy-server.exe`, SHA-256 `2A6DF697…01DDE5` |
| Test installer | scratchpad `rel020/StockFlowTest-Setup-0.2.0.exe`, SHA-256 `74CD5FA5…F959` |

## Your installation and data

The restored `3bcaf6b` program is as restored (293 of 293 files), never launched. The 13 data files match their
hashes and times. The protected copy, rehearsal folder, rebuild folder and renamed folder are untouched. The two test
installations (`StockFlowTest`) were removed; their data folder was not touched.
