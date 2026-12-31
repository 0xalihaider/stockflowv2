# StockFlow Status (updated 2026-12-24, acceptance pass done)

## Current phase
**Every phase has acceptance tests (24 Dec).** 424 of 436 active steps DONE; 6 CODED, 6 TODO (all Phase 13/14 steps that need the owner or a real machine). The work since `ba988f0` is committed on branch `phase-3-6`, not pushed.

## In progress
None.

## NEXT STEP
1. Check the new screens by eye.
2. Push branch `phase-3-6` when the owner confirms.

## Still CODED or TODO
| Step | What it needs |
| --- | --- |
| P13-05, P14-02 | A staging Supabase project |
| P14-01 | Reference factory hardware (all budgets met on this PC) |
| P14-03 | A version tag |
| P14-08 | Reinstall of a previous installer |
| P14-13 | A code-signing certificate, or a Windows build to check the checksums (Linux checksum works) |
| P14-04, 05, 06, 12 | Clean Windows and Linux machines |
| P14-15, P14-16 | Checklists and sign-off (every CC-01 to CC-74 now has a tagged test) |

## Fixed in the acceptance pass (24 Dec)
Server: 20270181 to 20270192 (Final Settlement, packer and than-tool earning reversal, processor bill checks, waste Reuse and Sell, yarn sale, opening waste write-off, opening beams, closing Opening Stock, selling opening packed goods, photos on three screens, cancelling a cheque status).
App: opening yarn and thans flagged by Integrity Check; cost figures shown to a Manager on a saved Sales Invoice; sales by type wrong with a return; sales and returns counted on different bases; factory logo upload crashed; server backup restore always failed (`tools/server_backup.sh`).

Decisions to confirm: PD-97 (only the Owner cancels a cheque status); sales figures are after discount and without tax; packed Opening Stock has an optional piece length.

## Development server (`stockflowdev`)
Migrations up to 20270192 are applied (24 Dec). `admin-users` and `name-sign-in` are deployed; one Owner exists. Applying migrations needs the owner's agreement. To try the app: `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options". Ask first: PD-82 (does a double-beam loom weave one cloth from two warps?), PD-83 (finishing a beam whose last than is not doffed) and PD-91 (hold back whole book lines when a money field is hidden?). Also needed from the client: Urdu names for the field labels, and a translator for the Urdu help texts.

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). The repository is public on GitHub. No tests run on GitHub (owner, 28 Dec): run them locally. Build the Windows installer with `gh workflow run ci.yml`. The uncommitted work has never run in CI.

## Last check results (2026-12-24, end of the acceptance pass)
pytest 1877 passed, 101 skipped (99 permission-matrix rows where the role may add, 2 need staging); `tools/test_server_sql.sh` passed; ruff, format, mypy clean; validate_pack 676/676; Linux package built with SHA-256. Deno (12 passed earlier the same day) not rerun: `deno` not on PATH.

## Working tree on 2026-12-27 (supersedes the check results above)
The uncommitted weaving checks make 4 tests fail and 1 hang; 1 PDF test fails offscreen on Windows (also on `8810ced`). pytest 5 failed, 1895 passed, 102 skipped, 1 deselected. ruff, format, mypy clean; validate_pack 676/676. Details: `docs/manual/Documentation_QA_Report.md`.

## QA audit, 2026-12-27
Not ready for delivery. Report, bug register (21 application defects, 4 of them P1), coverage matrix, fix plan and pending tests: `docs/qa/`. New P1: editing or cancelling a processor Stock Adjustment after the receipt creates phantom stock (BUG-13). Fresh run: pytest 1895 passed, 5 failed, 102 skipped, 1 hangs; server SQL and 12 Edge tests passed. No code changed.

## BUG-13 and the closed-issue hole fixed, 2026-12-28 (`fcd6675`, `2f11e15`, not pushed)
An At processor Stock Adjustment cannot be edited or cancelled after a later receipt (app and migration 20270194, not applied to any server). A new one on a closed issue is refused (migration 20270195). pytest 1906 passed, the same 5 failed, 102 skipped, 1 hang deselected; server SQL all passed. BUG-01, 02, 03, 12 untouched.

## Offline and sync audit, 2026-12-28 (not committed)
Reports `docs/qa/Offline_*.md`, `Sync_Bug_Register.md`, `Supabase_Data_Mapping.md`. Fixed: PostgREST 503/504 codes are retried. Open P1: a second PC can keep other stock or allocation figures than the server (SYNC-02/03); it is now flagged, not corrected. Real sign-in and download checked against the development project; upload not. pytest 1913 passed, the same 5 failed, 102 skipped, 1 deselected.

