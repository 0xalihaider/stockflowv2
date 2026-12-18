-- 0013: bills (we owe) and invoices (they owe us), and what has been paid on them (FIN-04, FIN-05).
-- Paid, Balance and Status are worked out from allocations. Append-only: an edit voids a bill and writes another.

CREATE TABLE bill (
    id             TEXT PRIMARY KEY NOT NULL,
    direction      TEXT NOT NULL CHECK (direction IN ('payable', 'receivable')),
    party_id       TEXT NOT NULL,
    bill_no        TEXT NOT NULL,
    bill_date      TEXT NOT NULL,
    due_date       TEXT NOT NULL,
    total          DECTEXT NOT NULL CHECK (CAST(total AS REAL) > 0),
    source_type    TEXT NOT NULL CHECK (source_type IN ('bora', 'sizing_out', 'purchase', 'expense', 'sales_invoice', 'job_work_delivery', 'waste_sale')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
CREATE INDEX bill_party ON bill (party_id, bill_date);
CREATE INDEX bill_source ON bill (source_id);
CREATE TRIGGER bill_no_update BEFORE UPDATE ON bill
BEGIN SELECT RAISE(ABORT, 'bills are append-only'); END;
CREATE TRIGGER bill_no_delete BEFORE DELETE ON bill
BEGIN SELECT RAISE(ABORT, 'bills are append-only'); END;
CREATE TRIGGER bill_no_replace BEFORE INSERT ON bill
WHEN EXISTS (SELECT 1 FROM bill WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'bills are append-only'); END;

CREATE TABLE bill_void (
    id             TEXT PRIMARY KEY NOT NULL,
    bill_id        TEXT NOT NULL,
    void_date      TEXT NOT NULL,
    reason         TEXT NOT NULL,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
CREATE INDEX bill_void_bill ON bill_void (bill_id);
CREATE TRIGGER bill_void_no_update BEFORE UPDATE ON bill_void
BEGIN SELECT RAISE(ABORT, 'bill cancellations are append-only'); END;
CREATE TRIGGER bill_void_no_delete BEFORE DELETE ON bill_void
BEGIN SELECT RAISE(ABORT, 'bill cancellations are append-only'); END;
CREATE TRIGGER bill_void_no_replace BEFORE INSERT ON bill_void
WHEN EXISTS (SELECT 1 FROM bill_void WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'bill cancellations are append-only'); END;

CREATE TABLE bill_allocation (
    id             TEXT PRIMARY KEY NOT NULL,
    bill_id        TEXT NOT NULL,
    amount         DECTEXT NOT NULL CHECK (CAST(amount AS REAL) <> 0),     -- negative undoes
    entry_date     TEXT NOT NULL,
    source_type    TEXT NOT NULL CHECK (source_type IN ('payment', 'receipt', 'sales_return', 'advance')),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id    TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
CREATE INDEX bill_allocation_bill ON bill_allocation (bill_id);
CREATE INDEX bill_allocation_source ON bill_allocation (source_id);
CREATE TRIGGER bill_allocation_no_update BEFORE UPDATE ON bill_allocation
BEGIN SELECT RAISE(ABORT, 'allocations are append-only'); END;
CREATE TRIGGER bill_allocation_no_delete BEFORE DELETE ON bill_allocation
BEGIN SELECT RAISE(ABORT, 'allocations are append-only'); END;
CREATE TRIGGER bill_allocation_no_replace BEFORE INSERT ON bill_allocation
WHEN EXISTS (SELECT 1 FROM bill_allocation WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'allocations are append-only'); END;
