# StockFlow Status (updated 2026-12-17)

## Current phase
**Phase 1 complete (19/19), in code and tests.** Phase 0 complete. Phase 2: 2/18. Overall: 38/301 done (13%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P2-13 | 2026-12-17 | `tests/test_outbox_author.py` (upgrade, author, depends-on) |
| P1-18 | 2026-12-17 | `tests/test_users_page.py` (add, link, reset, offline) |
| P1-17 | 2026-12-17 | `tests/test_sign_in_ui.py` offline restart and save |
| P1-16 | 2026-12-17 | `tests/test_offline_login.py` |
| P1-15 | 2026-12-17 | `supabase/functions/name-sign-in/` Deno tests |

## NEXT STEP
**P2-14** Upload each entry only under its author's session. Done when: a Manager's queued entry is never sent with the Owner's session; it waits instead. Rows with no recorded author must wait too.

## Waiting for the owner
The development Supabase project still has only the first migration. To try sign-in against it:
1. `supabase db push` (migrations 20261218 to 20261227).
2. `supabase functions deploy admin-users --no-verify-jwt` and the same for `name-sign-in`.
3. Create the first sign-in in the dashboard and add its `public.app_user` row with role `owner` (`supabase/README.md`).

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-17)
pytest 146 passed, 1 skipped without `.env`; ruff, mypy and validate_pack passed. Server SQL, Deno tests and the Linux package were last run at the end of Phase 1 (no server or packaging change since).

## Known broken or risky
- **Do not share one PC between users yet:** queued entries upload under whoever is signed in (P2-14).
- Nothing in Phase 1 has run against a real Supabase project (sign-in, password change, both Edge Functions).
- A wrong password offline is not rate limited beyond the slow hash; offline sign-ins are not in the server audit log.
- Permission changes reach an open screen at the next sign-in (deactivation signs the user out at the next sync).
- Users page has no Linked Employee field until the Employees master exists (Phase 4).
- A refused document still counts locally (P3-13).
- Pull cursor can skip a slow commit (P2-01). `PartyService.create` crashes on "1,000" (P4-02).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
