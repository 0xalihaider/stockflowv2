# StockFlow Status (updated 2026-12-17)

## Current phase
Phase 0, Foundation: 13/17 done. Overall: 14/301 done (5%). No step is BLOCKED.

## In progress (no half-edited files; each waits for something outside the code)
| Step | Half-done | Files | Remains |
| --- | --- | --- | --- |
| P0-12 | Server SQL and test script written | `supabase/`, `tools/test_server_sql.sh` | Install PostgreSQL, run the script |
| P0-10 | Gateway tested with a fake client | `infrastructure/supabase_gateway.py`, `tests/test_gateway.py` | Supabase staging project |
| P0-15 | Project committed locally | git | A remote and green CI (owner chose local for now) |
| P0-17 | Installer script written | `packaging/windows/` | Build on Windows or CI (after P0-15) |

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P0-16 | 2026-12-17 | Tarball built; unpacked app ran offscreen |
| P0-06 | 2026-12-17 | `tests/test_database.py::test_upgrade_backs_up_populated_database_and_backup_restores` |
| P0-09 | 2026-12-17 | `tests/test_sync_worker.py` |
| P2-12 | 2026-12-17 | `tests/test_offline_sync.py::test_lost_reply_of_a_rejection_is_not_marked_synced` |
| P0-14 | 2026-12-17 | `formula_oracle.py` and `tools/validate_pack.py` passed |

## NEXT STEP
**P0-12** if PostgreSQL is installed (`tools/test_server_sql.sh`). Done when: `RPC checks passed` and `RLS checks passed` are printed.
Otherwise **P1-01** Sub-menu navigation. Done when: a UI test opens each PRD sub-menu and Parties sits under Masters.

Then: **P3-11** (formulas), **P2-07** (image pipeline).

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

Waiting on the owner: `sudo apt install -y postgresql` (P0-12), a git remote (P0-15), a Supabase staging project (P0-10).

## Last check results (2026-12-17)
pytest 42 passed, 1 skipped (staging); ruff check and format clean; mypy clean; validate_pack passed; supabase tests **not run** (no PostgreSQL).

## Known broken or risky
- Outbox records no author: do not share one PC's upload queue between users (P2-13, P2-14).
- `app.py` `current_role` is TEMPORARY: dev acts as Owner, others as Viewer (P1-05).
- A refused document still counts locally (P3-13).
- Pull cursor can skip a slow commit (P2-01). `PartyService.create` crashes on "1,000" (P4-02).
- Server SQL and a real Supabase connection are unproven; Windows installer never built.
- No remote: losing this PC loses everything.
