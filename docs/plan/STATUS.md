# StockFlow Status (updated 2026-12-21, re-planned for PRD v3)

## Current phase
**Re-planned for PRD v3** (21 Dec 2026; ADR-0004, `docs/prd/V3_DELTA.md`). Phases 0 to 5 complete; Phase 6 is 21 of 22 with P6-22 superseded by the v3 Opening wizard (IV-16 to IV-18). Overall: **160 of 436 active steps done (37%)**; 465 rows, 29 marked Superseded by v3. Next work: Phase 6R (rework of built work), then Platform (PF). No step is BLOCKED.

## In progress
None.

## Last 5 completed
| ID | Date | Evidence |
| --- | --- | --- |
| P7-18 | 2026-12-18 | `services/ops/inventory.py` JobWorkDelivery; `tests/test_ops_delivery.py` |
| P5-43 | 2026-12-18 | `queries.job_reconciliation`; `tests/test_ops_delivery.py` |
| P6-20 | 2026-12-18 | `StockAdjustmentPage`; `tests/test_inventory_pages.py` |
| P6-14 | 2026-12-18 | `WasteSale`; `tests/test_ops_inventory.py`; parity test |
| P6-01 | 2026-12-18 | `services/inventory/stock.py`; `tests/test_inventory.py` |

## NEXT STEP
**P6R-01** Menu tree and permission table to v3 in code (10 modules, v3 permission rows, four new flags). It makes `uv run pytest -q` green again. Run it as ROADMAP "How to run a step with Sonnet" describes.

## Development server (`stockflowdev`)
Migrations to 20270101 (**not** 20270102 to 20270114), `admin-users` and `name-sign-in` are applied and deployed; one Owner exists. To try the app, the owner adds `STOCKFLOW_SUPABASE_URL` and `STOCKFLOW_SUPABASE_PUBLISHABLE_KEY` to `.env` and runs `uv run --env-file .env stockflow`.

## Blocked
No step is blocked. All OQ, PD and EQ items except EQ-06 await client confirmation and are built with the defaults in ROADMAP "Flexible options".

## Repository
Private: https://github.com/0xalihaider/stockflowv2 (`main`). CI runs on every push (test, server-sql, edge-functions); build the Windows installer with `gh workflow run ci.yml`.

## Last check results (2026-12-21)
Docs-only session (no app code changed). `uv run pytest -q tests/test_permissions.py`: 1 failed, 14 passed (see Known broken). validate_pack: see SESSION_LOG 2026-12-21. Last full run (2026-12-18): pytest 588 passed, 1 skipped; ruff, mypy and server SQL (PostgreSQL 16) passed.

## Known broken or risky
- **`uv run pytest -q` fails one test**: `tests/test_permissions.py::test_code_table_is_the_prd_table_verbatim`. `PERMISSIONS_REFERENCE.md` now holds the v3 permission table, while `src/stockflow/domain/permissions.py` still has v2. Fixed by P6R-01 (the next step).
- Built code still follows PRD v2 where V3_DELTA §E says it differs (inward and sizing gatepasses, Waste Sale, production-based bana warning, v2 menu tree, `cost_fields` column hiding) until its Phase 6R / PF step is done.
- Until migrations 20270102 to 20270114 are applied to `stockflowdev`, syncing there reports "Could not download changes" and photos are not uploaded.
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
- Job work: nothing returns unwoven client yarn (PD-37). There is no Job Work Delivery screen yet (P7-19); the document type works.
- Stock Value (Own) counts yarn only (PD-40); beam and cloth values wait for the Cost Sheet.
- The than label has only been printed to PDF, not to a label printer.
- A Manager cannot download the ledger by default, so an offline credit check on a Manager's PC has no balances (affects P7-09).
- Reconciliation does not yet compare stock with beam, sizing or job-work totals (INV-R2, R4, R7).
- The Windows installer has never been installed or run (P14-04); it is unsigned.
- CI actions warn about Node 20 deprecation; update their versions when convenient.
