-- 0001 foundation: settings, device, outbox, sync cursors, attachments, audit, and Parties (example master).
-- Never edit this file after release; add 0002_*.sql instead.
-- Money/quantities are DECIMAL (stored as TEXT, read back as Python Decimal). Never REAL.

CREATE TABLE app_setting (
    key   TEXT PRIMARY KEY,
    value TEXT NOT NULL
) STRICT;

CREATE TABLE device (
    id            TEXT PRIMARY KEY,          -- uuid4, created on first run
    created_at    TEXT NOT NULL
) STRICT;

-- Durable outbox (SYNC-01, SYNC-03..08). One row per saved document version, written in the SAME
-- transaction as the business rows. Rows are never deleted automatically.
CREATE TABLE outbox (
    seq             INTEGER PRIMARY KEY AUTOINCREMENT,
    client_doc_id   TEXT NOT NULL UNIQUE,     -- idempotency key end to end (SYNC-03)
    rpc             TEXT NOT NULL,            -- one server RPC per document (SYNC-04)
    entity          TEXT NOT NULL,
    entity_id       TEXT NOT NULL,            -- later rows for the same entity wait for earlier ones (SYNC-05)
    payload         TEXT NOT NULL CHECK (json_valid(payload)),
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'retry', 'done', 'rejected', 'conflict')),
    attempts        INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TEXT,                     -- UTC ISO time; NULL = now
    last_error      TEXT,
    server_result   TEXT CHECK (server_result IS NULL OR json_valid(server_result)),
    created_at      TEXT NOT NULL,
    done_at         TEXT
) STRICT;
CREATE INDEX outbox_status_seq ON outbox(status, seq);
CREATE INDEX outbox_entity ON outbox(entity, entity_id, seq);

-- Pull cursors: server-assigned change ids, never client clocks (SYNC-11).
CREATE TABLE sync_cursor (
    stream     TEXT PRIMARY KEY,
    cursor     INTEGER NOT NULL DEFAULT 0
) STRICT;

-- Local files waiting for upload (SYNC-14, SYNC-15). WebP, content-addressed.
CREATE TABLE attachment (
    id            TEXT PRIMARY KEY,
    owner_entity  TEXT NOT NULL,
    owner_id      TEXT NOT NULL,
    sha256        TEXT NOT NULL,
    local_path    TEXT NOT NULL,
    remote_path   TEXT,
    byte_size     INTEGER NOT NULL,
    status        TEXT NOT NULL DEFAULT 'pending' CHECK (status IN ('pending', 'uploaded', 'failed')),
    created_at    TEXT NOT NULL
) STRICT;

CREATE TABLE audit_log (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    at_local    TEXT NOT NULL,
    user_id     TEXT,
    action      TEXT NOT NULL,
    entity      TEXT NOT NULL,
    entity_id   TEXT NOT NULL,
    detail      TEXT NOT NULL CHECK (json_valid(detail))
) STRICT;

-- Example master: PRD Part 10 §7.1 Parties (subset). Add the remaining fields (address, NTN/STRN/CNIC,
-- opening balance, credit days, over-limit action, overdue block, default rate) in a later migration.
-- Current Balance is never stored: it is Σ Debit − Σ Credit from the ledger (BR-03).
CREATE TABLE party (
    id            TEXT PRIMARY KEY,           -- uuid4 created on the client
    party_code    TEXT UNIQUE,                -- P-0012, issued by the server (EQ-02 open); NULL until synced
    party_name    TEXT NOT NULL CHECK (length(trim(party_name)) > 0),
    party_type    TEXT NOT NULL CHECK (party_type IN ('Company', 'Person')),
    roles         TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(roles)),
    phone         TEXT,
    city          TEXT,
    credit_limit  DECIMAL NOT NULL DEFAULT '0',
    active        INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version       INTEGER NOT NULL DEFAULT 0, -- server row version (SYNC-10); 0 = not on server yet
    sync_state    TEXT NOT NULL DEFAULT 'pending'
                  CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE INDEX party_name_idx ON party(party_name);
