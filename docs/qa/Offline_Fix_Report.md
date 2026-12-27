# Offline fixes and readiness

Date: 28-12-2026. Nothing committed, pushed or deployed in this audit.

## Fixes

| Bug | Change | Files | Tests | Before → after |
|---|---|---|---|---|
| SYNC-01 | `PGRST000`-`003` are retried | `infrastructure/supabase_gateway.py` | 4 in `tests/test_sync_server_differences.py` | rejected → queued and uploaded |
| SYNC-02/03 (flag only) | A download that does not match the PC's books says so instead of "Synced" | `services/book_sync.py`, `sync/worker.py` | 3 in the same file | silent → "This PC's books differ from the server in N line(s)..." |

The flag changes no book line. It gave no false alarm in the 274-entry runs, online and offline.

**Checks:** pytest 1913 passed, 5 failed (the same 5 as before), 102 skipped, 1 hanging test deselected; ruff, format,
mypy clean. Server SQL was not changed.

## Needs you

1. `npx supabase login` to inspect the live development schema.
2. Approval for the SYNC-02/03 correction design (it changes how local books count lines).
3. Permission to create test entries in the development project (they cannot be deleted afterwards).
4. Close the open app and run the new installer to get the two fixes.
5. In the installed app: sign in, close, start again with the network off, sign in, save one entry, reconnect.

## Readiness

1. **Genuinely offline?** Yes, for daily entries on a PC that has signed in online before.
2. **Works offline:** saving, editing, cancelling and reading entries and masters.
3. **Does not:** first sign-in, user administration, password change, server audit and check, receiving others' work.
4. **Where:** `%LOCALAPPDATA%\StockFlow\stockflow.sqlite3`.
5. **Survives restart?** Yes, including a killed process.
6. **Lost in sync?** No path found. Unsent work has only one copy, on that disk.
7. **Duplicates?** Not from retries. Two people can still type the same paper twice (BUG-01).
8. **Inconsistent?** Yes, on a second PC (SYNC-02, SYNC-03).
9. **Conflicts:** stale edits are refused and listed for the Owner; nothing is merged or overwritten.
10. **Stock or money wrong?** Server: none found from sync. A PC: yes, as in 8.
11. **All protected?** Retry and duplicate protection yes; recalculation differences no.
12. **Fixed:** SYNC-01; the flag for SYNC-02/03.
13. **Open:** SYNC-02 to SYNC-09, REL-01, and BUG-01 to 03 and BUG-12 from `Software_Bug_Register.md`.
14. **Client demonstration?** Yes, on one PC, including offline entry and later sync, after one rehearsal of real
    upload on the development project. Do not demonstrate two PCs changing the same stock or money.
15. **Production?** **No**, not with more than one PC, until SYNC-02/03 are fixed and real upload, photos, roles and
    two real PCs are tested.

## Second pass, 28-12-2026 (supersedes "Needs you" 1 to 4 and readiness 8, 10, 12, 13, 15 above)

Fixed: SYNC-02, 03, 05, 06; BUG-01 (warning), 02 (warning), 03 (client opening waste refused), 04 (processed lot
names only; Sales and Gatepass lines remain), 06, 07, 08, 14 (app only), 15, 18 (test skipped on offscreen Windows).
One stale test updated: a beam goes on a loom only after it leaves Repair (PRD Part 6 §2.6).

Still open: BUG-05, 09, 10, 11, 12, 16, 17 (set executable bits when committing), 19, 20, 21, 22; SYNC-04, 07, 08,
09. Migrations 20270193 to 20270195 are not applied to the development project.

Saved data is not reviewed for duplicate supplier invoices or client opening waste already entered.

**Production:** not yet. Still untested: two real PCs, non-Owner roles, upload of most entry types to the real
project, a real network cut in the installed app.
