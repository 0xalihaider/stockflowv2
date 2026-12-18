-- 0017 (P4-01): the remaining §7.1 party fields. The table is rebuilt so that credit_limit is exact text:
-- as DECIMAL, SQLite stored it as a float.

CREATE TABLE party_new (
    id                 TEXT PRIMARY KEY,
    party_code         TEXT UNIQUE,            -- issued by the server; NULL until synced
    party_name         TEXT NOT NULL CHECK (length(trim(party_name)) > 0),
    party_type         TEXT NOT NULL CHECK (party_type IN ('Company', 'Person')),
    roles              TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(roles)),
    contact_person     TEXT,
    phone              TEXT,
    address            TEXT,
    city               TEXT,
    ntn                TEXT,
    strn               TEXT,
    cnic               TEXT,
    opening_balance    DECTEXT NOT NULL DEFAULT '0' CHECK (CAST(opening_balance AS REAL) >= 0),
    opening_side       TEXT NOT NULL DEFAULT 'they_owe' CHECK (opening_side IN ('they_owe', 'we_owe')),
    opening_date       TEXT,
    credit_limit       DECTEXT NOT NULL DEFAULT '0' CHECK (CAST(credit_limit AS REAL) >= 0),
    credit_days        INTEGER NOT NULL DEFAULT 0 CHECK (credit_days >= 0),
    over_limit_action  TEXT NOT NULL DEFAULT 'warn' CHECK (over_limit_action IN ('warn', 'block')),
    overdue_block_days INTEGER CHECK (overdue_block_days >= 0),
    default_rate       DECTEXT CHECK (CAST(default_rate AS REAL) >= 0),
    active             INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version            INTEGER NOT NULL DEFAULT 0,
    sync_state         TEXT NOT NULL DEFAULT 'pending'
                       CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at         TEXT NOT NULL,
    updated_at         TEXT NOT NULL
);
INSERT INTO party_new (id, party_code, party_name, party_type, roles, phone, city, credit_limit, active, version,
                       sync_state, created_at, updated_at)
SELECT id, party_code, party_name, party_type, roles, phone, city, CAST(credit_limit AS TEXT), active, version,
       sync_state, created_at, updated_at
FROM party;
DROP TABLE party;
ALTER TABLE party_new RENAME TO party;
CREATE INDEX party_name_idx ON party(party_name);
