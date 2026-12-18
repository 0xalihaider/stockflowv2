# StockFlow Status (updated 2026-12-18)

## Current phase
**Phases 0 to 4 complete** (17/17, 19/19, 18/18, 15/15, 19/19) and **Phase 5 42 of 43** in code and tests; P5-43 (delivered meters) waits for Job Work Delivery (P7-18). Overall: 135/302 done (45%). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P5-42 | 2026-12-18 | `services/ops/sizing.py`; `tests/test_operation_pages.py` |
| P5-41 | 2026-12-18 | `tests/test_ops_production.py`, `tests/test_ops_rules.py` |
| P5-36 | 2026-12-18 | `tests/test_ops_rules.py`; `ui/pages/loom_board.py` |
| P5-33 | 2026-12-18 | `ui/label.py`; `tests/test_operation_pages.py` |
| P8-09 | 2026-12-18 | `ui/pages/operations.py`; `tests/test_operation_pages.py` |

## NEXT STEP
**P6-01** Stock Summary: query and service.

## Development server (`stockflowdev`)
Migrations to 20270101 (**not** 20270102 to 20270111), `admin-users` and `name-sign-in` are applied and deployed; one Owner exists. To try the app, the owner adds `STOCKFLOW_SUPABASE_URL` and `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` to `.env` and runs `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-18)
pytest 549 passed, 1 skipped without `.env`; ruff, mypy, validate_pack and server SQL (PostgreSQL 17) passed. Staging test, Linux package and Deno tests not re-run.

## Known broken or risky
- Until migrations 20270102 to 20270111 are applied to `stockflowdev`, syncing there reports "Could not download changes" and photos are not uploaded.
- No Settings screen yet (P12-01 to P12-03), so the PC code cannot be set from the app.
- Without a PC code, two PCs offline at once can issue the same number; the server refuses the second, which then has to be settled in Sync Conflicts.
- Shared PC: another person's queued entries wait until that person signs in; entries of a deactivated or unknown author wait for the Owner to approve or cancel.
- On the real server only email sign-in, the Owner's profile, one RPC and an empty download are checked. Uploading entries and photos, approvals, deactivation, password change, User Name sign-in and adding users are not.
- No screen has a Photo field yet; the shared control is ready for them.
- A wrong password offline is not rate limited beyond the slow hash; offline sign-ins are not in the server audit log.
- Permission changes reach an open screen at the next sign-in (deactivation signs the user out at the next sync).
- A pay rate pulled by the Owner stays in that PC's database file; the screens hide it from a Manager, but the file itself is not encrypted (EQ-07).
- A party's opening balance reaches `ledger_line` only on the server; on the PC the `ledger_line_live` view derives it from the party row. Amounts read from that view are text.
- Linked App User lists only people who have signed in on this PC; the Users page has no Linked Employee field.
- Loom status, current beam and quality, advance balance and latest cost per meter are blank or zero until their phases.
- No Phase 5 document has been saved against the real server; app and server are compared only on a local PostgreSQL (`zz_parity_test.sql`; rerun `tools/gen_parity_test.py` after changing either side).
- There is no cheque register yet (P8), so a cheque payment reduces the supplier balance but never moves bank money.
- Two PCs offline can each use the same supplier advance on a new bill; the server does not yet refuse the second.
- Job work: nothing returns unwoven client yarn (PD-37), and delivered meters wait for P5-43.
- The than label has only been printed to PDF, not to a label printer.
- A Manager cannot download the ledger by default, so an offline credit check on a Manager's PC has no balances (affects P7-09).
- Reconciliation does not yet compare stock with beam, sizing or job-work totals (INV-R2, R4, R7).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
