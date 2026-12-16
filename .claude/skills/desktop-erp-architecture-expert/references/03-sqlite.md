# 03. SQLite as the local database

## Connection settings (run on every new connection) [DOC/REC]

```sql
PRAGMA foreign_keys = ON;        -- OFF by default, per connection [DOC D6]
PRAGMA journal_mode = WAL;       -- persistent once set [DOC D5]
PRAGMA synchronous = NORMAL;     -- with WAL; only checkpoints fsync; FULL is safer on power loss [DOC D5]
PRAGMA busy_timeout = 5000;      -- wait instead of failing immediately with "database is locked"
```
Never use `synchronous=OFF`, `journal_mode=OFF/MEMORY` for business data (corruption risk on crash) [DOC D7].

Python `sqlite3` (3.12+): open with `autocommit=False` (recommended; explicit commit/rollback) [DOC D8]; the connection context manager commits/rolls back but does **not** close [DOC D8]. Default `check_same_thread=True` binds a connection to its thread [DOC D8].

## Schema design [REC]

- Primary keys: client-generated UUID (TEXT or 16-byte BLOB) for anything that syncs, so offline clients never collide; keep an INTEGER rowid internally if useful.
- Human document numbers (`GRN-2026-0042`) are separate columns; offline numbering: per-device prefix series (e.g. `D2-GRN-0042`) or provisional number replaced by server-assigned number at sync (decide and document).
- Every table that syncs: `id`, `created_at`, `updated_at` (UTC ISO-8601), `version` (int), `sync_state` (`local|pending|synced|conflict|rejected`), `deleted_at` for soft delete, `origin_device_id`.
- Money/quantities: INTEGER minor units (paisa, grams) or TEXT decimals converted to `Decimal`; never REAL.
- Foreign keys with indexes on child columns (otherwise parent deletes/updates scan) [DOC D6]; `CHECK` constraints for enums and signs; `UNIQUE` for natural keys and idempotency keys.
- Append-only ledgers (stock_ledger, gl_entry) + balance cache tables updated in the same transaction.
- `STRICT` tables (SQLite ≥ 3.37) enforce column types [OPT].

## Transactions and concurrency

- WAL: readers do not block the writer and vice versa; **only one writer at a time**; readers see a snapshot [DOC D5]. Applications must still handle SQLITE_BUSY [DOC D5].
- Use `BEGIN IMMEDIATE` for write transactions so the write lock is taken at the start (avoids deadlock-style busy errors on upgrade from read to write) [REC].
- Single-writer design: route all writes through one service/thread (a queue) or keep write transactions very short; readers use separate connections per thread.
- Long read transactions block WAL checkpoints and let the WAL file grow [DOC D5]: close cursors and end read transactions promptly.
- WAL does **not** work on network file systems; the database must be on a local disk [DOC D5]. Never place the DB on a shared network drive for multi-PC use; use the server for sharing.

## Migrations

- Track schema version with `PRAGMA user_version` or a `schema_migrations` table; apply numbered, forward-only scripts in one transaction each; never edit a released script.
- SQLite supports limited `ALTER TABLE`; table rebuilds ("move and copy") are needed for many changes. Alembic batch mode automates this (`render_as_batch=True`), requires disabling `PRAGMA foreign_keys` during the rebuild, and needs named constraints (`naming_convention`) [DOC D9].
- Before migrating: take a backup; after: run `PRAGMA foreign_key_check` and `PRAGMA integrity_check` (or `quick_check`); on failure restore the backup and refuse to start with a clear message.
- Test migrations on copies of real customer-sized databases.

## Backup and restore

- Safe online backup: Python `Connection.backup()` (works while in use) [DOC D8] or `VACUUM INTO 'file'` [DOC D7]. A plain file copy is unsafe during a transaction and must include the `-wal` file [DOC D7, D5].
- Schedule: on app close (daily), before every migration/upgrade, and on demand; keep N generations; verify each backup by opening it and running `quick_check`.
- Restore: close all connections, move the current DB aside (never delete), copy the backup in, open and check, then re-sync from server (outbox entries newer than the backup may be lost locally unless already synced: warn the user).
- Offer encrypted export for off-device backups (see 08).

## Query optimisation

- `EXPLAIN QUERY PLAN` every slow query; add composite indexes matching WHERE + ORDER BY (e.g. `(item_id, warehouse_id, posting_date)`).
- Keyset pagination (`WHERE (date, id) < (?, ?) ORDER BY date DESC, id DESC LIMIT 200`) instead of large OFFSET.
- Avoid N+1: load lines with one query per screen, not one per row.
- Keep balance caches to avoid summing millions of ledger rows; verify caches nightly.
- `ANALYZE` (or `PRAGMA optimize` on close) keeps planner statistics current.

## Corruption: causes and recovery [DOC D7]

Causes relevant to desktops: copying the file during a transaction; separating DB from its `-wal`/`-journal`; network file systems and broken locking; deleting a hot journal; pulling a USB drive; running with `synchronous=OFF` (never do this); two SQLite copies in one process closing each other's file descriptors (POSIX).
Recovery: stop writes; copy DB + `-wal` + `-shm` together to a safe place; try `PRAGMA integrity_check`; try the `.recover` command of the sqlite3 CLI to salvage rows; otherwise restore the last good backup and re-pull from the server; record the incident.
