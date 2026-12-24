-- 0021 (P6R-05; BR-01, FIN-60, F-41, PD-47): the Worker Ledger, the fourth book. Append-only.
-- `amount` is signed by its effect: positive = we owe the worker more. Balance = dsum(amount), never stored.

CREATE TABLE worker_line (
    id             TEXT PRIMARY KEY NOT NULL,
    entry_date     TEXT NOT NULL,
    employee_id    TEXT NOT NULL,
    kind           TEXT NOT NULL CHECK (kind IN ('opening', 'earned', 'adjustment', 'advance', 'loan', 'paid', 'deduction', 'write_off')),
    amount         DECTEXT NOT NULL,
    source_type    TEXT NOT NULL CHECK (length(source_type) > 0),
    source_id      TEXT NOT NULL,
    source_no      TEXT NOT NULL,
    source_version INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id    TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT,                   -- the local save; NULL = downloaded
    -- earned and write-off add, advance, loan, paid and deduction subtract; a reversal is the other way round
    CHECK (CAST(amount AS REAL) <> 0 AND (kind IN ('opening', 'adjustment')
           OR (CAST(amount AS REAL) > 0) = ((kind IN ('earned', 'write_off')) = (reverses_id IS NULL))))
);
CREATE INDEX worker_line_employee ON worker_line (employee_id, entry_date);
CREATE INDEX worker_line_source ON worker_line (source_id);
CREATE TRIGGER worker_line_no_update BEFORE UPDATE ON worker_line
BEGIN SELECT RAISE(ABORT, 'worker lines are append-only'); END;
CREATE TRIGGER worker_line_no_delete BEFORE DELETE ON worker_line
BEGIN SELECT RAISE(ABORT, 'worker lines are append-only'); END;
CREATE TRIGGER worker_line_no_replace BEFORE INSERT ON worker_line
WHEN EXISTS (SELECT 1 FROM worker_line WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'worker lines are append-only'); END;

-- as the other books (0019): refused entries do not count, lines the server holds always do
CREATE VIEW worker_line_counted AS
SELECT * FROM worker_line WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW worker_line_live AS
SELECT * FROM worker_line_counted WHERE reverses_id IS NULL OR reverses_id IN (SELECT id FROM worker_line_counted);
