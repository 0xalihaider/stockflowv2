# StockFlow offline architecture

Date: 28-12-2026. Working tree on `phase-3-6` (commits `fcd6675`, `2f11e15`, plus uncommitted changes).

Status labels: **Runtime Verified** (seen running), **Local Database Verified**, **Supabase Verified** (against the
development project), **Source Code Verified**, **Not Tested**.

## Stack

| Item | What it is | Status |
|---|---|---|
| Frontend | PySide6 (Qt Widgets) desktop app; no browser, no service worker | Runtime Verified |
| Local store | SQLite, one file per Windows user, WAL, `synchronous=FULL`, foreign keys on | Runtime Verified |
| Server | Supabase: PostgreSQL with RLS, RPC functions for every write, Storage bucket, 2 Edge Functions | Source Code Verified |
| Auth | Supabase Auth; refresh token in the Windows keyring; offline sign-in by a slow password hash for a limited number of days | Online sign-in Supabase Verified; offline sign-in unit tests only |
| Sync | One worker thread, every 30 s: upload the outbox, then download each stream by `change_id` | Runtime Verified (rig) |
| Realtime | None | Source Code Verified |

## Where data is

- Installed app: `%LOCALAPPDATA%\StockFlow\` (`stockflow.sqlite3`, `backups\`, `attachments\`, `Logs\`).
- Installed program: `%LOCALAPPDATA%\Programs\StockFlow\`. Uninstall keeps the data folder (source only; not tried).
- The database file is not encrypted (EQ-07).

## Life of an entry

1. **Save** (screen → service). One SQLite transaction writes the document, its book lines (stock, ledger, cash,
   worker), the audit row and one `outbox` row with a fresh `client_doc_id`. Nothing needs the network.
2. The document shows **Not yet synced**. Its lines count in local balances.
3. **Upload** (`sync/engine.py`). Rows go in order. A row waits for the rows it depends on. The server RPC does all
   its own checks and calculations again, under one posting lock, and answers `applied`, `duplicate`, `conflict` or
   `rejected`.
4. **Result.** `applied` or `duplicate`: **Synced**. `rejected` or `conflict`: the entry is kept, marked, left out of
   local balances, and listed for the Owner under **Sync conflicts**.
5. **Network failure, timeout, 5xx, 429:** the row stays with `retry` and backoff 5 s to 10 min. The same
   `client_doc_id` is sent again, so the server cannot store it twice.
6. **Download** (`sync/pull.py`). Masters, documents and book lines newer than the saved cursor. A record with an
   unsent local edit is not overwritten; the server's copy is kept beside it.

**How it knows what is synced:** outbox `status='done'`; documents and masters carry `sync_state`; downloaded book
lines that this PC made are listed in `confirmed_line`.

**Connectivity:** there is no network-change listener. A failed call means offline; each run first asks
`/auth/v1/health`, and when the server is back, waiting rows are sent at once.

**Books are append-only, locally too** (database triggers). This is good for history and is also the reason for
SYNC-02 and SYNC-03: a line this PC already made is never rewritten by a download.

## Needs the internet

First sign-in on a PC; adding, resetting or deactivating users; password change; reading the server audit log;
running the server Integrity Check; downloading other PCs' work; uploading entries and photos (both queue).
A PC with no `supabase_url` configured cannot sign in at all (Runtime Verified: the installed app says so).

## Installation on this PC (28-12-2026)

- Inno Setup 6.7.4 downloaded from the official GitHub releases, signature `Valid`, installed per user.
- `pyinstaller` build, `ISCC` installer, silent per-user install. Runtime Verified: window opens.
- The official `packaging/windows/build.ps1` was **not** used: it runs the whole test suite first, which has 5
  failures and 1 test that hangs (REL-01).
- The build carries no server settings; they were passed from `.env` as environment variables at launch.
- The installed copy is the build **before** the two sync fixes, because the app was open. The new installer is at
  `packaging\windows\Output\StockFlow-Setup-0.1.0.exe`.
- Your existing local database was empty (schema 55, no records, empty queue). Copy kept in
  `%LOCALAPPDATA%\StockFlow_backup_before_offline_audit_*`. All tests used separate folders.
