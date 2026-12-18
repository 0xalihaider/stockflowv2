-- 0018 (P4-05 to P4-19): Quality, Employee (pay apart), Loom, Expense Head and Account masters.
-- Derived values (ends, GSM, balances, loom status) are calculated when read, never stored.

CREATE TABLE quality (
    id             TEXT PRIMARY KEY,
    quality_code   TEXT UNIQUE,
    quality_name   TEXT NOT NULL CHECK (length(trim(quality_name)) > 0),
    tana_count     DECTEXT NOT NULL CHECK (CAST(tana_count AS REAL) > 0),
    tana_yarn_type TEXT NOT NULL,
    bana_count     DECTEXT NOT NULL CHECK (CAST(bana_count AS REAL) > 0),
    bana_yarn_type TEXT NOT NULL,
    epi            DECTEXT NOT NULL CHECK (CAST(epi AS REAL) > 0),
    ppi            DECTEXT NOT NULL CHECK (CAST(ppi AS REAL) > 0),
    width_in       DECTEXT NOT NULL CHECK (CAST(width_in AS REAL) > 0),
    weave          TEXT NOT NULL CHECK (weave IN ('Plain', 'Twill', 'Satin')),
    tana_crimp_pct DECTEXT NOT NULL,
    bana_crimp_pct DECTEXT NOT NULL,
    wastage_pct    DECTEXT NOT NULL,
    sale_rate      DECTEXT,
    active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version        INTEGER NOT NULL DEFAULT 0,
    sync_state     TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at     TEXT,
    updated_at     TEXT
);

CREATE TABLE employee (
    id             TEXT PRIMARY KEY,
    employee_code  TEXT UNIQUE,
    name           TEXT NOT NULL CHECK (length(trim(name)) > 0),
    father_name    TEXT,
    cnic           TEXT,
    phone          TEXT,
    address        TEXT,
    job            TEXT NOT NULL,
    pay_type       TEXT NOT NULL CHECK (pay_type IN ('Monthly salary', 'Per pick', 'Per meter', 'Daily')),
    joining_date   TEXT,
    leaving_date   TEXT,
    linked_user_id TEXT,
    active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version        INTEGER NOT NULL DEFAULT 0,
    sync_state     TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at     TEXT,
    updated_at     TEXT
);

-- pay rates apart (PERM-E3): the server sends these only to roles that may view salaries. id = employee id
CREATE TABLE employee_pay (
    id   TEXT PRIMARY KEY,
    rate DECTEXT NOT NULL CHECK (CAST(rate AS REAL) >= 0)
);

CREATE TABLE loom (
    id                TEXT PRIMARY KEY,
    loom_no           TEXT NOT NULL CHECK (length(trim(loom_no)) > 0),
    loom_type         TEXT NOT NULL CHECK (loom_type IN ('Normal Power Loom', 'Automatic Loom', 'Air Jet')),
    width_in          DECTEXT NOT NULL CHECK (CAST(width_in AS REAL) > 0),
    rpm               DECTEXT NOT NULL CHECK (CAST(rpm AS REAL) > 0),
    hall              TEXT,
    default_weaver_id TEXT,
    efficiency_target DECTEXT,
    active            INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version           INTEGER NOT NULL DEFAULT 0,
    sync_state        TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at        TEXT,
    updated_at        TEXT
);

CREATE TABLE expense_head (
    id              TEXT PRIMARY KEY,
    name            TEXT NOT NULL CHECK (length(trim(name)) > 0),
    cost_group      TEXT NOT NULL CHECK (cost_group IN ('Fixed', 'Variable')),
    include_in_cost INTEGER NOT NULL DEFAULT 1 CHECK (include_in_cost IN (0, 1)),
    active          INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version         INTEGER NOT NULL DEFAULT 0,
    sync_state      TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at      TEXT,
    updated_at      TEXT
);

