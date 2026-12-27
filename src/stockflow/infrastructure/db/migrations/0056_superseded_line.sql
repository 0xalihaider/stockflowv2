-- SYNC-02, SYNC-03: a line the server worked out differently stays in the book and is no longer counted.
CREATE TABLE superseded_line (id TEXT PRIMARY KEY);

DROP VIEW stock_movement_counted;
CREATE VIEW stock_movement_counted AS
SELECT * FROM stock_movement
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND id NOT IN (SELECT id FROM superseded_line);
DROP VIEW ledger_line_counted;
CREATE VIEW ledger_line_counted AS
SELECT * FROM ledger_line
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND id NOT IN (SELECT id FROM superseded_line);
DROP VIEW cash_line_counted;
CREATE VIEW cash_line_counted AS
SELECT * FROM cash_line
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND id NOT IN (SELECT id FROM superseded_line);
DROP VIEW worker_line_counted;
CREATE VIEW worker_line_counted AS
SELECT * FROM worker_line
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND id NOT IN (SELECT id FROM superseded_line);
DROP VIEW bill_allocation_counted;
CREATE VIEW bill_allocation_counted AS
SELECT * FROM bill_allocation
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND id NOT IN (SELECT id FROM superseded_line);
DROP VIEW bill_live;
CREATE VIEW bill_live AS
SELECT * FROM bill
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND id NOT IN (SELECT id FROM superseded_line);
