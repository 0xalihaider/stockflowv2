# StockFlow Status (updated 2026-12-17)

## Current phase
**Phase 1 complete (19/19), in code and tests.** Phase 0 complete. Phase 2: 3/18. Overall: 39/301 done (13%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P2-14 | 2026-12-17 | `tests/test_upload_author.py` (waits for its author) |
| P2-13 | 2026-12-17 | `tests/test_outbox_author.py` (upgrade, author, depends-on) |
| P1-18 | 2026-12-17 | `tests/test_users_page.py` (add, link, reset, offline) |
| P1-17 | 2026-12-17 | `tests/test_sign_in_ui.py` offline restart and save |
| P1-16 | 2026-12-17 | `tests/test_offline_login.py` |

## NEXT STEP
**P2-15** Hold documents that depend on a refused or waiting document. Done when: a return against a refused sale is not sent until the sale is resolved.

## Development server (`stockflowdev`)
All migrations (to 20261227), `admin-users` and `name-sign-in` are applied and deployed; one Owner exists. To try the app, the owner adds `STOCKFLOW_SUPABASE_URL` and `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` to `.env` and runs `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-17)
pytest 152 passed, 1 skipped without `.env`; ruff, mypy and validate_pack passed. Server SQL, Deno tests and the Linux package were last run at the end of Phase 1 (no server or packaging change since).

## Known broken or risky
- Shared PC: another person's queued entries wait until that person signs in; entries with no recorded author wait until the Owner can approve them (P2-16). Not tried against a real server.
- On the real server only email sign-in, the Owner's profile and one RPC are checked. Password change, User Name sign-in, adding users and syncing from the app are not.
- A wrong password offline is not rate limited beyond the slow hash; offline sign-ins are not in the server audit log.
- Permission changes reach an open screen at the next sign-in (deactivation signs the user out at the next sync).
- Users page has no Linked Employee field until the Employees master exists (Phase 4).
- A refused document still counts locally (P3-13).
- Pull cursor can skip a slow commit (P2-01). `PartyService.create` crashes on "1,000" (P4-02).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