-- the PRD starting list (Part 8 §5.8), with the same ids on the server
INSERT INTO expense_head (id, name, cost_group, include_in_cost, active, version, sync_state) VALUES
    ('8be95ec0-c90e-e6d8-dad8-6045e32aee2e', 'Electricity', 'Variable', 1, 1, 1, 'synced'),
    ('95132b1c-df6d-6fb0-d964-f553f15a6512', 'Gas', 'Variable', 1, 1, 1, 'synced'),
    ('a78c520d-6b6f-e437-919a-d4f850423278', 'Generator diesel', 'Variable', 1, 1, 1, 'synced'),
    ('0e415e34-cba2-2713-b9c8-d59a884e20bc', 'Rent', 'Fixed', 1, 1, 1, 'synced'),
    ('4a5fb290-7af3-acdd-be59-7d99aaf716fc', 'Repairs and spare parts', 'Variable', 1, 1, 1, 'synced'),
    ('c57f1ad3-0b52-2797-46c2-8a1686bd906d', 'Starch / chemicals', 'Variable', 1, 1, 1, 'synced'),
    ('0d3785c1-f021-02ea-7801-7411d942270f', 'Transport and freight', 'Variable', 1, 1, 1, 'synced'),
    ('7c0975e1-7064-07a3-4792-00c2c7d8ad91', 'Loading / unloading labour', 'Variable', 1, 1, 1, 'synced'),
    ('4e884c4c-203f-1882-cee5-a38944bab845', 'Tea and mess', 'Variable', 1, 1, 1, 'synced'),
    ('0699c82d-5f96-8a16-412e-95a4c8e29849', 'Telephone and internet', 'Fixed', 1, 1, 1, 'synced'),
    ('c5547b3f-e2a8-21db-a474-564b00be44de', 'Office and stationery', 'Variable', 1, 1, 1, 'synced'),
    ('b0f730b5-09e8-9659-c8c1-e86b06b87498', 'Bank charges', 'Variable', 1, 1, 1, 'synced'),
    ('22d38e1d-16d4-7b23-889d-823e7e19b8ec', 'Taxes and fees', 'Fixed', 1, 1, 1, 'synced'),
    ('7fc597c8-da30-f60f-57bd-f7ebc59a295a', 'Staff salaries', 'Fixed', 1, 1, 1, 'synced'),
    ('644dd115-7f2e-7b58-4bb0-9aa81a5ec98a', 'Weaver wages', 'Variable', 1, 1, 1, 'synced'),
    ('0e8043ff-d515-93a3-c25f-c7797f290815', 'Other', 'Variable', 1, 1, 1, 'synced');

ALTER TABLE account ADD COLUMN bank TEXT;
ALTER TABLE account ADD COLUMN account_no TEXT;
ALTER TABLE account ADD COLUMN iban TEXT;

-- The opening balance (BR-81). The server writes the permanent ledger lines. While the party row is this PC's
-- own or agrees with the server (pending, synced) its line comes from the row, so it exists with the Save and
-- is never counted twice. A refused change shows the downloaded server lines instead.
-- Amounts read from this view come back as text (SQLite drops the column type in a UNION): total with dsum(),
-- and pass single values through to_decimal().
DROP VIEW ledger_line_live;
CREATE VIEW ledger_line_live AS
SELECT * FROM ledger_line
WHERE (client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND (source_type <> 'opening' OR source_id NOT IN (SELECT id FROM party WHERE sync_state IN ('pending', 'synced')))
UNION ALL
SELECT 'opening:' || id, opening_date, id,
       CASE opening_side WHEN 'they_owe' THEN opening_balance ELSE '0' END,
       CASE opening_side WHEN 'we_owe' THEN opening_balance ELSE '0' END,
       'opening', id, 'OPENING', 1, NULL, NULL, created_at, NULL
FROM party
WHERE sync_state IN ('pending', 'synced') AND CAST(opening_balance AS REAL) > 0;