Second pass, same day: SYNC-02/03/05/06 and BUG-01/02/03/04(part)/06/07/08/14/15/18 fixed. Real upload, photo and offline sign-in verified on the development project. Full pytest 1919 passed, 1 failed (number limit, fixed; its 31 targeted tests passed, full suite not rerun), 103 skipped, 1 deselected. Migrations 20270193 to 20270195 not applied.

## Payment authorization and Pounds, 2026-12-28 (not committed)
Built: payment authorization (switch off by default, PD-100, `docs/PAYMENT_AUTHORIZATION.md`), "Pounds" instead of "lbs", clearer User Name sign-in error, WebP logo. Server migrations 20270197 and 20270198 are not applied anywhere. Server SQL, ruff, mypy, validate_pack and the new tests passed; the full pytest result is not yet recorded. Not checked: new screens and printing by eye, Windows, a real approval against a Supabase server.

## Contract Rates, 2026-12-28 (not committed)
Quality Master's Contract Rates fixed: one line per job, basis, grade and loom type, All qualities included, hidden without View Salaries or with Contract pay off, also in Quality Info; no migration. Full pytest 1953 passed (one a temporary screenshot test, since removed), 13 failed, 101 skipped. The 13 are tests not yet updated for payment authorization, Pounds and the WebP logo.

## Pre-deployment QA run, 2026-12-28 (not committed)
pytest 1964 passed, 0 failed, 103 skipped; server SQL, 12 Edge tests, ruff, mypy, validate_pack passed; Windows PyInstaller build starts. Fixed BUG-04, 05, 12 (migration 20270199 and `name-sign-in` not applied or deployed). Report: `docs/qa/Final_QA_Report_2026-12-28.md`. This supersedes the older check results above.

## Master implementation, Phase 1, 2026-12-28 (not committed)
Resume from `docs/qa/MASTER_IMPLEMENTATION_ROADMAP.md`. Done: SYNC-03 on non-Owner PCs (migration 20270200), PD-91 warning, BUG-16, 20, 21. pytest 1976 passed, 103 skipped; server SQL passed; ruff, mypy clean. Waiting on the owner: PD-91, BUG-09/10/11, server migrations.

## Master implementation, Phases 2 to 4, 2026-12-28 (not committed)

Phase 2 done (local migration 0059: audit log cannot be deleted). Phase 3 done on a local PostgreSQL (`posting_concurrency_check.sh`). Phase 4: SYNC-04, 07, 08 fixed (local tests only); SYNC-09 left. pytest 1980 passed, 103 skipped; server SQL, ruff, mypy passed.

## Master implementation, SYNC-09 and security audit, 2026-12-29 (not committed)

SYNC-09 fixed; a PGRST202 fault in the line comparison fixed. pytest 1992 passed, 103 skipped; ruff, mypy clean.
Local audit: `docs/qa/Security_Audit_2026-12-29.md`. The `dist/` build of 28 Dec 23:59 predates these two fixes: do not
ship it; rebuild after review.

## Security hardening, 2026-12-29 (not committed)

SEC-01, 02, 05, 07 fixed locally; migrations 20270201 and 20270202 written, not applied; `name-sign-in` not deployed.
pytest 1994 passed, 103 skipped; server SQL, 14 Edge tests, ruff, mypy passed. Reports: `docs/qa/Security_Audit_2026-12-29.md`,
`Uninstaller_Audit_2026-12-29.md`, `Local_Encryption_Assessment_2026-12-29.md`. Do not ship `dist/`: it predates this.

## Readiness pass, 2026-12-29 (not committed)

Fixed: BUG-23 (opening a receivable bill froze the program) and BUG-24 (a damaged database could not be restored).
pytest 2003 passed, 103 skipped; ruff, mypy clean. Open list: `docs/qa/Production_Readiness_2026-12-29.md`.
`dist/` predates both fixes: do not ship it.

## Development deployment and release pass, 2026-12-29 (not committed)

Migrations 20270204 to 20270207 applied to development and `name-sign-in` deployed (version 3), after a verified dump.
Found P1: any user could create a payment invoice by direct call; fixed by migration 20270208, **not applied**.
pytest 2043 passed, 103 skipped; server SQL, 14 Edge tests, ruff, mypy passed; test installer checks passed.
**RED:** no production project, 0208 not applied, installed program not signed in, no clean PC, uncommitted.
Report: `docs/qa/Final_Verification_2026-12-29.md`.

