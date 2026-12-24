-- 0053 (PC-06, PC-07, PRD v3 Part 7 §3.2; BR-63, FIN-21): the `process_receipt` bill source and the `process_bill` ledger
-- source type of Receive from Processing (SQLite cannot widen a CHECK: both tables are rebuilt with every row kept),
-- and the cost of a closed issue on its processed lots.
DROP VIEW ledger_line_live;
DROP VIEW ledger_line_counted;
DROP VIEW bill_live;
DROP VIEW processed_lot;

CREATE TABLE ledger_line_v5 (
    id             TEXT PRIMARY KEY NOT NULL,
    entry_date     TEXT NOT NULL,
    party_id       TEXT NOT NULL,
    debit          DECTEXT NOT NULL,
    credit         DECTEXT NOT NULL,
    source_type    TEXT NOT NULL CHECK (source_type IN ('bora', 'sizing_bill', 'purchase_bill', 'expense', 'payment', 'receipt', 'sales_invoice', 'conversion_bill', 'waste_sale', 'sales_return', 'cheque_bounce', 'manual', 'opening', 'debit_note', 'purchase_return', 'process_bill')),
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
INSERT INTO ledger_line_v5 SELECT * FROM ledger_line;
DROP TABLE ledger_line;
ALTER TABLE ledger_line_v5 RENAME TO ledger_line;
CREATE INDEX ledger_line_party ON ledger_line (party_id, entry_date);
CREATE INDEX ledger_line_source ON ledger_line (source_id);
CREATE TRIGGER ledger_line_no_update BEFORE UPDATE ON ledger_line
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;
CREATE TRIGGER ledger_line_no_delete BEFORE DELETE ON ledger_line
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;
CREATE TRIGGER ledger_line_no_replace BEFORE INSERT ON ledger_line
WHEN EXISTS (SELECT 1 FROM ledger_line WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'ledger lines are append-only'); END;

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

CREATE TABLE bill_v2 (
    id             TEXT PRIMARY KEY NOT NULL,
    direction      TEXT NOT NULL CHECK (direction IN ('payable', 'receivable')),
    party_id       TEXT NOT NULL,
    bill_no        TEXT NOT NULL,
    bill_date      TEXT NOT NULL,
    due_date       TEXT NOT NULL,
    total          DECTEXT NOT NULL CHECK (CAST(total AS REAL) > 0),
    source_type    TEXT NOT NULL CHECK (source_type IN ('bora', 'sizing_out', 'purchase', 'expense', 'sales_invoice', 'job_work_delivery', 'waste_sale', 'process_receipt')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
INSERT INTO bill_v2 SELECT * FROM bill;
DROP TABLE bill;
ALTER TABLE bill_v2 RENAME TO bill;
CREATE INDEX bill_party ON bill (party_id, bill_date);
CREATE INDEX bill_source ON bill (source_id);
CREATE TRIGGER bill_no_update BEFORE UPDATE ON bill
BEGIN SELECT RAISE(ABORT, 'bills are append-only'); END;
CREATE TRIGGER bill_no_delete BEFORE DELETE ON bill
BEGIN SELECT RAISE(ABORT, 'bills are append-only'); END;
CREATE TRIGGER bill_no_replace BEFORE INSERT ON bill
WHEN EXISTS (SELECT 1 FROM bill WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'bills are append-only'); END;

CREATE VIEW bill_live AS
SELECT * FROM bill WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW processed_lot AS
SELECT l.value ->> 'id' AS id, l.value ->> 'lot_no' AS lot_no,
       l.value ->> 'kind' AS kind,                    -- printed, packed or fent
       l.value ->> 'quality_id' AS quality_id, l.value ->> 'design_id' AS design_id,
       l.value ->> 'colour_way' AS colour_way, l.value ->> 'grade' AS grade, l.value ->> 'owner' AS owner,
       l.value ->> 'owner_party_id' AS owner_party_id, l.value ->> 'order_id' AS order_id,
       l.value ->> 'quantity' AS quantity, l.value ->> 'unit' AS unit,
       -- a closed issue has one cost for all its lots (F-46), known only to the receipt that closed it
       coalesce((SELECT c.data ->> CASE l.value ->> 'kind' WHEN 'fent' THEN 'issue_cost_per_meter'
                                                          ELSE 'issue_cost_per_unit' END
                 FROM document_live AS c
                 WHERE c.doc_type = 'process_receipt' AND c.data ->> 'issue_id' = d.data ->> 'issue_id'
                   AND c.data ->> 'close' = 1), l.value ->> 'cost_per_unit') AS cost_per_unit, l.value -> 'sources' AS sources,
       d.id AS doc_id, d.doc_no, d.doc_date
FROM document_live AS d, json_each(d.data, '$.lots') AS l
WHERE d.doc_type IN ('process_receipt', 'inhouse_packing', 'unpack');
