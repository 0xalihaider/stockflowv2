# Sync bug register

Date: 28-12-2026. Severity: P1 high, P2 medium, P3 low. All reproduced in the rig (`Offline_Test_Coverage_Matrix.md`)
unless marked.

| ID | Title | Severity | Status |
|---|---|---|---|
| SYNC-01 | Server database unavailable marks entries rejected | P2 | **Fixed** |
| SYNC-02 | Second PC keeps its own stock figure when the server calculated another | P1 | **Fixed** (see end of file) |
| SYNC-03 | Second PC keeps book lines the server never made | P1 | **Fixed**, all roles (needs migration 20270200) |
| SYNC-04 | A server internal error parks the entry as rejected | P2 | **Fixed** |
| SYNC-05 | A server missing a function parks every entry as rejected | P2 | **Fixed** |
| SYNC-06 | Duplicate-number refusal shows database wording | P3 | **Fixed** |
| SYNC-07 | One failing download stops all later downloads | P2 | **Fixed** |
| SYNC-08 | Entry waiting on a refused one stays "Not yet synced" and is not listed | P2 | **Fixed** |
| SYNC-09 | Offline, "not downloaded yet" looks the same as "does not exist" | P3 | **Fixed** |
| REL-01 | `build.ps1` cannot produce an installer | P2 | Open |

## SYNC-01 Database unavailable treated as a refusal (fixed)

- **Module:** sync, all entries. **Steps:** upload while the server answers `PGRST000`, `001`, `002` (503) or `003` (504).
- **Expected:** retried (SYNC-07). **Actual:** `rejected`; the Owner had to resend each one.
- **Root cause:** those codes were not in the transient list of `infrastructure/supabase_gateway.py`.
- **Impact:** local: entry left out of balances. Supabase: never received.
- **Fix:** four codes added. **Test:** `tests/test_sync_server_differences.py`; rig: queued, then uploaded.

## SYNC-02 Stock differs after the server recalculates

- **Module:** Inventory (and any entry the server works out again from its own balances).
- **Steps:** lot holds 500 lbs. PC A and PC B go offline. A counts 100, B counts 80. A syncs, then B.
- **Expected:** every PC shows 80. **Actual:** server and A show 80; **B shows -320** and said "Synced".
- **Root cause:** the upload sends the count, the server computes its own difference (-20). B keeps its line (-420,
  same id, books are append-only) and also downloads A's (-400). `services/book_sync.py` skipped the server's line.
- **Impact:** wrong stock on one PC for good; Supabase is right. Risk: sales or issues decided on a wrong balance.
- **Done:** the download now compares figures and the status bar says the PC's books differ. Nothing is rewritten.
- **Recommended fix (needs your approval, touches the books):** when an accepted entry's server lines differ, record
  the local lines as superseded and count the server's instead (new table and view change, both kept in history).
  Or: the server refuses a count whose "system" figure is not the one the user saw. That is a business choice.
- **Tests:** `test_a_line_the_server_worked_out_differently_is_reported_and_left_alone`; rig case.

## SYNC-03 Lines that exist only on one PC

- **Steps:** supplier advance Rs 100,000. Offline, A and B each save a purchase from that supplier. Sync both.
- **Expected:** Rs 100,000 allocated everywhere. **Actual:** server and A 100,000; **B 200,000**.
- **Root cause:** the server correctly allocates nothing for B's bill; B's local allocation is never removed.
- **Impact:** B shows a bill paid that is not. Possible wrong payment to a supplier.
- **Done:** after a complete download, lines of accepted entries the server never sent are flagged, for the Owner
  only (other roles are not sent every line, PD-91).
- **Fix:** same as SYNC-02.
- **Limits of the flag:** a Manager's PC is not warned about missing lines; divergence that happened before this
  version is found only if the lines were never downloaded, not by figures.

## SYNC-04, SYNC-05 Other server errors

- `XX000` (internal error) and `PGRST202` (function not found, for example a migration not applied) give `rejected`.
  Nothing is lost, but each entry needs **Sync conflicts → resend**.
- Not changed: retrying them would block the whole queue behind one entry. Recommended: retry a few times, then park;
  for `PGRST202` stop the run and say the server is out of date.

## SYNC-06 Duplicate number message

The server function returns `duplicate key value violates unique constraint "document_number_idx"` as a refusal, so
the friendly text in the gateway is never reached. Fix: translate the refusal reason as well.

## SYNC-07 Download chain

With `sf_pull_parties` failing, a new PC downloaded no documents or stock. The message is "Could not download
changes". Cursors are kept, so nothing is lost. Order matters (masters before documents), so changing it needs care.

## SYNC-08 Waiting on a refused entry

A new supplier is refused; the purchase from that supplier stays "Not yet synced", its stock is left out of local
balances, and **Sync conflicts** lists only the supplier. Resolving the supplier releases it (source; not run).
Recommended: list waiting entries under their parent.

## SYNC-09, REL-01

- Offline, a record another PC created is simply absent from drop-downs. Nothing is treated as deleted (downloads
  never delete). Recommended: show "as of <last sync>" where a list is empty.
- `packaging/windows/build.ps1` runs `pytest` first; 5 tests fail and 1 hangs. Steps were run by hand instead.

## Update, 28-12-2026 (second pass)

| ID | Now |
|---|---|
| SYNC-02 | **Fixed.** A line the server holds with other figures is kept, marked in `superseded_line` (local migration 0056) and no longer counted; the server's line is counted. Rig: second PC 80 lbs, same as the server. |
| SYNC-03 | **Fixed for the Owner's PC.** Lines the server never made stop counting. Rig: Rs 100,000 on both PCs. A Manager's PC is not corrected for missing lines (PD-91). |
| SYNC-05 | **Fixed.** `PGRST202` keeps the entry queued. |
| SYNC-06 | **Fixed.** The duplicate-number refusal is shown in plain words. |
| REL-01 | Cause (failing tests) addressed; `build.ps1` itself was not run. |
| SYNC-04, 07, 08, 09 | Open. |

## Real development project (runtime)

Uploaded with the app's own services: Bora Entry, cancel, supplier create and edit, Bora with photo (downloaded back,
same hash). A second empty PC downloaded matching counts. Offline sign-in worked; a wrong password was refused.
Test records left there, all `ZZ-AUDIT`: one supplier and two cancelled Bora entries.

## 2026-12-28, Phase 4

- SYNC-04: a PostgreSQL internal error (class XX) keeps the entry queued, lets later unrelated entries go, and parks it
  in Sync conflicts after 5 tries. Tested with a fake server only.
- SYNC-07: each download stream runs on its own; a failing one is named and keeps its cursor, and "last synced" is not
  updated. Tested with a fake server only.
- SYNC-08: Sync conflicts lists entries waiting behind a listed one, under it, with no action on them; the count is
  unchanged. Tested on the service and the screen offscreen; not checked by eye or against Supabase.
- SYNC-09: empty lists, empty searches, record pickers and "not found" say the copy is only what is on this PC and when
  it was last fully downloaded. Reproduced by 5 failing tests first. Not checked by eye.
- Found in the SYNC-03 change: against a server without 20270200 a non-Owner PC reported "Server not reachable" and
  skipped photo uploads. Fixed and tested with a fake gateway.
