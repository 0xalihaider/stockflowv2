# StockFlow

StockFlow is an offline-first desktop ERP for a power-loom weaving factory. Each PC runs PySide6 with SQLite, and Supabase holds the shared data in the cloud. There is a Windows installer and a Linux build.

| What | Where |
| --- | --- |
| Requirements | `docs/prd/StockFlow-PRD-v3.md` (PRD v3, 21 Dec 2026; the client-facing PDF is beside it) |
| Field-by-field guide | `docs/prd/StockFlow-FieldGuide-v2.md` |
| What changed from v2 | `docs/prd/V3_DELTA.md` (PRD v2 is in `docs/prd/archive/`) |
| Decisions | `docs/adr/`: ADR-0001 (stack), ADR-0002 (conflicts and offline users), ADR-0003 (document pipeline), ADR-0004 (PRD v3 adoption) |
| Progress | `docs/plan/STATUS.md` and `docs/plan/ROADMAP.md` |
| Working with Claude Code | `CLAUDE.md` and `SKILLS_README.md` |

PRD v3 has ten modules: Dashboard, Operations, Processing (printing and packing), Inventory, Sales (with the Dispatch Gatepass), Finance, Workers and Payroll, Masters, Reports and Admin. Admin includes Field Visibility, Feature Control, Field Help and Integrity Check.

## Quick start (developer PC)

1. Install uv: https://docs.astral.sh/uv/getting-started/installation/
2. In this folder:
   ```bash
   uv sync            # downloads Python 3.14 if needed, creates .venv from uv.lock
   uv run stockflow   # opens the app; works with no server configured (local only)
   uv run pytest -q   # run the tests
   ```
3. To connect a Supabase project (use a **staging** project first):
   - Apply `supabase/migrations/*.sql` (Supabase CLI `supabase db push`, or the SQL editor).
   - Create the first admin (role `owner`): see [First admin](supabase/README.md#first-admin-owner). Add later users in the app (Admin > Users).
   - Copy `config.example.toml` to the config path shown by `uv run stockflow --paths` and fill in the project URL and the **publishable** key. Never the secret/service_role key: the app refuses it.

## What is in the starter

This table shows the original starter (17 Dec 2026). For current progress against PRD v3, see `docs/plan/STATUS.md`.

| Part | Status |
| --- | --- |
| App shell: sidebar with the 9 PRD v2 modules, status bar with sync state | Done (PRD v3 has 10 modules; the menu is reworked in the roadmap) |
| Local SQLite: pragmas, migrations with backup, outbox, audit, attachments tables | Done, tested |
| Sync engine: ordered per record, idempotent, backoff with jitter, conflicts and rejections kept | Done, tested with a fake server |
| Supabase: RLS, role permissions, idempotent `sf_upsert_party` RPC, pull function | Done, tested on PostgreSQL 16 |
| Parties master (a subset of PRD v2 §7.1, now PRD v3 Part 12 §8.1) as the worked example | Done |
| Sign-in screen, role loading, pull sync, WebP image pipeline, Sync Conflicts screen, all other PRD screens | To build (see `stockflow-feature-builder` skill) |
| Windows installer | Built on CI (`packaging/windows`); not yet installed on a clean machine |

## Build an installer

- Windows: `packaging\windows\build.ps1` (needs Inno Setup 6) → `packaging\windows\Output\StockFlow-Setup-<version>.exe`
- Linux: `packaging/linux/build.sh` → `dist/StockFlow-<version>-linux-x86_64.tar.gz`

Then follow `RELEASE_CHECKLIST.md` on a clean machine.
