# StockFlow master implementation roadmap

Started 2026-12-28. Resume here: verify the last COMPLETED task, then take the next one. Nothing is committed, pushed
or deployed without the owner's approval. Step-level history stays in `docs/plan/ROADMAP.md`.

Statuses: NOT STARTED, INVESTIGATING, IN PROGRESS, BLOCKED - APPROVAL REQUIRED, COMPLETED AND VERIFIED.

## Phase 1: existing bugs
| Task | Status |
| --- | --- |
| P1.1 SYNC-02/03 offline divergence | COMPLETED AND VERIFIED (locally; needs migration 20270200 on the server) |
| P1.2 PD-91 financial visibility | BLOCKED - APPROVAL REQUIRED (warning added) |
| P1.3 BUG-16 free looms by entry date | COMPLETED AND VERIFIED |
| P1.4 BUG-19 stock views and Payables off the UI thread | INVESTIGATING (moved to Phase 9 data test) |
| P1.5 BUG-20 two Opening Stock tabs numbered 3 | COMPLETED AND VERIFIED |
| P1.6 BUG-21 help import overwrites newer edits | COMPLETED AND VERIFIED |
| P1.7 BUG-09, 10, 11 decisions | BLOCKED - APPROVAL REQUIRED |
| P1.8 Re-verify BUG-04, 05, 12 | COMPLETED AND VERIFIED |

Phase 2 (database): COMPLETED AND VERIFIED. Phase 14 (Supabase readiness): IN PROGRESS. Phase 3 (online multi-user): COMPLETED AND VERIFIED on a local PostgreSQL. Phase 4 (offline-first): IN PROGRESS. Phase 5 (security): IN PROGRESS. Others: NOT STARTED.

## Task records

### P1.1 SYNC-02/03
- Finding: SYNC-02, and SYNC-03 for the Owner, were already fixed (local migration 0056). The QA report of 28 Dec
  listed them as open from the stale index of `Sync_Bug_Register.md`; that was wrong.
- Root cause of what remained: a Manager's or Accountant's PC is not sent every book line (PD-91), so a line the server
  never made could not be told from a hidden one, and kept counting.
- Implementation: server `sf_lines_held(ids)` answers which line ids exist (ids only, active users only). The PC asks
  about its own uploaded, unconfirmed lines; a line the server lacks is set aside in `superseded_line`, never deleted.
  A server without the function changes nothing.
- Files: `supabase/migrations/20270200000000_lines_held.sql`, `supabase/tests/zz_lines_held_test.sql`,
  `services/book_sync.py`, `sync/worker.py`, `tests/test_sync_server_differences.py`.
- Tests: full pytest 1972 passed, 103 skipped; server SQL passed; ruff, format, mypy clean.
- Remaining risks: not run against real Supabase. On a non-Owner PC a line the server holds with OTHER figures that
  this role is not sent keeps the local figure (part of PD-91).

### P1.2 PD-91 (client decision)
- Root cause: when a rule of the Owner hides an amount, the server also holds back the bill, ledger and cash lines
  carrying it, so that role's balances and totals are partial. The PRD does not say which should win.
- Done without deciding it: Payables, Receivables, ledger, cash book and payment screens say the figures are not
  complete (`field_service.books_warning`, `ui/pages/payables.py`, `finance.py`, `operations.py`). Test in
  `tests/test_field_enforcement.py`.
- Proposal to decide:
  - A. Keep as now (secrecy wins; balances partial, now labelled). No further work.
  - B. Send every line to roles that may view the books (balances exact; the hidden figure can be worked out from
    them). Server pull functions change.
  - C. Server sends that role party balances only, no lines (balances exact online; new pull, local table and screens;
    offline balances age). Recommended if the client wants both.
- Remaining risk: dashboard cards and reports built from the books carry no warning yet.

### P1.3 BUG-16
- Root cause: the loom picker judged Repair by today's state, the save by the entry date.
- Implementation: the picker uses the entry date and refills when the date changes.
- Files: `services/ops/queries.py`, `ui/pages/document_page.py`, `tests/test_loom_status.py`.
- Tests: in the full run below. Remaining risk: a loom occupied by a beam is still judged by today.

### P1.5 BUG-20
- Root cause: PRD Part 8 §4.9 has seven steps; grey and processed cloth are both step 3 but looked like a typo.
- Implementation: tabs read 3a and 3b. Step numbers unchanged. File: `ui/pages/operations.py`.
- Tests: `test_iv18_seven_steps_and_nothing_for_others`, full run. Remaining risk: none.

