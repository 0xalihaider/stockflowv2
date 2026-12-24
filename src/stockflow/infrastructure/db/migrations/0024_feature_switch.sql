-- 0024: Feature Control switches downloaded from, or changed for, the server (PRD Part 4 §4.3; ADR-0004 §1).
-- A key with no row here still has the default from domain/features.py.

CREATE TABLE feature_switch (
    key        TEXT PRIMARY KEY,
    enabled    INTEGER NOT NULL CHECK (enabled IN (0, 1)),
    version    INTEGER NOT NULL,            -- server row version (SYNC-10)
    sync_state TEXT NOT NULL DEFAULT 'pending'
               CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    updated_at TEXT NOT NULL
) STRICT;
