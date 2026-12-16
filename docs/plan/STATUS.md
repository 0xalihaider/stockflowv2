# StockFlow Status (updated 2026-12-17)

## Current phase
**Phase 0 complete (17/17).** Next: Phase 1, Auth and roles (0/19). Overall: 18/301 done (6%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P0-17 | 2026-12-17 | CI run 49931005233 built `StockFlow-Setup-0.1.0.exe` |
| P0-15 | 2026-12-17 | CI run 49927944133 green on Windows, Linux, server-sql |
| P0-12 | 2026-12-17 | `tools/test_server_sql.sh` passed (PostgreSQL 17.12) |
| P0-10 | 2026-12-17 | `tests/test_gateway.py` including the real sign-in test |
| P0-16 | 2026-12-17 | Tarball built; unpacked app ran offscreen |

## NEXT STEP
**P1-01** Sub-menu navigation. Done when: a UI test opens each PRD sub-menu and Parties sits under Masters.

Then: **P1-02** (server permission model), **P3-11** (formulas).

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push; build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-17)
pytest 42 passed, 1 skipped without `.env`; ruff, mypy, validate_pack and server SQL passed; CI green.

## Known broken or risky
- Outbox records no author: do not share one PC's upload queue between users (P2-13, P2-14).
- `app.py` `current_role` is TEMPORARY: dev acts as Owner, others as Viewer (P1-05).
- A refused document still counts locally (P3-13).
- Pull cursor can skip a slow commit (P2-01). `PartyService.create` crashes on "1,000" (P4-02).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- No real entry has been uploaded to the development project yet (`tools/dev_sync.py`).
- CI actions warn about Node 20 deprecation; update their versions when convenient.