### P1.6 BUG-21
- Root cause: import had no way to know which texts the sheet was made from.
- Implementation: the export has a "Text stamp" column; a row whose stamp is no longer current is kept and named.
- Files: `services/field_help_service.py`, `ui/pages/field_help.py`, `tests/test_field_help.py`.
- Tests: full pytest 1976 passed, 103 skipped. Remaining risk: a sheet without the column imports as before.

### P1.4 BUG-19
- Measured with 2000 purchases: Stock Summary 0.04 s, Yarn Stock 0.07 s, Payables 0.10 s, Movement History page 0.02 s.
  No freeze to fix at this size. Payables reads two queries per bill, so about 1 s at 20,000 open bills.
- Next: measure with realistic volumes in Phase 9 before changing threading.

### P1.7 Decisions needed
| Bug | Now | Proposed (recommended) |
| --- | --- | --- |
| BUG-09 opening yarn | Balance 200, every movement column 0 | Add an "Opening" column; other columns unchanged |
| BUG-10 than status | Sent, split and fent thans show "Adjusted out" | Show "Sent for processing", "Split", "Marked fent" |
| BUG-11 sold waste in Where-Is | Listed beside cloth with no quality | Leave waste out of the cloth view |

None changes a book line or a figure.

### P1.8 BUG-04, 05, 12
- `tests/test_open_bug_fixes.py` (BUG-04, 05) and `supabase/tests/zz_name_sign_in_limiter_test.sql` (BUG-12) passed.
- BUG-12 is not live until 20270199 is applied and `name-sign-in` is deployed.

## Phase 2: database (completed and verified)
Checked on a throwaway PostgreSQL built from all migrations: every public table has RLS; no direct insert, update or
delete policy (writes go through functions); every security definer function fixes `search_path`; anon may run only
`sf_record_failed_login`; every table has a primary key; the one storage bucket is private, 5 MB, WebP and PDF.
Local database: the four books, bills and gatepasses refuse update, delete and replace by trigger. The audit log had no
such guard; local migration 0059 now refuses delete and replace (update stays, so hidden values can be scrubbed).
Book tables have no foreign keys on the PC, so a downloaded line may arrive before its master.
Audit history: every business write found by a code scan records audit; the rest are sync and cache internals.
PD-98: the warning on a repeated supplier invoice already existed (BUG-01); it now has a test.
Checks: pytest 1978 passed, 103 skipped; ruff, format, mypy clean.

Left:
- 12 foreign keys have no index of their own (parties on document, cash, gatepass and stock lines among them). No
  measured need; revisit with Phase 9 volumes.
- Validation was not reviewed column by column; it rests on the service checks, the server functions and their tests.

## Phase 3: online multi-user (completed and verified, local PostgreSQL only)
- Inspected: every server function that writes a book takes one posting lock; each upload claims its `client_doc_id`
  first; an edit must name the version it read, else the answer is `conflict`. No last write wins.
- Added `supabase/tests/posting_concurrency_check.sh` (two real connections): one upload sent twice posts once; two
  edits of one version give applied and conflict; two PCs using one lot number give one entry. Passed.
- Not tested: two PCs against a real Supabase project.
- Limit: the single posting lock queues all postings. Not timed with many users (Phase 9).

## Phase 4: offline-first (in progress)
- SYNC-04 and SYNC-07 fixed (see Sync_Bug_Register.md). pytest 1980 passed, 103 skipped; ruff, mypy clean.
- SYNC-08 fixed: held entries are listed under the one they wait for. pytest 1986 passed, 103 skipped (tree also held
  another session's unfinished work).
- SYNC-09 fixed. pytest 1992 passed, 103 skipped. Real Supabase: none of SYNC-04, 07, 08, 09 tested there.

## Phase 5: security (local fixes made; real-project checks not done)
Security_Audit_2026-12-29.md: SEC-01, 02, 05, 07 fixed locally (migrations 0201, 0202, not applied). Uninstaller and
encryption reviews are beside it. pytest 1994 passed, 103 skipped; server SQL and 14 Edge tests passed.

## Phase 14 (in progress)
`DEPLOYMENT_CHECKLIST_migrations.md` written. Not done: upgrade over a copy of real data.

## Needs the owner
| Item | What |
| --- | --- |
| PD-91 | Choose A, B or C above |
| BUG-09, 10, 11 | Accept or change the proposals in P1.7 |
| Server migrations 20270193 to 20270200 (`DEPLOYMENT_CHECKLIST_migrations.md`) | Approval to apply to the development project |
| `name-sign-in` function | Approval to deploy, after 20270199 |
