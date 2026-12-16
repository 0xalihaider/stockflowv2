# SQLite Local Store

Design guidance. Table and column names are suggestions to adapt after inspecting the real schema.

## Connection settings (every connection)

```python
conn = sqlite3.connect(path, timeout=10, isolation_level=None, check_same_thread=True)
conn.execute("PRAGMA journal_mode=WAL")
conn.execute("PRAGMA synchronous=FULL")      # outbox durability (SYNC-02)
conn.execute("PRAGMA foreign_keys=ON")
conn.execute("PRAGMA busy_timeout=5000")
```

- Data and outbox live in **one** database file so one transaction covers both.
- One writer at a time: the UI thread posts through a single writer (or a writer thread with a queue); the sync worker has its own connection.
- Store data in the per-user data folder (`platformdirs.user_data_dir("StockFlow")`), never in the install folder.

## Sync tables

```sql
CREATE TABLE outbox (
  id              INTEGER PRIMARY KEY,
  client_doc_id   TEXT NOT NULL UNIQUE,          -- UUID, idempotency key
  doc_type        TEXT NOT NULL,                 -- 'bora_entry', 'payment', ...
  depends_on      TEXT,                          -- client_doc_id that must be confirmed first
  payload         TEXT NOT NULL,                 -- JSON, decimals as strings
  state           TEXT NOT NULL DEFAULT 'pending'
                  CHECK (state IN ('pending','sending','done','rejected','paused')),
  attempts        INTEGER NOT NULL DEFAULT 0,
  next_attempt_at TEXT,                          -- UTC ISO
  last_error      TEXT,
  server_id       INTEGER,
  server_doc_no   TEXT,
  created_at      TEXT NOT NULL                  -- UTC ISO, display only
);
CREATE INDEX outbox_ready ON outbox(state, next_attempt_at);

CREATE TABLE image_queue (
  id            INTEGER PRIMARY KEY,
  client_doc_id TEXT NOT NULL,                   -- owning document
  local_path    TEXT NOT NULL,                   -- shrunk WebP in data folder
  sha256        TEXT NOT NULL,
  state         TEXT NOT NULL DEFAULT 'pending'
                CHECK (state IN ('pending','uploaded','linked','failed')),
  storage_path  TEXT,
  attempts      INTEGER NOT NULL DEFAULT 0,
  last_error    TEXT
);

CREATE TABLE sync_state (
  key   TEXT PRIMARY KEY,                        -- 'pull_cursor', 'last_success_at', ...
  value TEXT
);

CREATE TABLE sync_conflicts (
  id            INTEGER PRIMARY KEY,
  client_doc_id TEXT NOT NULL,
  doc_type      TEXT NOT NULL,
  reason        TEXT NOT NULL,                   -- server BLOCK message
  detected_at   TEXT NOT NULL,
  resolved_at   TEXT,
  resolution    TEXT                             -- 'edited', 'cancelled', with audit ref
);
```

## Money and quantities in SQLite

SQLite has no decimal type. Use one of: integer minor units (paisa, milli-lbs) or TEXT decimals parsed with `Decimal`. Never REAL. Precision is EQ-01; keep the choice in one module.

## Local schema version

`PRAGMA user_version` holds the local schema version. Migrations run in a transaction at startup after a backup (release skill).

## Draft persistence

A form's `client_doc_id` is created when the form opens and stored with any draft, so a crash-and-retry keeps the same key.
