-- 0004: the Owner may cancel a refused entry, or replace it with a new one (SYNC-08, BR-06).
-- The row is kept with status 'cancelled'. SQLite cannot change a CHECK, so the table is rebuilt.

CREATE TABLE outbox_new (
    seq             INTEGER PRIMARY KEY AUTOINCREMENT,
    client_doc_id   TEXT NOT NULL UNIQUE,     -- idempotency key end to end (SYNC-03)
    rpc             TEXT NOT NULL,            -- one server RPC per document (SYNC-04)
    entity          TEXT NOT NULL,
    entity_id       TEXT NOT NULL,            -- later rows for the same entity wait for earlier ones (SYNC-05)
    payload         TEXT NOT NULL CHECK (json_valid(payload)),
    status          TEXT NOT NULL DEFAULT 'pending'
                    CHECK (status IN ('pending', 'retry', 'done', 'rejected', 'conflict', 'cancelled')),
    attempts        INTEGER NOT NULL DEFAULT 0,
    next_attempt_at TEXT,                     -- UTC ISO time; NULL = now
    last_error      TEXT,
    server_result   TEXT CHECK (server_result IS NULL OR json_valid(server_result)),
    created_at      TEXT NOT NULL,
    done_at         TEXT,
    author_id       TEXT,                     -- NULL = not known
    depends_on      TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(depends_on)),
    resolved_at     TEXT,
    resolved_by     TEXT,
    resolution_reason TEXT,
    replaced_by     TEXT                      -- client_doc_id of the resent entry
) STRICT;

INSERT INTO outbox_new (seq, client_doc_id, rpc, entity, entity_id, payload, status, attempts, next_attempt_at,
                        last_error, server_result, created_at, done_at, author_id, depends_on)
SELECT seq, client_doc_id, rpc, entity, entity_id, payload, status, attempts, next_attempt_at,
       last_error, server_result, created_at, done_at, author_id, depends_on
FROM outbox;

DROP TABLE outbox;
ALTER TABLE outbox_new RENAME TO outbox;
CREATE INDEX outbox_status_seq ON outbox(status, seq);
CREATE INDEX outbox_entity ON outbox(entity, entity_id, seq);
