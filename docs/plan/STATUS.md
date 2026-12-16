# StockFlow Status (updated 2026-12-17)

## Current phase
Phase 0, Foundation: 15/17 done, **not complete**. Overall: 16/301 done (5%). No step is BLOCKED.

## In progress (no half-edited files)
| Step | Half-done | Files | Remains |
| --- | --- | --- | --- |
| P0-15 | Project committed locally | git | A remote and green CI (owner chose local for now) |
| P0-17 | Installer script written | `packaging/windows/` | Build on Windows or CI |

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P0-12 | 2026-12-17 | `tools/test_server_sql.sh`: RPC and RLS checks passed (PostgreSQL 17.12) |
| P0-10 | 2026-12-17 | `tests/test_gateway.py` including the real sign-in test |
| P0-16 | 2026-12-17 | Tarball built; unpacked app ran offscreen |
| P0-06 | 2026-12-17 | `tests/test_database.py::test_upgrade_backs_up_populated_database_and_backup_restores` |
| P0-09 | 2026-12-17 | `tests/test_sync_worker.py` |

## NEXT STEP
P0-15 and P0-17 wait for the owner, so: **P1-01** Sub-menu navigation. Done when: a UI test opens each PRD sub-menu and Parties sits under Masters.

Then: **P1-02** (server permission model), **P3-11** (formulas).

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

Waiting on the owner: a GitHub remote (P0-15, P0-17).

## Last check results (2026-12-17)
pytest 42 passed, 1 skipped without `.env` (the skipped staging test passes with it); ruff and mypy clean; validate_pack passed; server SQL passed.

## Known broken or risky
- Outbox records no author: do not share one PC's upload queue between users (P2-13, P2-14).
- `app.py` `current_role` is TEMPORARY: dev acts as Owner, others as Viewer (P1-05).
- A refused document still counts locally (P3-13).
- Pull cursor can skip a slow commit (P2-01). `PartyService.create` crashes on "1,000" (P4-02).
- No upload of a real entry to the development project yet (`tools/dev_sync.py` untried there).
- Windows installer never built. No remote: losing this PC loses everything.