## Known broken or risky
**Data and server**
- The commits after `ba988f0` exist only on this PC until pushed.
- Opening Stock is a set of tabs, not the step-by-step wizard.
- The nightly run needs pg_cron on the server; without it the check runs only on demand.
- On the real server only email sign-in, the Owner's profile, one RPC and an empty download are checked. Uploading entries and photos, approvals, deactivation, password change, User Name sign-in and adding users are not.
- No document has been saved against the real server; app and server are compared only on a local PostgreSQL (`zz_parity_test.sql`; rerun `tools/gen_parity_test.py` after changing either side).

**Permissions and hidden fields**
- When a rule hides a money amount, the server does not send that role the matching bill, ledger and cash lines, so its payables list and balances are incomplete (PD-91).
- After a new rule, documents and masters already on a PC are cleaned at the next online sync, but bill, ledger and cash lines already there are not.
- Field Visibility still lacks two things in PRD §10.3: the Owner cannot choose the default of a hidden required field (it is fixed per field), and there is no single "hide for everyone". The preview is a list of fields, not the real form.
- Payment "Pay" lines are sent whole, whatever the field rules say. A rule that changes while an entry is open reloads it and loses unsaved typing.
- Anyone with a hidden field cannot read the server audit log directly. The field checks at each download have not been timed on large data.
- No document type asks for approval yet: P8-39, PY-11, PC-07 and P7-09 must each switch it on in the app and in `private.approval_kind()` on the server.
- An approval queued by a user who is then deactivated cannot be sent for them; cancel it and decide again.
- Approvals open from a status bar button until the dashboard card exists (P10-13).
- Migration 20270115 moves dropped v2 permission rows to `role_permission_retired`; custom roles with only `gate.inward` lose gatepass read.
- Permission changes reach an open screen at the next sign-in (deactivation signs the user out at the next sync).
- A pay rate pulled by the Owner stays in that PC's database file; the screens hide it from a Manager, but the file itself is not encrypted (EQ-07).
- A wrong password offline is not rate limited beyond the slow hash; offline sign-ins are not in the server audit log.
- The debit note of a sizing claim is seen only with the Bora Entry view permission (PD-87).

**Screens, help and lists**
- Switching a feature changes the menu at the next sign-in. The "When off" texts describe the PRD behaviour, and part of it is not built yet.
- All help and switch texts in Urdu need a translator. Only 11 field names have an Urdu label; the rest, and the menu and buttons, stay in English. No Nastaliq font is bundled, and the Urdu display has not been checked by a reader.
- The Feature Control, Users and Roles pages and some calculated fields and columns have no field help, and the release check does not see them.
- Importing an old help spreadsheet overwrites newer Owner edits.
- Users, Roles and Sync Conflicts rows have no Detail View. Lot, beam and than views have no History or Attachments tab.
- Stock views (except Movement History) and Payables still read everything in one query on the UI thread. 50,000 real movements took 30 seconds to load in full, not timed again since index 0032.
- The column chooser is not remembered. Lists have been printed only to PDF, and the installer has not been built with `openpyxl`.
- Masters show no name and time when a second edit is refused (PD-96).

**Offline and numbering**
- Rounding from Settings covers lists, totals, exports and prints only; forms, Detail Views and challans still show 2 decimals.
- The offline Audit Log lists only what was done on this PC.
- Without a PC code, two PCs offline at once can issue the same number; the server refuses the second, which then has to be settled in Sync Conflicts.
- Shared PC: another person's queued entries wait until that person signs in; entries of a deactivated or unknown author wait for the Owner to approve or cancel.
- A PC with an old copy of the switches can still make a legacy gatepass; it stays on that PC only.
- A Loom Status record without time or reason, sent by an older build, lands in Sync Conflicts.
- Two PCs offline can each use the same supplier advance on a new bill; the server does not yet refuse the second.
- A Manager cannot download the ledger by default, so an offline credit check on a Manager's PC has no balances (affects P7-09).

**Weaving and stock**
- Finishing a beam locks its thans (revisit in IV-12 and PY-07).
- Double-beam looms: one beam per than and per production entry (PD-82).
- Loom board tiles have not been checked by eye; 270 × 250 may clip with two beams and several shifts. Loom history is not paged.
- Waste stock and adjustments handle three waste types (sizing, bana, beam ends); loom sweep and cloth cut must be added when first created. Processing loss is a waste type, not a stock place.
- With Waste tracking off, sizing, bana and beam-end wastage still goes into Waste stock; the automatic write-off comes with IV-11.
- Yarn types and jobs on the forms still come from constants, not the Lists master (PY-01 covers jobs; no step covers yarn types). Grids and the than label show the stored code. Nothing stops deactivating the last item of a list.
- Stock Value (Own) counts yarn only (PD-40); than cost and latest cost per meter are blank until the Cost Sheet (P8-54 onwards).
- Reconciliation does not yet compare stock with sizing or job-work totals (INV-R2, INV-R7).

