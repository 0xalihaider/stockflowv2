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
