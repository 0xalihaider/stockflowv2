-- 0012: party ledger (BR-03), cash and bank accounts and their lines (BR-04, BR-87). Lines are append-only.
-- Amounts are DECTEXT (exact text); total them with dsum(), never SUM().

CREATE TABLE ledger_line (
    id             TEXT PRIMARY KEY NOT NULL,
    entry_date     TEXT NOT NULL,
    party_id       TEXT NOT NULL,
    debit          DECTEXT NOT NULL,
    credit         DECTEXT NOT NULL,
    source_type    TEXT NOT NULL CHECK (source_type IN ('bora', 'sizing_bill', 'purchase_bill', 'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return', 'cheque_bounce', 'manual', 'opening')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id    TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
,
    CHECK (CAST(debit AS REAL) >= 0 AND CAST(credit AS REAL) >= 0
           AND (CAST(debit AS REAL) > 0) <> (CAST(credit AS REAL) > 0))     -- one side only
);
CREATE INDEX ledger_line_party ON ledger_line (party_id, entry_date);
CREATE INDEX ledger_line_source ON ledger_line (source_id);
CREATE TRIGGER ledger_line_no_update BEFORE UPDATE ON ledger_line
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;
CREATE TRIGGER ledger_line_no_delete BEFORE DELETE ON ledger_line
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;
CREATE TRIGGER ledger_line_no_replace BEFORE INSERT ON ledger_line
WHEN EXISTS (SELECT 1 FROM ledger_line WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;

-- the Masters screen (P4-17) adds to this; Current Balance is never stored
CREATE TABLE account (
    id              TEXT PRIMARY KEY NOT NULL,
    name            TEXT NOT NULL CHECK (length(trim(name)) > 0),
    type            TEXT NOT NULL CHECK (type IN ('Cash', 'Bank', 'Mobile wallet')),
    opening_balance DECTEXT NOT NULL,
    opening_date    TEXT NOT NULL,
    active          INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version         INTEGER NOT NULL DEFAULT 0,
    sync_state      TEXT NOT NULL DEFAULT 'pending'
                    CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected'))
);

CREATE TABLE cash_line (
    id             TEXT PRIMARY KEY NOT NULL,
    entry_date     TEXT NOT NULL,
    account_id     TEXT NOT NULL,
    money_in       DECTEXT NOT NULL,
    money_out      DECTEXT NOT NULL,
    party_id       TEXT,
    source_type    TEXT NOT NULL CHECK (source_type IN ('payment', 'receipt', 'expense', 'salary', 'wages', 'advance', 'transfer', 'cheque_cleared')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id    TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
,
    CHECK (CAST(money_in AS REAL) >= 0 AND CAST(money_out AS REAL) >= 0
           AND (CAST(money_in AS REAL) > 0) <> (CAST(money_out AS REAL) > 0))
);
CREATE INDEX cash_line_account ON cash_line (account_id, entry_date);
CREATE INDEX cash_line_source ON cash_line (source_id);
CREATE TRIGGER cash_line_no_update BEFORE UPDATE ON cash_line
BEGIN SELECT RAISE(ABORT, 'cash lines are append-only'); END;
CREATE TRIGGER cash_line_no_delete BEFORE DELETE ON cash_line
BEGIN SELECT RAISE(ABORT, 'cash lines are append-only'); END;
CREATE TRIGGER cash_line_no_replace BEFORE INSERT ON cash_line
WHEN EXISTS (SELECT 1 FROM cash_line WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'cash lines are append-only'); END;
