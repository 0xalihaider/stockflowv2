-- 0009: factory settings downloaded from, or changed for, the server (PRD Part 12 §9.4). A key with no row here
-- still has the PRD default from domain/settings.py. app_setting (0001) stays for values of this PC only.

CREATE TABLE setting (
    key        TEXT PRIMARY KEY,
    value      TEXT NOT NULL CHECK (json_valid(value)),
    version    INTEGER NOT NULL,            -- server row version (SYNC-10)
    sync_state TEXT NOT NULL DEFAULT 'pending'
               CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    updated_at TEXT NOT NULL
) STRICT;
