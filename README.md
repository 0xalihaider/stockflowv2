# StockFlow

Offline-first desktop ERP for a power-loom weaving factory. PySide6 + SQLite on each PC, Supabase in the cloud, Windows installer, Linux build. Requirements: `docs/prd/StockFlow-PRD-v2.md`. Stack decision: `docs/adr/ADR-0001-stack-and-architecture.md`. Working with Claude Code: `CLAUDE.md` and `SKILLS_README.md`.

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
   - Create users in Supabase Auth, then add a row per user to `public.app_user` with role owner / manager / accountant / viewer.
   - Copy `config.example.toml` to the config path shown by `uv run stockflow --paths` and fill in the project URL and the **publishable** key. Never the secret/service_role key: the app refuses it.

## What is in the starter

| Part | Status |
| --- | --- |
| App shell: sidebar with the 9 PRD modules, status bar with sync state | Done |
| Local SQLite: pragmas, migrations with backup, outbox, audit, attachments tables | Done, tested |
| Sync engine: ordered per record, idempotent, backoff with jitter, conflicts and rejections kept | Done, tested with a fake server |
| Supabase: RLS, role permissions, idempotent `sf_upsert_party` RPC, pull function | Done, tested on PostgreSQL 16 |
| Parties master (subset of PRD §7.1) as the worked example | Done |
| Sign-in screen, role loading, pull sync, WebP image pipeline, Sync Conflicts screen, all other PRD screens | To build (see `stockflow-feature-builder` skill) |
| Windows installer | Built on CI (`packaging/windows`); not yet installed on a clean machine |

## Build an installer

- Windows: `packaging\windows\build.ps1` (needs Inno Setup 6) → `packaging\windows\Output\StockFlow-Setup-<version>.exe`
- Linux: `packaging/linux/build.sh` → `dist/StockFlow-<version>-linux-x86_64.tar.gz`

Then follow `RELEASE_CHECKLIST.md` on a clean machine.
