# StockFlow Session Log (newest first; append only)

## 2026-12-17: roadmap, conflict design, progress tracking
- **Steps:** created the roadmap; P2-12 done; P0-15 started (git initialised).
- **Changed:** `docs/plan/` (ROADMAP, STATUS, SESSION_LOG), `CLAUDE.md`, `.claude/commands/`, `OPEN_QUESTIONS.md` (PD-21 to PD-28, EQ-11, EQ-12, answer log), `OFFLINE_SYNC_RULES.md` (SYNC-13, 19 to 25), `docs/adr/ADR-0002-conflicts-and-offline-users.md`, `src/stockflow/sync/engine.py`, `tests/test_offline_sync.py`.
- **Tests:** pytest 28 passed; ruff and mypy clean; validate_pack 577/577; supabase tests not run.
- **Decisions (project owner):** flexible, switchable defaults for every open item; offline login works (3 days, ADR-0002); the server decides clashes; PC duties; entries upload only under their author.
- **Next session first:** P0-09. Ask for PostgreSQL (P0-12) and a git remote (P0-15).