**Money and workers**
- A party's opening balance reaches `ledger_line` only on the server; on the PC the `ledger_line_live` view derives it from the party row. Amounts read from that view are text.
- Linked App User on Employees lists only people who have signed in on this PC. It is separate from the new Linked Employee on Users, and the two can disagree (PD-95).

**Printing, packaging and documents**
- Only the Sizing Challan prints; Bora Entry has no challan print.
- The than label has only been printed to PDF, not to a label printer.
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
- The header of `FORMULAS_REFERENCE.md` still says the oracle asserts v2 examples and lacks F-36 to F-50; the oracle now has them.

## Ubuntu Actions test job, 2026-12-27
Fixed the failing test job: the processed-lot option query grouped by an outer alias, which SQLite rejected. The query now groups by the stock-movement lot key; `tests/test_ops_delivery.py` covers a client-owned processed lot with positive stock. Full pytest: 1924 passed, 101 skipped. Ruff, formatting, mypy, `validate_pack.py`, field-help, formula, loom, ERP and sync checks passed. Secret scan and CodeQL reported no findings.

## Local data per server, 2026-12-28 (not committed)

Each Supabase URL has its own local database (SYNC-33). New project `pxaylcnpmfnvkeajyaiu` checked read-only: all 114 migrations (up to 20270199) applied, one active Owner, no parties or documents; this supersedes the "not applied" lines above for that project. Open: sign-in and upload from the app, Edge Functions not checked, rebuild the installer with its `release.toml`.

## Old records after project switch, second fix, 2026-12-28 (not committed)

The first version of the per-server database still showed old records: this PC runs from `.devdata` (`STOCKFLOW_HOME`), a build without scoping had already signed in to the new project on that database, and "any one sign-in" then adopted it. Now the uploaders of the database must all be signed in for the server (key `bound_server`). Checked headless on the real `.devdata` and with the rebuilt `dist/StockFlow` on AppData: both open an empty database for `pxaylcnpmfnvkeajyaiu`. Open: sign-in and upload by a person; installer not rebuilt; migration 20270200 not applied to that project.

## Installer and uninstaller, 2026-12-29 (not committed)

`build.ps1 -EnvFile` packages the server URL and publishable key; the uninstaller keeps data unless Yes is chosen twice (`services/uninstall.py`). 20/20 install, upgrade and uninstall checks passed with a test AppId on this PC; pytest 1986 passed, 103 skipped (another session was editing during the run); no secret key in `dist`. Not production-ready: no clean Windows machine, no `.env.production`, unsigned.

## Master forms simplified, 2026-12-29 (not committed)

Master forms now have headed sections, closed "advanced" and "calculated" groups, required/optional/auto marks and a legend, and mark every missing required field at once (`ui/pages/master_layout.py`, `Form.arrange`). No service, database or formula change. The installer built earlier does not include this; manual screenshots are now out of date.

## Engineering and form layout pass, 2026-12-29 (not committed)

Two parallel workstreams: engineering (Other Sales freeze, single instance, damaged-database and restore safety,
uninstaller keeps backups, photo retry, unused Pillow removed, PD-91 analysis) and screens (sections, required marks and
closed groups on 50 document forms; no field lost or added). pytest 2020 passed, 103 skipped; ruff, format, mypy,
validate_pack 676/676. Server SQL and Edge tests not rerun. Not ready: `docs/qa/Production_Readiness_2026-12-29.md`.
Run `uv sync` before building; `dist/` is stale.

## PD-91 policy and development deployment, 2026-12-29 (not committed)

Money is no longer hidden from Manager or Accountant (temporary; PERMISSIONS_REFERENCE §7). Sales Invoice, Pay Worker,
payments, cheque and expense screens were driven with seeded data on the Windows renderer. pytest 2027 passed, 103
skipped; ruff, format, mypy, validate_pack, server SQL (local PostgreSQL 16) and docsite link check passed.
The owner confirmed `pxaylcnpmfnvkeajyaiu` (name `stockflowdev`; the CLI labels its environment "production") is the
development project. Migrations 20270200 to 20270203 applied; `admin-users` and `name-sign-in` deployed. Not yet done:
sign-in and the hosted checks in `docs/qa/Verification_Plan_Windows_and_Staging.md`, any installer test.

