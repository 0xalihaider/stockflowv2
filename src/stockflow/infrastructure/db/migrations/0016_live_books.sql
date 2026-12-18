-- 0016: a refused or cancelled entry does not count until it is resolved (SYNC-24, ADR-0002). Nothing is removed:
-- totals read the *_live views. Also left out: unsent entries that depend on a refused one. A resent entry
-- follows its replacement, so it counts again.

CREATE VIEW refused_doc AS
WITH RECURSIVE
latest(start, doc) AS (
    SELECT client_doc_id, client_doc_id FROM outbox
    UNION ALL
    SELECT l.start, o.replaced_by FROM latest AS l JOIN outbox AS o ON o.client_doc_id = l.doc
    WHERE o.replaced_by IS NOT NULL
),
bad(client_doc_id) AS (
    SELECT l.start FROM latest AS l JOIN outbox AS o ON o.client_doc_id = l.doc
    WHERE o.replaced_by IS NULL AND o.status IN ('rejected', 'conflict', 'cancelled')
    UNION
    SELECT o.client_doc_id FROM bad, outbox AS o, json_each(o.depends_on) AS needed
    WHERE needed.value = bad.client_doc_id AND o.status IN ('pending', 'retry')
)
SELECT client_doc_id FROM bad;

CREATE VIEW stock_movement_live AS
SELECT * FROM stock_movement WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW ledger_line_live AS
SELECT * FROM ledger_line WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW cash_line_live AS
SELECT * FROM cash_line WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW bill_live AS
SELECT * FROM bill WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW bill_void_live AS
SELECT * FROM bill_void WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW bill_allocation_live AS
SELECT * FROM bill_allocation WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW gatepass_live AS
SELECT * FROM gatepass WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);

CREATE VIEW gatepass_event_live AS
SELECT * FROM gatepass_event WHERE client_doc_id IS NULL OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
