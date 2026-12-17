# StockFlow Status (updated 2026-12-17)

## Current phase
**Phase 1 complete (19/19), in code and tests.** Phase 0 complete. Phase 2: 8/18. Overall: 44/301 done (15%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P2-04 | 2026-12-17 | `20261229000000_pull_parties_text.sql`; `tests/test_convergence.py`; `supabase/tests/pull_test.sql` |
| P2-03 | 2026-12-17 | `sync/pull.py`; `tests/test_pull.py` (resume, crash, local edit kept) |
| P2-02 | 2026-12-17 | `supabase_gateway.pull`; `tests/test_gateway.py` pull tests |
| P2-01 | 2026-12-17 | `20261228000000_pull_cursor.sql`; `supabase/tests/pull_cursor_check.sh` (two sessions) |
| P2-15 | 2026-12-17 | `sync/engine.py`; `tests/test_dependencies.py` |

## NEXT STEP
**P2-05** Conflict service: list refused and conflicting entries; resolve by edit-and-resend or cancel, audited.

## Development server (`stockflowdev`)
All migrations (to 20261229), `admin-users` and `name-sign-in` are applied and deployed; one Owner exists. To try the app, the owner adds `STOCKFLOW_SUPABASE_URL` and `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` to `.env` and runs `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-17)
pytest 169 passed, 1 skipped without `.env`; ruff, mypy and validate_pack passed. Server SQL, Deno tests and the Linux package were last run at the end of Phase 1 (no server or packaging change since).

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
