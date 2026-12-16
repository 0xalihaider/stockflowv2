# ADR-0001: Technology stack and offline-first architecture

- **Status:** Accepted (owner direction, 17 Dec 2026)
- **Deciders:** StockFlow owner / client
- **Supersedes:** the "keep Tkinter until an ADR is approved" note in the skills pack. This ADR is that approval for the new codebase.

## Context

StockFlow runs a power-loom factory's stock and money (PRD v2). The owner asked for:

1. A desktop app that works **100% offline** (power and internet cuts are normal) and **100% online** (several PCs, data in the cloud).
2. **Windows first**, installed with a normal installer; Linux supported.
3. **Supabase** as the cloud database, auth and file storage.
4. **PySide6**, a current Python version, and **uv** for environments.
5. Images stored as **WebP**.

The original project brief described Tkinter calling Supabase directly (online only). That design cannot meet requirement 1.

## Decision

| Area | Decision | Why / evidence |
| --- | --- | --- |
| Python | 3.14.x (`.python-version`), `requires-python >=3.14,<3.15` | 3.14 is in bugfix status with end of life scheduled Oct 2030 (devguide.python.org/versions); PySide6 6.12 supports <3.16 |
| Environments | uv: `pyproject.toml`, committed `uv.lock`, `uv sync --frozen` in CI and builds | Reproducible builds |
| UI | PySide6 6.12 (Qt Widgets), model/view grids, workers for all I/O | Data-heavy grids, keyboard entry, HiDPI on Windows; LGPL-3.0 used with dynamic linking (shipped Qt libraries stay replaceable) |
| Local data | SQLite in the per-user data folder; WAL, `synchronous=FULL`, FKs on, `BEGIN IMMEDIATE` per Save | Every Save lands locally first (SYNC-01, SYNC-02) |
| Sync | Transactional outbox, one RPC per document, idempotent by `client_doc_id`, backoff with jitter, versioned masters, conflict/rejection lists, pull by server change id | OFFLINE_SYNC_RULES.md SYNC-01..20 |
| Server | Supabase PostgreSQL is the authority. RLS on every table; clients read through policies and write only through `SECURITY DEFINER` RPCs that re-check permissions and business rules | PERM-02, SYNC-04, SYNC-12 |
| Keys | Only the publishable key ships. The secret/service_role key is never in the app, config, installer or repo; the app refuses it at start-up | Supabase API keys docs |
| Sessions | Supabase Auth; refresh token in the OS keyring (Windows Credential Manager); password never stored | SYNC-20 |
| Images | Pillow → WebP (quality 80, max side 1600 px), content-addressed local file, queued upload | SYNC-14 (updated by this ADR) |
| Packaging | PyInstaller **onedir** + Inno Setup, per-user install (no admin) by default; data outside the install folder | Fast start, no temp extraction; upgrades keep data |
| Linux | Same code; PyInstaller build on the oldest supported distro, tarball first | PyInstaller is not a cross-compiler |
| Tests | pytest + pytest-qt (offscreen), Windows + Linux CI, server SQL tested on PostgreSQL in CI | PRODUCTION_QA_CHECKLIST.md |

## If an older Tkinter codebase exists

This starter is a new codebase. If the client's existing Tkinter app has working business code, **inspect it first** (stockflow-desktop-architect skill): move its calculations and rules into `services/` and `domain/` with tests against the formula oracle, then build the PySide6 screens on top. Do not copy UI-thread network calls.

## Consequences

- Every feature needs: a local migration, a server migration with RLS and an RPC, a service that writes business rows + outbox + audit in one transaction, an applier for the server answer, a screen, and tests. The `stockflow-feature-builder` skill lists the steps.
- Cross-PC rules (negative stock, duplicate than, credit limits, document numbers) are only guaranteed at the server; offline checks are advisory until EQ-02, EQ-03 and EQ-05 are answered.
- Installer is larger than a Tkinter build (about 250 MB unpacked on Linux with full PySide6; trim with excludes or PySide6-Essentials).

## Still open (do not decide in code)

EQ-01 rounding, EQ-02 offline document numbers, EQ-03 number of PCs offline at once, EQ-05 offline credit checks, EQ-06 offline login, EQ-07 local encryption, EQ-08 backups, EQ-09 OS list, EQ-10 day boundary. Code signing certificate and auto-update channel are not chosen yet.

## Alternatives considered

- **Keep Tkinter + direct Supabase**: fails offline requirement; weaker grids.
- **Nuitka** instead of PyInstaller: faster start, longer builds and C compiler needed; keep as an option if start-up time fails targets.
- **MSIX** instead of Inno Setup: store-style install and clean updates, but needs signing and has file-system virtualization quirks; revisit when a certificate exists.
- **Electron/web UI**: different language and toolchain; no benefit for this team.
