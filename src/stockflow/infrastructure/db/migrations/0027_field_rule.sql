-- 0027: Field Visibility rules (PRD Part 4 §4.2; ADR-0004 §2). One row per field and role, or field and user
-- (the exception). level NULL = the rule was removed: rows are never deleted. No row = the shipped default.

CREATE TABLE field_rule (
    id         TEXT PRIMARY KEY,            -- <field_key>|role:<role>  or  <field_key>|user:<user id>
    field_key  TEXT NOT NULL,
    role       TEXT,
    user_id    TEXT,
    level      TEXT CHECK (level IN ('editable', 'view', 'hidden')),
    version    INTEGER NOT NULL,            -- server row version (SYNC-10); 0 = not on the server yet
    sync_state TEXT NOT NULL DEFAULT 'pending'
               CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    updated_at TEXT NOT NULL,
    CHECK ((role IS NULL) <> (user_id IS NULL))
) STRICT;
