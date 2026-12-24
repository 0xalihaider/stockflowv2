-- 0048 (OP-01, PRD v3 Part 6 §2.2, FIN-20): the `purchase_return` ledger and allocation source type of the Yarn
-- Purchase Return. SQLite cannot widen a CHECK, so both tables are rebuilt with every row kept, as in 0023.
DROP VIEW ledger_line_live;
DROP VIEW ledger_line_counted;
DROP VIEW bill_allocation_live;
DROP VIEW bill_allocation_counted;

CREATE TABLE ledger_line_v4 (
    id             TEXT PRIMARY KEY NOT NULL,
    entry_date     TEXT NOT NULL,
    party_id       TEXT NOT NULL,
    debit          DECTEXT NOT NULL,
    credit         DECTEXT NOT NULL,
    source_type    TEXT NOT NULL CHECK (source_type IN ('bora', 'sizing_bill', 'purchase_bill', 'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return', 'cheque_bounce', 'manual', 'opening', 'debit_note', 'purchase_return')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id    TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT,                    -- the local save; NULL = downloaded
    CHECK (CAST(debit AS REAL) >= 0 AND CAST(credit AS REAL) >= 0
           AND (CAST(debit AS REAL) > 0) <> (CAST(credit AS REAL) > 0))     -- one side only
);
INSERT INTO ledger_line_v4 SELECT * FROM ledger_line;
DROP TABLE ledger_line;
ALTER TABLE ledger_line_v4 RENAME TO ledger_line;
CREATE INDEX ledger_line_party ON ledger_line (party_id, entry_date);
CREATE INDEX ledger_line_source ON ledger_line (source_id);
CREATE TRIGGER ledger_line_no_update BEFORE UPDATE ON ledger_line
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;
CREATE TRIGGER ledger_line_no_delete BEFORE DELETE ON ledger_line
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;
CREATE TRIGGER ledger_line_no_replace BEFORE INSERT ON ledger_line
WHEN EXISTS (SELECT 1 FROM ledger_line WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;

CREATE TABLE bill_allocation_v4 (
    id             TEXT PRIMARY KEY NOT NULL,
    bill_id        TEXT NOT NULL,
    amount         DECTEXT NOT NULL CHECK (CAST(amount AS REAL) <> 0),     -- negative undoes
    entry_date     TEXT NOT NULL,
    source_type    TEXT NOT NULL CHECK (source_type IN ('payment', 'receipt', 'sales_return', 'advance', 'debit_note', 'purchase_return')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id    TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
INSERT INTO bill_allocation_v4 SELECT * FROM bill_allocation;
DROP TABLE bill_allocation;
ALTER TABLE bill_allocation_v4 RENAME TO bill_allocation;
CREATE INDEX bill_allocation_bill ON bill_allocation (bill_id);
CREATE INDEX bill_allocation_source ON bill_allocation (source_id);
CREATE TRIGGER bill_allocation_no_update BEFORE UPDATE ON bill_allocation
BEGIN SELECT RAISE(ABORT, 'allocations are append-only'); END;
CREATE TRIGGER bill_allocation_no_delete BEFORE DELETE ON bill_allocation
BEGIN SELECT RAISE(ABORT, 'allocations are append-only'); END;
CREATE TRIGGER bill_allocation_no_replace BEFORE INSERT ON bill_allocation
WHEN EXISTS (SELECT 1 FROM bill_allocation WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'allocations are append-only'); END;

CREATE VIEW ledger_line_counted AS
SELECT * FROM ledger_line WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW ledger_line_live AS
SELECT * FROM ledger_line_counted
WHERE (reverses_id IS NULL OR reverses_id IN (SELECT id FROM ledger_line_counted))
  AND (source_type <> 'opening' OR source_id NOT IN (SELECT id FROM party WHERE sync_state IN ('pending', 'synced')))
UNION ALL
SELECT 'opening:' || id, opening_date, id,
       CASE opening_side WHEN 'they_owe' THEN opening_balance ELSE '0' END,
       CASE opening_side WHEN 'we_owe' THEN opening_balance ELSE '0' END,
       'opening', id, 'OPENING', 1, NULL, NULL, created_at, NULL
FROM party
WHERE sync_state IN ('pending', 'synced') AND CAST(opening_balance AS REAL) > 0;

CREATE VIEW bill_allocation_counted AS
SELECT * FROM bill_allocation WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW bill_allocation_live AS
SELECT * FROM bill_allocation_counted WHERE reverses_id IS NULL OR reverses_id IN (SELECT id FROM bill_allocation_counted);
