# Local security audit, 29 December 2026

Read-only: source, Edge Functions, migrations loaded into a throwaway PostgreSQL, the existing `dist/` build and git
history. **No Supabase project was contacted. Nothing here verifies the security of a real project.**

No critical or high finding in what was inspected.

## Findings

| ID | Severity | Finding | Evidence | Proposed fix (not made) |
| --- | --- | --- | --- | --- |
| SEC-01 | Medium | A temporary password is forced to change only by the app. The server lets that user do everything through the API | Only 4 functions mention `must_change_password`; `private.current_app_role()` ignores it | New migration: refuse other calls while it is set, keeping `sf_my_profile` and `sf_password_changed` open |
| SEC-02 | Medium | The 5-try limit of `name-sign-in` reads the count, then records: parallel requests can all pass it | From code (`handler.ts`), not reproduced | Record the attempt and count in one locked function |
| SEC-03 | Medium | The PC database is not encrypted and holds pay rates and books (known, EQ-07) | STATUS.md | Owner decision |
| SEC-04 | Low | Anyone who knows a User Name can lock name sign-in for 15 minutes (email sign-in still works) | From code | Accept, or limit by name and address |
| SEC-05 | Low | Offline sign-in has no attempt limit beyond scrypt; needs the PC (known) | `offline_login.py` | Delay after failures |
| SEC-06 | Low | The app accepts any non-empty new password; strength rests on the project's setting | `auth_service.change_password` | Set the project minimum and verify |
| SEC-07 | Low | A signed-in account with no StockFlow user, or a deactivated one, can read the four role and permission tables | Behaviour test on the throwaway database | Restrict those policies to active users |
| SEC-08 | Low | Deactivation does not revoke the Auth session; data access is still refused | Same test: no business rows | Ban the Auth user on deactivation |
| SEC-09 | Low | Pillow 13.0.0, CVE-2026-137940 (`ImageMath`, not used here); no fixed version resolved on 28 Dec | pip-audit, 28 Dec, not rerun | Update when released |
| SEC-10 | Low | The installer and program are unsigned (known) | STATUS.md | Code-signing certificate |

## Checked and in order (local)

- Stranger, deactivated user: no business, money or pay rows. Viewer: none of the money or pay tables tested.
- `document` has no direct read grant; signed-in users hold `SELECT` grants only, so writes go through functions.
- Anonymous callers can run only `sf_record_failed_login`. Storage: private bucket, path pattern and permission check,
  no update or delete policy.
- Edge Functions: the service key is read from the function's environment; `admin-users` checks Owner with the caller's
  token; an unknown name and a wrong password answer alike.
- Keys: none found in 1,225 tracked and untracked files, git history, `build/`, `dist/` or `packaging/`. The packaged
  `release.toml` has only environment, URL and publishable key. `.env*` files were not opened. Compressed Python inside
  the program cannot be read by this scan; its sources were scanned instead.
- `STOCKFLOW_DEV_ROLE` is ignored by the built program. Excel export writes typed text as text, never as a formula.
- The app refuses a secret or service-role key.

## Not audited

`services/uninstall.py` and the installer scripts (another session's unfinished work; the uninstaller deletes data and
needs its own review), each posting function's business checks, payment authorization functions one by one.

## Needs a Supabase test project

With separate Owner, Manager, Accountant and Viewer accounts:
1. Self sign-up disabled; password minimum; Auth rate limits; token lifetime.
2. Each role: allowed and refused calls, hidden fields, direct table reads, photo read and upload.
3. Deactivated user with a live token; password reset while that user is signed in.
4. `name-sign-in` deployed version and limiter, including parallel requests; `admin-users` called by a non-Owner.
5. Two PCs: conflicts, waiting entries, and a failed download.

## Update: hardening, same day (local only, nothing deployed)

| ID | Now | Detail |
| --- | --- | --- |
| SEC-01 | Fixed, needs 0201 | While the flag is set every permission check, policy and write refuses. It clears only after `auth.users` shows a new password. Before the fix the flag cleared with no password change (reproduced) |
| SEC-02 | Fixed, needs 0202 and the new function | A try is claimed under a lock before the password is checked. Old handler: 20 of 20 parallel guesses got through |
| SEC-03 | Assessed | `Local_Encryption_Assessment_2026-12-29.md` |
| SEC-04 | Open, owner decision | Name-only lock. Adding the caller's address would let an attacker guess from many addresses; CAPTCHA or an Owner unlock are the alternatives |
| SEC-05 | Fixed | 5 wrong offline passwords lock offline sign-in on that PC for 15 minutes. Someone who can edit the keyring can clear it |
| SEC-06 | Open, project setting | A check in the app can be bypassed. Set the password minimum in Supabase Auth |
| SEC-07 | Fixed, needs 0201 | Those four tables are read by active users only |
| SEC-08 | Open, accepted for now | With SEC-07 a deactivated user reads only their own user row. Ending sessions needs the service role or changes to Auth tables |
| SEC-09 | Open | Pillow 13.0.0 is still the newest; PyPI lists no fixed version. `ImageMath` is not used |
| SEC-10 | Open, costs money | Code-signing certificate |

Also fixed: `sf_lines_held` (0200) answered a refused user with an empty list, which a PC would read as "the server
has none of these lines". It now raises an error.

Limits of SEC-01, to verify on a real project: creating the trigger on `auth.users`; that Auth does not rewrite
`encrypted_password` at sign-in (that would count as the user's change); that the same password is refused. A user who
changes their password between the Owner's reset and the temporary password being set would defeat it (a window of one
request). If setting the temporary password fails, the user has to change twice.

SEC-02 covers name sign-in only. Email sign-in goes straight to Supabase Auth and relies on its rate limits.


## Update: second pass (local only)

| ID | Now | Evidence |
| --- | --- | --- |
| SEC-09 | Removed from the product | OSV GHSA-rr9w-vmjp-9cg9: every version up to 13.0.0, no fix. Nothing in `src` imported Pillow (Qt converts to WebP), so it is no longer a dependency. 115 image, upload and export tests passed in an environment without it; full suite 2020 passed |
| SEC-11 | **Open, Low**, from code | A user on a temporary password can still save or cancel their own unsigned payment invoice: `sf_payment_invoice` allows the preparer without `has_perm`. Fix in a new migration and test it on PostgreSQL (none on this PC) |

SEC-03, 04, 06, 08 and 10 are unchanged. Server SQL and Edge tests were not run in this pass (no PostgreSQL or Deno on
this PC); no file under `supabase/` changed.
