# StockFlow Status (updated 2026-12-17)

## Current phase
**Phase 1 complete (19/19), in code and tests.** Phase 0 complete. Phase 2: 12/18. Overall: 48/301 done (16%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P2-16 | 2026-12-17 | `sf_approve_entry`, `sf_record_resolution` (20261231), local migration 0007; `supabase/tests/approval_test.sql`, `tests/test_approval.py` |
| P2-17 | 2026-12-17 | `sf_inactive_users` (20261230), `services/auth_service.py`; `tests/test_deactivated_elsewhere.py` |
| P2-06 | 2026-12-17 | `ui/pages/conflicts.py`, local migration 0005; `tests/test_conflicts_screen.py` |
| P2-05 | 2026-12-17 | `services/conflict_service.py`, local migration 0004; `tests/test_conflicts.py` |
| P2-04 | 2026-12-17 | `20261229000000_pull_parties_text.sql`; `tests/test_convergence.py`; `supabase/tests/pull_test.sql` |

## NEXT STEP
**P2-18** Two-PC clash tests through the server.

## Development server (`stockflowdev`)
All migrations (to 20261229), `admin-users` and `name-sign-in` are applied and deployed; one Owner exists. To try the app, the owner adds `STOCKFLOW_SUPABASE_URL` and `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` to `.env` and runs `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-17)
pytest 189 passed, 1 skipped without `.env`; ruff, mypy and validate_pack passed. Server SQL, Deno tests and the Linux package were last run at the end of Phase 1 (no server or packaging change since).

## Known broken or risky
- Shared PC: another person's queued entries wait until that person signs in; entries with no recorded author wait until the Owner can approve them (P2-16). Not tried against a real server.
- On the real server only email sign-in, the Owner's profile and one RPC are checked. Password change, User Name sign-in, adding users and syncing from the app are not.
- A wrong password offline is not rate limited beyond the slow hash; offline sign-ins are not in the server audit log.
- Permission changes reach an open screen at the next sign-in (deactivation signs the user out at the next sync).
- Users page has no Linked Employee field until the Employees master exists (Phase 4).
- A refused document still counts locally (P3-13).
- `PartyService.create` crashes on "1,000" (P4-02).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
