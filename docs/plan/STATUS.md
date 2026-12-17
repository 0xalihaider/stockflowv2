# StockFlow Status (updated 2026-12-17)

## Current phase
**Phases 0, 1 and 2 complete in code and tests** (17/17, 19/19, 18/18). Overall: 54/301 done (18%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P2-10 | 2026-12-17 | `ui/attach_photo.py`; `tests/test_attach_photo.py` |
| P2-09 | 2026-12-17 | `sync/uploads.py`, `supabase_gateway.upload`, local migration 0008; `tests/test_uploads.py` |
| P2-08 | 2026-12-17 | `20270101000000_attachments.sql`; `supabase/tests/attachment_test.sql` |
| P2-07 | 2026-12-17 | `infrastructure/images.py`; `tests/test_images.py` |
| P2-11 | 2026-12-17 | `tests/test_fault_kill.py` |

## NEXT STEP
**P3-01** Settings storage and service.

## Development server (`stockflowdev`)
All migrations (to 20270101), `admin-users` and `name-sign-in` are applied and deployed; one Owner exists. To try the app, the owner adds `STOCKFLOW_SUPABASE_URL` and `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` to `.env` and runs `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-17)
pytest 218 passed, 1 skipped without `.env`; ruff, mypy, validate_pack and server SQL (PostgreSQL 17) passed; staging sign-in test passed; Linux package built and started. Deno tests last run at the end of Phase 1.

## Known broken or risky
- Shared PC: another person's queued entries wait until that person signs in; entries of a deactivated or unknown author wait for the Owner to approve or cancel.
- On the real server only email sign-in, the Owner's profile, one RPC and an empty download are checked. Uploading entries and photos, approvals, deactivation, password change, User Name sign-in and adding users are not.
- The Parties screen cannot edit a saved party (P4-04), so a refused one can only be sent again unchanged or cancelled.
- No screen has a Photo field yet; the shared control is ready for them.
- A wrong password offline is not rate limited beyond the slow hash; offline sign-ins are not in the server audit log.
- Permission changes reach an open screen at the next sign-in (deactivation signs the user out at the next sync).
- Users page has no Linked Employee field until the Employees master exists (Phase 4).
- A refused document still counts locally (P3-13).
- `PartyService.create` crashes on "1,000" (P4-02).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
