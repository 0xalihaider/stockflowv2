-- 0033 (PF-19, PERM-17, SYNC-30): an entry that waits for approval has status 'pending' and posts nothing.
-- document_live already takes 'active' only, so no book, balance or derived record sees it.
-- SQLite cannot change a CHECK, so the table is rebuilt; legacy_alter_table keeps the views that name it.
PRAGMA legacy_alter_table = ON;

CREATE TABLE document_new (
    id              TEXT PRIMARY KEY NOT NULL,
    doc_type        TEXT NOT NULL,
    doc_no          TEXT NOT NULL,
    doc_date        TEXT NOT NULL,
    party_id        TEXT,
    data            TEXT NOT NULL CHECK (json_valid(data)),
    uses            TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(uses)),
    creates         TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(creates)),
    parent_id       TEXT,                    -- a payment made with another entry (Paid Now)
    status          TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'pending', 'cancelled')),
    cancel_reason   TEXT,
    version         INTEGER NOT NULL DEFAULT 0,
    sync_state      TEXT NOT NULL DEFAULT 'pending'
                    CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_by      TEXT,
    created_at      TEXT NOT NULL,
    updated_at      TEXT NOT NULL,
    approval_kind   TEXT,                    -- set once the entry has been a request
    decided_by      TEXT,
    decided_at      TEXT,
    decision_reason TEXT
);
INSERT INTO document_new (id, doc_type, doc_no, doc_date, party_id, data, uses, creates, parent_id, status,
                          cancel_reason, version, sync_state, created_by, created_at, updated_at)
SELECT id, doc_type, doc_no, doc_date, party_id, data, uses, creates, parent_id, status,
       cancel_reason, version, sync_state, created_by, created_at, updated_at FROM document;
DROP TABLE document;
ALTER TABLE document_new RENAME TO document;
CREATE INDEX document_type_date ON document (doc_type, doc_date, doc_no);
CREATE INDEX document_parent ON document (parent_id);

PRAGMA legacy_alter_table = OFF;
