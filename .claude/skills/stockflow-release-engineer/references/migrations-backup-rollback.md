# Migrations, Backup, Upgrade and Rollback

## Server (Supabase PostgreSQL)

- Files: `sql/NNN_description.sql`, applied in order, never edited after release (brief rule 7). Track applied files in a `schema_migrations` table (or Supabase CLI migrations).
- Pattern **expand → migrate → contract**: add new columns/tables and functions first (old clients still work); switch clients; remove old objects only in a later release after every client upgraded.
- Every migration that creates a table enables RLS and adds policies in the same file (security skill).
- No `UPDATE`/`DELETE` of books (stock_movements, ledger_lines, cash_lines, allocations, audit_log) in migrations. Corrections are audited documents.
- Test each migration on a copy of production-like data; run reconciliation after.

## Local (SQLite)

```python
def migrate(db_path):
    backup_path = backup_sqlite(db_path)          # sqlite3 Connection.backup(), then integrity_check on the copy
    conn = connect(db_path)
    v = conn.execute("PRAGMA user_version").fetchone()[0]
    for target, step in LOCAL_MIGRATIONS:          # ordered (version, callable)
        if v < target:
            conn.execute("BEGIN IMMEDIATE")
            try:
                step(conn)
                conn.execute(f"PRAGMA user_version={target}")
                conn.execute("COMMIT")
            except Exception:
                conn.execute("ROLLBACK")
                raise MigrationFailed(target, backup_path)
            v = target
```

- Never migrate while the sync worker is running; stop it first.
- `PRAGMA integrity_check` before and after.
- Outbox and image queue tables keep their rows through migrations; payload format changes are versioned (`payload_version`) and the server accepts the previous version until all clients upgrade.

## Backups

| What | How | When | Retention (EQ-08) |
| --- | --- | --- | --- |
| Supabase database | platform backups / PITR, plus `pg_dump` of schema and data to the client's storage | daily + before each migration | to agree |
| Supabase Storage (receipts) | bucket export / sync to backup storage | daily | to agree |
| Local SQLite | `Connection.backup()` to `data/backups/stockflow-YYYYMMDD-HHMM.db`, verified by `integrity_check` | daily on first start, before upgrade/migration, on demand | keep last N |
| Settings/config | included in local backup | | |

Restore procedure (tested each cycle): restore to scratch → run reconciliation (QA reconciliation queries) → compare dashboard totals with the source.

## Upgrade

1. Installer checks the app is closed (and the sync worker stopped).
2. App first start on new version: backup → local migration → integrity check → start sync.
3. If the server schema is older than required, the app works offline and shows "Server update pending", never writing incompatible payloads.

## Rollback

| Layer | Rollback |
| --- | --- |
| Client | reinstall previous installer and restore the pre-upgrade local backup **only after every entry made since the upgrade has synced** (otherwise those entries would be lost); rows in the old outbox that already synced are resent harmlessly because of idempotency keys. If entries cannot sync, keep the new DB and fix forward |
| Server | forward-fix migration; restore from backup only with the client's agreement, then let clients re-sync (idempotency keys prevent duplicates) |
