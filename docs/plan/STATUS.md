# StockFlow Status (updated 2026-12-17)

## Current phase
Phase 0, Foundation: 10/17 done. Overall: 11/301 done (4%). No step is BLOCKED.

## In progress (no half-edited files; each lacks proof)
| Step | Half-done | Files | Remains |
| --- | --- | --- | --- |
| P0-09 | Sync worker written | `src/stockflow/sync/worker.py`, `app.py` | A thread start/sync/stop test |
| P0-10 | Gateway written | `infrastructure/supabase_gateway.py` | Error-mapping tests; staging project |
| P0-12 | Server SQL written | `supabase/migrations/`, `supabase/tests/` | Run on PostgreSQL |
| P0-15 | Git repo, plan files committed (44d9e0e) | `.gitignore` | Commit the code; remote; green CI |
| P0-16 | Linux script written | `packaging/linux/build.sh` | Build and start the app |
| P0-17 | Installer script written | `packaging/windows/` | Build on Windows or CI (after P0-15) |

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P2-12 | 2026-12-17 | `tests/test_offline_sync.py::test_lost_reply_of_a_rejection_is_not_marked_synced` |
| P0-14 | 2026-12-17 | `formula_oracle.py` and `tools/validate_pack.py` passed |
| P0-13 | 2026-12-17 | ruff check, ruff format, mypy clean |
| P0-11 | 2026-12-17 | `tests/test_ui_smoke.py::test_parties_page_saves_and_lists` |
| P0-08 | 2026-12-17 | `tests/test_offline_sync.py` |

## NEXT STEP
**P0-09** Sync worker test. Done when: a test starts the worker thread, syncs one row with a fake gateway, emits status and shuts down cleanly.

Then: **P0-06** (test the backup before a local migration), **P1-01** (sub-menu navigation).

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

Waiting on the owner: PostgreSQL for P0-12 (P1-02 onwards server work depends on it), a git remote for P0-15, a Supabase staging project for P0-10.

## Last check results (2026-12-17)
pytest 28 passed; ruff check and format clean; mypy clean; validate_pack 577/577; supabase tests **not run** (no PostgreSQL on this PC).

## Known broken or risky
- Outbox records no author: do not share one PC's upload queue between users (P2-13, P2-14).
- `app.py` `current_role` is TEMPORARY: dev acts as Owner, others as Viewer (P1-05).
- A refused document still counts locally (P3-13).
- Pull cursor can skip a slow commit (P2-01). `PartyService.create` crashes on "1,000" (P4-02).
- Supabase gateway and server SQL are unproven; installers never built.
- Code is not committed yet, and there is no remote: losing this PC loses everything.