## Windows installer verification, 2026-12-29 (not committed)

Built and installed the program with a test AppId; upgrade, schema step, backup and restore passed. Found and fixed: crash on a damaged database when a server is configured; `--debug` logging headers. pytest 2029 passed, 103 skipped. Not ready: signed-in and offline checks of the installed program, clean PC, production project. See `docs/qa/Production_Readiness_2026-12-29.md`.

## Signed-in verification on the development project, 2026-12-29 (not committed)

Offline entry, upload, WebP, figures across three copies, roles and integrity passed. Open P1: User Name sign-in fails hosted (fix written: migration 20270204 and `name-sign-in`, not applied or deployed); synced receipts cannot be viewed. Not ready. Report: `docs/qa/Production_Readiness_2026-12-29.md`; data: `docs/qa/TEST_Data_Log_2026-12-29.md`.

## Receipt viewing and PD-91 amounts, 2026-12-29 (not committed)

Built: receipts open from any authorized PC, on demand and offline afterwards; Manager and Accountant entry amounts
(migration 20270205, not applied). Build tests 2036 passed, 103 skipped; server SQL passed. Checked with the packaged
program, not an installed one. Open: apply 20270204 and 20270205 and redeploy `name-sign-in` (owner approval); Manager
amounts stay empty after sync until then. See `docs/qa/Production_Readiness_2026-12-29.md`.

**Incident, 05:16:** the real installation's program files were overwritten with this unreleased build. Its data is unchanged (schema 56). Do not start it before deciding: it would upgrade the data to 59. See the report.

## Final verification, version 0.2.0, 2026-12-29 (not committed)

Fixed BUG-09, 10, 11, 19, SEC-11, installer, build script and restore faults. pytest 2043 passed, 103 skipped; server
SQL, ruff, mypy, validate_pack passed; install, upgrade, restore and uninstall checked with a test identity. **Not
ready:** migrations 20270204 to 20270207 and `name-sign-in` not on the server, no production project, no Linux, clean
PC or signed-in check of this build. Report: `docs/qa/Final_Verification_2026-12-29.md`.

Update: migration 20270208 applied to development and verified through the API. Still RED: no production project.

## Documentation portal, 2026-12-29 (not committed)

Guides added in `docs/manual/guides/` (site: 426 pages, 0 link problems); screen chapters corrected; client name masked
in 228 screenshots. Report and suspected defects: `docs/manual/guides/21-verification/index.md`. Fix first: Sizing Input
crashes on an Opening Stock yarn lot. Do not run `tools/gen_docs.py`: it overwrites the corrected manual.

## Client feedback, 2026-12-30 (not committed)

Built: Yarn Types come from the Lists master (they were fixed in four places); "Lot Number Required" per Yarn Type;
Send via WhatsApp with an expiring read-only link (`whatsapp_share`, PD-101, PD-102). Local migration 0060; server
migrations 20270209 and 20270210 and Edge Function `share-entry` are **not applied or deployed**. Until they are, a
new Yarn Type works on the PC but the server refuses a Bora Entry that uses it: deploy before shipping this build.
Not checked: hosted link page (SVG content type), a real WhatsApp send, a second real PC.

## Weight units and development deployment, 2026-12-30 (not committed)

Each Bora Entry line has its own Weight Unit (PD-103); typed values are kept and converted once to Pounds
(`domain/units.py`, migration 20270211). pytest 2077 passed, 103 skipped; server SQL, ruff, format, mypy passed.
Migrations 20270209 to 20270211 applied to `stockflowdev` after a dump (`~/stockflow-backups`, outside the repo) and
`share-entry` deployed; schema, grants and a rolled-back behaviour test checked there. This supersedes "not applied or
deployed" above. **Open:** signed-in sync, a committed entry, the link page on a phone, a WhatsApp send, a second PC.
Production untouched. The repo's Supabase CLI link points at **Production**: do not run `db push` from the repo.

## Minimum bag stock alerts, 2026-12-30 (not committed, not deployed)

Built: Owner-only limits per Yarn Type (setting `min_bag_stock`), alerts from the stock book (`services/min_stock.py`,
none stored), Yarn Stock > Minimum Bags, a dashboard card and a status bar warning, switch `min_bag_alerts` (PD-104).
Server migration 20270212 **not applied**; no local migration. Deploy it before shipping this build.
