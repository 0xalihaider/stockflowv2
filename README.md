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

## Current state

Version 0.2.0. All ten PRD modules are built. For progress and known limits read `docs/plan/STATUS.md`; for the latest
verification read `docs/qa/Production_Readiness_2026-12-29.md`. For installing at a client, backups, restore, upgrade
and handover read `docs/DEPLOYMENT.md`.

## Build an installer

- Windows: `packaging\windows\build.ps1 -EnvFile .env.production` (needs Inno Setup 6) → `packaging\windows\Output\StockFlow-Setup-<version>.exe`. Name the settings file every time: it decides which Supabase project the installer connects to.
- Linux: `packaging/linux/build.sh` → `dist/StockFlow-<version>-linux-x86_64.tar.gz`

Then follow `RELEASE_CHECKLIST.md` on a clean machine.
