# Production readiness, 29 December 2026

> Newer: `Final_Verification_2026-12-29.md` (version 0.2.0).

## Final decision: NOT READY FOR CLIENT DEPLOYMENT

Offline entry, automatic upload, money consistency across three copies and role refusals now pass on the development
project. Two serious faults were found: **User Name sign-in never works on the hosted project**, and **a receipt photo
cannot be viewed once it has synced**. No clean PC was used and no production project is chosen.

## User Name sign-in fix: review before applying (waiting for approval)

Project `pxaylcnpmfnvkeajyaiu` (linked CLI project and the built program's `release.toml` agree). Nothing was applied or
deployed.

**Change.** Migration `20270204000000_name_sign_in_read.sql` has one statement:
`grant select (user_id, user_name) on public.app_user to service_role;`. It creates no policy, function or table and
removes nothing. The `name-sign-in` code change is in `index.ts` only: a failed read now raises an error (HTTP 500)
instead of answering "Wrong user name or password". `handler.ts` is identical to the deployed one.

**Why the file says February 2027.** The number is an order counter, not a date: one step per migration.
`20270101000000_attachments.sql` was committed on 17 December 2026. Renaming applied migrations is not possible.

**Security effect (read-only checks on the hosted database).**

- Today `service_role` holds `TRUNCATE`, `REFERENCES`, `TRIGGER`, `MAINTAIN` on `app_user` and no `SELECT`.
- It gains read of two columns, `user_id` and `user_name`, for all rows. It bypasses RLS by design. It cannot read
  `full_name`, role or status through this grant, and gets no insert, update or delete.
- `anon` has no table or column privilege on `app_user`. `authenticated` keeps its own-row policy
  `app_user_self_read`. Neither changes.
- The service_role key is held only by the Edge Functions, never by the program.
- The function answers the same 401 text for an unknown name and a wrong password, and the attempt limit runs before the
  lookup. A known name makes one more server call than an unknown one, so response time could differ slightly (not
  measured). This exists in the current code too.

**Backup.** Read-only JSON export of 40 public tables (1,781 rows, counts match the live tables), the table and column
access lists, and the deployed function source. Rollback:
`revoke select (user_id, user_name) on public.app_user from service_role;` and redeploy the saved function. Not a full
database dump (no Docker here); sign-in accounts are not in it.

**Tests.** Server SQL with all migrations on a local PostgreSQL 16: passed. Edge Function tests (Deno 2.9.10): 14
passed; `deno check` of both functions passed. The real `index.ts` was run against a stand-in server:

| `app_user` read | Deployed code | With the change |
| --- | --- | --- |
| Refused (hosted today) | 401 "wrong password" | 500 |
| Allowed, right password | 200 | 200 |
| Allowed, wrong password | 401 | 401 |

## Receipt viewing (local code, this session)

The Attachments tab lists files on this PC and, when online, the server's list for that record. A file is downloaded
only when opened, checked against its content hash, kept in the program's attachments folder, and then opens offline.
The local copy is no longer deleted after upload. The bucket stays private; the existing policy `private.may_attach`
(view permission of the record's screen) decides. No server change. No photo field is in Field Visibility, so view
permission alone decides. By the current role table Viewer may view Daily Expenses, so Viewer may open an expense
receipt. A file removed from the cache is downloaded again when opened.

## Incident: the real installation was overwritten (29 December 2026, 05:16)

The assistant meant to install the new build as the separate test program and instead ran the normal installer
(`packaging/windows/Output/StockFlow-Setup-0.1.0.exe`), which has the real program's identity. The program files in
`%LOCALAPPDATA%\Programs\StockFlow` are now the unreleased build of 29 December, pointing at the development project.

- Data folder `%LOCALAPPDATA%\StockFlow`: unchanged (13 files, same names, sizes and times). The program was not started.
- Its main database is at schema 56. **Starting the installed program would upgrade it to 59** (a backup is written
  first), and the earlier program would then not open the upgraded file.
- The assistant has no copy of the earlier program files. Restoring needs the earlier installer, or a rebuild from the
  source of that time.
- The test installation was not updated, so the installed-application check of this build is still open.

### Recovery and restore (29 December 2026)

Each step ran only after the owner approved it.

| Step | Result and evidence |
| --- | --- |
| Protective copy | 13 data files copied to `Documents\StockFlow-protect-20261229`; 13 of 13 SHA-256 match |
| Rebuild | Commit `3bcaf6b` exported to `Documents\StockFlow-rebuild-3bcaf6b` and built with the original commands. Installer SHA-256 `3715D296D76B719DCEAF0430CFE882F908EC4204D54BE1B42A88C5E9B1F00C66`; not byte-identical to the original, which no longer exists |
| File list | Same 295 files as the replaced installation; migrations 0001 to 0056 only, same text |
| Rehearsal | Two offline starts on a copy of the version 56 database: sign-in screen, schema 56, integrity ok, no table changed |
| Restore | Wrong program folder renamed to `Programs\StockFlow-wrong-20261229`; rebuild installed silently, not launched |
| After restore | 293 of 293 program files equal the rebuild; desktop and Start menu shortcuts point to it; 13 of 13 data hashes and file times unchanged |

Not verified: the restored program on the real data folder, sign-in, and sync with the development server, which has
had later migrations. Do not start the program in `Programs\StockFlowTest` or `dist\` without `STOCKFLOW_HOME`, and do
not run the uninstaller inside the renamed folder (it records the real location).

## PD-91: Manager and Accountant amounts (approved and built locally)

**Cause.** Shipped cost defaults hid entry totals from Manager on 13 forms, in the Detail View, and the server stripped
them from downloads.

**Change.** 40 keys (entry amounts and rates) are no longer hidden by default from Manager or Accountant:
`fields.TRANSACTION_MONEY` and migration `20270205000000_transaction_money.sql`. Cost, profit, stock value and salary
figures, saved rules, Viewer and Owner are unchanged. The Owner's cost-field list can no longer hide these keys.
Two older tests asserted the old Manager behaviour; their restriction checks now run as Viewer.

| Point | Result | Evidence |
| --- | --- | --- |
| Manager can create authorized entries | PARTLY | Posting tests saved 30 entry types as Manager. 24 tests still fail as Manager and 31 as Accountant, identically with the change switched off: role limits (no payments, no pay rights, Owner-only write-offs) and tests written for the Owner |
| Manager sees totals | PASS locally | Build: Bora Entry shows Bill Amount and Claim, Sales Invoice shows Total |
| Manager sees amounts after sync | **FAIL on hosted** | Fresh Manager PC holds no amount for EX-0001, nor for EX-0002 which it saved itself. Needs migration 20270205 on the server |
| Accountant amounts and allocation | PASS | PAY-0002 Rs 100 allocated oldest-first against correct balances 1,000.00 and 200.00; server EX-0001 allocated 350.50 |
| Cost, profit, stock value, salary hidden | PASS (tests) | `test_fields.py`, SQL `zz_transaction_money_test.sql`; no cost lines on the Manager Sales Invoice |
| Viewer unchanged | PASS (tests) | Not signed in with an active Viewer in the program |
| Owner unchanged | PASS (tests) | Not signed in as Owner with this build |
| Nothing removed | PASS | Only new migration files; local upgrade test below |

Not changed, by existing rules: Manager cannot make payments, has no party ledger (the server rechecks credit limits),
and a PC without View Salaries does not calculate contract earnings (server side not checked in this pass).

## Second build and verification

| Item | Result |
| --- | --- |
| Tests in the build | 2036 passed, 103 skipped |
| Installer | Built. SHA-256 `B07FBD71DA7C69E925DE2AD5355D67ECA1904FA79F16145F5E8DE79A1D3FACEE` |
| Server SQL (local PostgreSQL 16), ruff, mypy, validate_pack | Passed, 676/676 |
| **Installed** program | **NOT TESTED**; a later attempt installed over the real program, see the incident above |
| Packaged program from `dist\StockFlow`, separate data folders | Run as below |
| Receipt: Manager attaches, saves, uploads | PASS; local file kept |
| Receipt: Accountant on another data folder opens it | PASS; listed without download, fetched on open, hash verified |
| Receipt: offline reopen | PASS |
| Receipt access refused | Anonymous: list 42501, download 404, public URL 400. Deactivated Viewer: 0 rows, download 404 |
| Real installation and its data | **Program files overwritten** (incident above); data unchanged |

**Migrations.** New: `20270204000000_name_sign_in_read.sql`, `20270205000000_transaction_money.sql`. **Neither is
applied.** On a throwaway database holding 1,822 rows, applying both left 660 columns, all row counts and contents
identical. Local schema (59 versions, none new): upgrade from each older version matches a fresh database.
Rollback of 20270205: restore `private.field_state` from 20270203 and drop `private.transaction_key`.

## Signed-in verification (installed program, development project)

The owner signed in; test users were then used. Three data folders of one installation on one PC stood in for three
PCs; **two separate Windows installations were not tested**. Offline was simulated by pointing the program's HTTPS
traffic at a dead local proxy. Test records: `TEST_Data_Log_2026-12-29.md`.

| Check | Status | Evidence |
| --- | --- | --- |
| Dashboard and every menu page (Owner) | PASS (opening only) | 71 menu positions opened; no error in the log. Not every form was saved |
| Add user, change role, reset password, deactivate | PASS | From the Users page |
| Forced password change at first sign-in | PASS | Until then the server gives no data |
| Sign-in by email | PASS | Owner, Manager, Accountant |
| Sign-in by User Name | **FAIL** | Refused with the right password (below) |
| Deactivated user | PASS | App: "This user is inactive. Ask the Owner." Server: no rows, saves 403 |
| Offline sign-in | PASS | "Offline sign-in", "Server not reachable, will retry" |
| Offline expense with receipt | PASS | EX-0001 queued |
| JPG to WebP | PASS | 84,104 bytes to 6,840 bytes; `image/webp` in the private bucket |
| Automatic upload after reconnecting | PASS | One document, one ledger line, one object, one link; no duplicate |
| Second copy receives masters and entries | PASS | Owner and Accountant figures equal the server |
| Partial payment (Accountant) | PASS | Allocated to EX-0001; asks before the account goes below zero |
| Money after payment | PASS | Payables 1,000.00 (1,250.50 - 250.50), supplier -1,000.00, bank -250.50 |
| Server Integrity Check | PASS | 21 of 21 |
| Receipt viewable after sync | **FAIL** | Below |
| No unnecessary re-download | NOT TESTED | Local tests only |
| Conflict between two PCs, concurrent edits, credit limit across PCs | NOT TESTED | |

### Server refusals, called directly

| Role | Result |
| --- | --- |
| Not signed in | Tables and RPCs refused (401) |
| Viewer | Reads parties; no ledger, cash or audit rows; party save refused; table write 403; admin-users 403 |
| Manager | No ledger, cash or audit rows; may add a party (permission table allows); admin-users 403 |
| Accountant | Reads ledger and cash; party save refused (view only); admin-users 403 |
| Temporary password | Reads nothing, saves refused |
| Deactivated | Signs in to Supabase Auth but reads nothing and saves are refused |

### Faults

| Priority | Fault | State |
| --- | --- | --- |
| P1 | **User Name sign-in fails for everyone on the hosted project.** `service_role` may not read `app_user`; the function ignored the error and answered "wrong password" | Fixed locally: migration `20270204000000_name_sign_in_read.sql`, test `zz_name_sign_in_read_test.sql`, server SQL passed; `name-sign-in` now reports a failed read (not tested, no Deno here). **Not applied or deployed: needs approval.** Email sign-in works |
| P1 | **A synced receipt cannot be viewed.** After upload the program deletes its local file; no PC downloads attachment records, and the Detail View has no download. Owner saw "Attachments (0)" for EX-0001 | Open. Needs a feature: download attachment records and fetch the photo on demand |
| P3 | Expenses: "Total for <date>" stays at its old value when an entry arrives by sync | Open |
| P3 | Field Visibility shows default-hidden money rows for Manager beside the note "money is not hidden from Manager" | Open |

Manager and Viewer still see no money on documents by the shipped cost and pay defaults (137 fields); the PD-91
policy covers saved rules only (PERMISSIONS_REFERENCE section 7). The books are not held back by these defaults. A
Manager does not download the party ledger. Confirm this is what you want.

### Public sign-up (unchanged, awaiting your decision)

Enabled (Supabase default). The app never calls sign-up, invitations or email recovery; users are added through
`admin-users`. A self-registered account gets no role and sees nothing. Turning it off does not affect existing users,
Owner sign-in or adding users; this is from code reading and documented behaviour, not tested. Recommended for
production: sign-up off, email provider on, anonymous off, minimum password length 10 or more.

Rows marked BLOCKED or NOT TESTED in the earlier run below are superseded by the tables above.

## Installer, upgrade and restore (earlier run)

Environment: Windows 10 Pro 10.0.19045 developer PC (**not a clean machine**; Windows Sandbox not available). Test
installers used a separate AppId, install folder and data folders; the real StockFlow install and its data were not
touched. The program ran with no Python on `PATH`. Hosted project `pxaylcnpmfnvkeajyaiu` (name `stockflowdev`; the CLI
labels it "production"; the owner states it is the development project). Screenshots: `evidence_2026-12-29/`.

### Phase 1, hosted Supabase (read-only in this run)

| Check | Status | Evidence |
| --- | --- | --- |
| Project identified | PASS | `pxaylcnpmfnvkeajyaiu`, from the built configuration |
| Schema equals the app's | PASS | 20270203000000 |
| Tables and RLS | PASS | 40 public tables, none without row security |
| RPC functions | PASS | All 38 called by the app exist |
| Storage and Edge Functions | PASS | Private `attachments` bucket; `admin-users`, `name-sign-in` active |
| Owner sign-in | PASS | Signed in by the owner from source at 02:38; `last_login_at` recorded |
| No access without sign-in | PASS | 10 tables and 5 RPCs refused (401); bucket lists nothing; `admin-users` 403 |
| Manager, Accountant, Viewer, disabled user, on the server | BLOCKED | Only an Owner account exists; creating users is a write |
| Public sign-up | FAIL | Enabled. A new account gets no app role. Turn off (hosted setting, needs approval) |

The migrations and functions were applied earlier on 29 December with the owner's approval.

### Phases 2 to 4, Windows

| Check | Status | Evidence |
| --- | --- | --- |
| Fresh build and installer | PASS | 2029 tests passed, 103 skipped, inside `build.ps1`; SHA-256 B9F568C0...8C8EAD; 47 MB; unsigned |
| Package contents | PASS | No `.env`, database or secret key; no Pillow; WebP plugin present |
| Install (test AppId) | PASS | 4 to 6 s, no administrator prompt |
| First start, restart | PASS | 1.1 to 1.8 s, 0.9 s; no error in the log |
| Second copy refused | PASS | "StockFlow is already open on this PC." |
| Install on a clean PC | BLOCKED | No clean machine |
| Dashboard and modules in the installed program | NOT TESTED | Needs a sign-in |
| Offline use of the installed program | NOT TESTED | Needs a sign-in, then the network off |
| Upgrade over the 28 December build | PASS | All tables and the photo identical; `config.toml` kept; one database |
| Schema step 58 to 59 | PASS | Simulated by removing 0059's triggers; backup `before-v59` written; data identical |
| Edit an older entry after upgrade | PASS | BE-0002 edited with current source code, not through the installed screens |
| Upgrade from a released client version | NOT TESTED | No version has been released |
| `--backup` | PASS | Zip holds the database and the photo |
| Restore refused while open | PASS | Exit 1 |
| Restore after database and photos were lost | PASS | Identical tables and photo |
| Damaged database | PASS | Failed first (below), passed after the fix |
| Queued uploads after restore | PASS | Upload queue rows identical; actual upload not tested |
| Uninstall, silent | PASS | Program removed, data kept |
| Uninstall with its three questions | NOT TESTED | Needs a person |

### Phase 5, offline and sync: BLOCKED

Needs writes to the hosted project. Not done: offline entries, automatic upload, no duplicates, photo upload, no full
download on reopen (of the installed program). Local tests of these pass.

### Phase 6, money and roles

| Check | Status | Evidence |
| --- | --- | --- |
| PD-91 policy, app and server SQL | PASS | Local tests and local PostgreSQL 16; migration applied |
| Sales Invoice, Pay Worker, payments, cheque, expense | PASS | Driven on the Windows renderer from source with seeded data |
| Roles, disabled user, session, refused access | PASS (local only) | Automated tests; hosted checks BLOCKED |
| Credit limit and balances for a Manager on a real second PC | NOT TESTED | Default permissions withhold the ledger (`PD-91_Analysis.md`) |

### Bugs found and fixed in this run

| Priority | Fault | Fix |
| --- | --- | --- |
| P0 | Installed program with a server configured crashed on a damaged database; restore could not run either | `services/server_scope.py`, test in `tests/test_server_scope.py` |
| P2 | `--debug` wrote HTTP headers to the log file | `logging_setup.py`, `tests/test_logging_setup.py` |

### Before a client installation

1. Approve migration 20270204 and the `name-sign-in` deploy; check User Name sign-in.
2. Build receipt viewing (or tell the client receipts cannot be viewed in the program yet).
3. Choose the production project; build with `build.ps1 -EnvFile .env.production` (the installer points at the
   development project).
4. Install on a clean PC, and test two real PCs.
5. Turn public sign-up off there; decide on a code-signing certificate.
6. Commit the work (nothing is committed).

---

The sections below are the earlier report of the same day.

## 1. Executive summary

**Verdict: not ready for client delivery.** Local tests pass. Nothing about the current code has been verified on a
hosted Supabase project or on a clean client PC, and all recent work is uncommitted.

This report covers the readiness pass and the later two-part pass (engineering, then screens and documentation).
Detail stays in the bug registers, `Security_Audit_2026-12-29.md`, `Uninstaller_Audit_2026-12-29.md`,
`Local_Encryption_Assessment_2026-12-29.md`, `PD-91_Analysis.md`, `UI_Field_Inventory.md` and
`DEPLOYMENT_CHECKLIST_migrations.md`.

## Evidence

| Level | Result |
| --- | --- |
| Local automated (pytest), combined tree | 2020 passed, 103 skipped (99 permission rows where the role may add, 2 need staging, 1 needs fonts, 1 is Linux only) |
| Static | ruff (`src`, `tests`), format, mypy clean; `validate_pack` 676/676 |
| Local databases, copies | v55, v56, v58 (two), v59 upgrade to v59; row counts unchanged, `integrity_check` ok, 0 book differences |
| Run from source, temporary data folder | Start, second instance blocked, backup, refused restore while open, damaged database blocked then restored |
| Screens | Offscreen screenshots at 1366x728 as Owner, mostly empty data |
| Docsite | Built offline; link check 0 problems |
| Server SQL, sign-in race, posting concurrency, Edge Functions | Passed earlier on 29 Dec; **not rerun** (no PostgreSQL or Deno on this PC). `supabase/` unchanged since |
| Hosted Supabase | **Not tested** |
| Windows installer and packaged program | **Not built or tested with the current code.** `dist/` predates it |
| Linux package | Not rebuilt |

## 2. Engineering findings and changes

| ID | Priority | Fault | Fix |
| --- | --- | --- | --- |
| BUG-23 | P0 | Opening a receivable bill froze the program | Fixed earlier today |
| BUG-24 | P1 | `--restore` failed on a damaged database | Fixed earlier today |
| PERF-1 | P1 | Other Sales froze about 41 s with 2,000 yarn lots | Fixed, 0.36 s (`services/ops/sales.py`) |
| R-7, R-9 | P2 | Two copies on one database; restore while open | One program per database; restore refused while open |
| R-8 | P2 | Damaged or newer database gave only a general error | Message names the newest backup and the restore command |
| R-6 | P2 | `--backup` and `--restore` reported nothing without a console | Message box added (not run in a packaged build). No Restore button yet |
| UN-1, UN-2 | P2 | Uninstaller deleted backups; `--purge-data` asked nothing | Backups kept unless a third Yes; `--confirmed` required |
| Uploads | P2 | A refused photo stayed failed; one server fault blocked other photos | Retried at each start; others no longer blocked |
| Config, restore | P2/P3 | Broken `config.toml`; unsafe zip paths; non-atomic swap | Clear error; paths checked; atomic swap |

R-7, R-8, R-9 and UN-1, UN-2 are verified from source only, not in a packaged build.

## 3. to 6. Screens and fields

- All 50 document forms now have headed sections, a red `*` on required fields, "Auto" and condition notes, a
  "Calculated" block, closed groups for rare fields (with a filled count), and pinned Save / New / messages.
- About 504 fields: Required 151, Optional 176, Auto 81, Conditional 33, Advanced 63 (classes overlap where an auto or
  conditional field sits in a closed group). Compared with the pre-change copy: no field lost or added.
- Module by module list and every field's place: `UI_Field_Inventory.md`. Masters already had this layout. Stock views,
  Reports, ledgers, Loom Board and Admin pages were looked at and not restructured.
- The `required` marks in `ui/pages/document_layout.py` are a hand copy of the service rules. Validation itself is
  unchanged and stays in the services.

Not done: sign-in, setup, change-password and Beam Finished dialogs; `*` on line grid columns; table, filter, empty and
error states; manual screenshots and chapter text; Urdu labels.

## 7. and 8. Security and Pillow

- No new critical or high finding in what was read.
- **SEC-09 (Pillow) closed by removal.** CVE-2026-137940 affects every Pillow up to 13.0.0 and has no fixed version.
  The program never imported Pillow (Qt converts to WebP), so the dependency was removed from `pyproject.toml` and
  `uv.lock`. **Run `uv sync` before building**: the existing `.venv` still holds Pillow and the packager could bundle it.
- **SEC-11 (new, low, from code, not reproduced):** a user on a temporary password can still save or cancel their own
  unsigned payment invoice. Needs a server migration and a PostgreSQL test.

## 9. PD-91

Server books stay correct. A Manager's or Accountant's PC calculates on partial data, so this is not display only:
credit limit and overdue blocks and default bill allocation use it, and allocations are saved. Below-zero cash warnings
exist only in the app. Recommendation for delivery: set no money-hiding rule for those two roles. See
`PD-91_Analysis.md`.

## 10. to 12. Sync, performance, database

- Sync (code review and existing tests): outbox, backoff, idempotency, cursor download and conflicts sound. One edge
  left: an error inside a local applier would resend the same entry for ever and hold the queue.
- Performance (2,000 parties and purchase entries, offscreen): window 0.2 s; first page open at most about 1.1 s;
  search at most 0.2 s; 435 MB after all 71 pages. Not measured: hosted sync, factory PC, Returns with many sales.
  Lot views scan all documents, so cost grows with history.
- Local migrations: see Evidence. No server migration was added or applied in this pass.

## 13. and 14. Documentation and changed files

Appendix "N. Entry form layout" (English and Hinglish), `Technical_Mapping.md` §5, `docs-site/sync.py`.
Changed in the two-part pass: `src/stockflow/{app.py, config.py}`, `services/{backup, uninstall, field_service,
ops/sales}.py`, `sync/{uploads, worker}.py`, `ui/{forms.py, pages/document_layout.py (new), document_page.py,
master_page.py, payment_auth.py, users.py}`, `packaging/windows/{StockFlow.iss, build.ps1}`, `pyproject.toml`,
`uv.lock`, tests (`test_startup_safety`, `test_pick_list_speed`, `test_ui_document_layout` new; `test_uninstall`,
`test_uploads`, `test_field_enforcement` changed). The tree also holds earlier uncommitted work.

`stockflow-core.xml` (7.6 MB, untracked, repository root) is a packed copy of source files made by neither pass.
Do not commit it without checking it.

## 16. Open items

**Category A, before delivery**

| ID | Item | Needs |
| --- | --- | --- |
| R-1 | Migrations 20270200 to 20270202, anything else the target project lacks, and both Edge Functions | Target project named, then approval. Claim-limit migration before `name-sign-in` |
| R-2 | Hosted verification not done | A test project and its credentials file |
| R-3 | No Windows install, upgrade, restore or uninstall test | A clean PC or VM |
| R-4 | PD-91 | Owner decision |
| R-5 | Work uncommitted, on one disk | Approval to commit and push |
| Build | `dist/` is stale; without `-EnvFile` the build takes `.env` | `uv sync`, then `build.ps1 -EnvFile .env.production` |
| Screens | Bora Entry, Sales Invoice, Dispatch, Pay Worker on the client screen and scaling | A person |

**Category B, after delivery:** SEC-03, 04, 06, 08, 10, 11; no idle lock; BUG-19 (stock views and Payables load on the
screen thread); BUG-09, 10, 11; Restore button; show the incomplete-books warning on Dashboard, Reports, lists, Detail
Views and Sales Invoice; Other Sales refreshes its pick lists twice on open; Detail View shows Credit Days as `30.00`;
a new entry shows "Supplier: required" before anything is typed; manual screenshots; Urdu.

## 17. Owner decisions

1. PD-91: deliver with no money-hiding rules for Manager and Accountant?
2. Which Supabase project is production?
3. Approve applying the migrations and deploying both functions to it?
4. Approve commit and push?
5. Factory PCs: require BitLocker and a Windows password? Password minimum? Code-signing certificate?
6. Keep backups by default on uninstall?
7. Are the closed field groups right, above all Credit Days (Bora Entry) and For Month (Purchase Bill, Expense)?

## 18. Hosted staging still to verify

Sign-in by email and User Name (also parallel wrong tries), forced password change with its `auth.users` trigger, four
roles and hidden fields, upload, download, photos, deactivation, password reset, two PCs, payment approval.

## 19. Windows installer still to verify

Install, first sign-in, WebP photo attach in the packaged build, upgrade from the old version with unsent entries,
second launch says already open, `--restore` message boxes, the three uninstall questions, silent uninstall keeps data.

## 20. Recommendation

Do not deliver yet. Deliver a supervised pilot once Category A is closed.
