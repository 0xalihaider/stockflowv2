-- 0031: Field Help edits (PRD Part 4 §4.4, Part 14 §10.5). One row per Owner edit; shipped texts live in the app.
-- A NULL text = the shipped one. Rows are never deleted: a cancelled edit is marked.

CREATE TABLE field_help (
    seq        INTEGER PRIMARY KEY,         -- order of edits on this PC
    field_key  TEXT NOT NULL,
    version    INTEGER NOT NULL,            -- server version of this key; 0 = not on the server yet
    english    TEXT,
    urdu       TEXT,
    example    TEXT,
    used_in    TEXT,
    updated_by TEXT,
    sync_state TEXT NOT NULL CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected', 'cancelled')),
    updated_at TEXT NOT NULL
) STRICT;
CREATE UNIQUE INDEX field_help_version ON field_help (field_key, version) WHERE version > 0;
CREATE INDEX field_help_key ON field_help (field_key);
