-- 0019 (ADR-0003): every operations and finance document, and what is derived from them.

CREATE TABLE document (
    id            TEXT PRIMARY KEY NOT NULL,
    doc_type      TEXT NOT NULL,
    doc_no        TEXT NOT NULL,
    doc_date      TEXT NOT NULL,
    party_id      TEXT,
    data          TEXT NOT NULL CHECK (json_valid(data)),
    uses          TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(uses)),
    creates       TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(creates)),
    parent_id     TEXT,                    -- a payment made with another entry (Paid Now)
    status        TEXT NOT NULL DEFAULT 'active' CHECK (status IN ('active', 'cancelled')),
    cancel_reason TEXT,
    version       INTEGER NOT NULL DEFAULT 0,
    sync_state    TEXT NOT NULL DEFAULT 'pending'
                  CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_by    TEXT,
    created_at    TEXT NOT NULL,
    updated_at    TEXT NOT NULL
);
CREATE INDEX document_type_date ON document (doc_type, doc_date, doc_no);
CREATE INDEX document_parent ON document (parent_id);

-- active, and not a new entry the server refused
CREATE VIEW document_live AS
SELECT * FROM document
WHERE status = 'active' AND NOT (version = 0 AND sync_state IN ('rejected', 'conflict'));

-- a local line the server is known to hold always counts, whatever happened to the local save
CREATE TABLE confirmed_line (id TEXT PRIMARY KEY NOT NULL);

DROP VIEW stock_movement_live;
CREATE VIEW stock_movement_counted AS
SELECT * FROM stock_movement WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW stock_movement_live AS
SELECT * FROM stock_movement_counted WHERE reverses_id IS NULL OR reverses_id IN (SELECT id FROM stock_movement_counted);
DROP VIEW cash_line_live;
CREATE VIEW cash_line_counted AS
SELECT * FROM cash_line WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW cash_line_live AS
SELECT * FROM cash_line_counted WHERE reverses_id IS NULL OR reverses_id IN (SELECT id FROM cash_line_counted);
DROP VIEW bill_live;
CREATE VIEW bill_live AS
SELECT * FROM bill WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
DROP VIEW bill_void_live;
CREATE VIEW bill_void_live AS
SELECT * FROM bill_void WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
DROP VIEW bill_allocation_live;
CREATE VIEW bill_allocation_counted AS
SELECT * FROM bill_allocation WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW bill_allocation_live AS
SELECT * FROM bill_allocation_counted WHERE reverses_id IS NULL OR reverses_id IN (SELECT id FROM bill_allocation_counted);
DROP VIEW gatepass_live;
CREATE VIEW gatepass_live AS
SELECT * FROM gatepass WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
-- a return recorded by an entry that was later cancelled does not count
DROP VIEW gatepass_event_live;
CREATE VIEW gatepass_event_live AS
SELECT * FROM gatepass_event AS e
WHERE (client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
       OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc))
  AND (kind <> 'returned' OR source_id IS NULL
       OR source_id NOT IN (SELECT id FROM document WHERE status = 'cancelled'));
DROP VIEW ledger_line_live;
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

-- derived records -------------------------------------------------------------
CREATE VIEW yarn_lot AS
SELECT l.value ->> 'id' AS id, l.value ->> 'lot_no' AS lot_no, l.value ->> 'yarn_type' AS yarn_type,
       l.value ->> 'count' AS count, l.value ->> 'use' AS use, l.value ->> 'bags' AS bags,
       l.value ->> 'lbs_per_bag' AS lbs_per_bag, l.value ->> 'total_lbs' AS total_lbs,
       l.value ->> 'rate_per_10' AS rate_per_10, d.data ->> 'owner' AS owner,
       d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'order_id' AS order_id,
       d.id AS doc_id, d.doc_no, d.doc_date
FROM document_live AS d, json_each(d.data, '$.lines') AS l WHERE d.doc_type = 'bora_entry';

CREATE VIEW sizing_order AS
SELECT d.id, d.doc_no, d.doc_date, d.party_id, d.data ->> 'lot_id' AS lot_id, d.data ->> 'weight' AS weight,
       d.data ->> 'quality_id' AS quality_id, d.data ->> 'ends' AS ends, d.data ->> 'beam_length' AS beam_length,
       d.data ->> 'beams' AS beams, d.data ->> 'rate' AS rate, d.data ->> 'rate_basis' AS rate_basis,
       d.data ->> 'owner' AS owner, d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'order_id' AS order_id,
       CASE WHEN EXISTS (SELECT 1 FROM document_live o WHERE o.doc_type = 'sizing_output'
                         AND o.data ->> 'input_id' = d.id AND o.data ->> 'close' = 1) THEN 'Closed'
            WHEN EXISTS (SELECT 1 FROM document_live o WHERE o.doc_type = 'sizing_output'
                         AND o.data ->> 'input_id' = d.id) THEN 'Partly received'
            ELSE 'Open' END AS status
FROM document_live AS d WHERE d.doc_type = 'sizing_input';

CREATE VIEW beam_load AS
SELECT d.id, d.doc_no, d.doc_date, d.data ->> 'loom_id' AS loom_id, d.data ->> 'beam_id' AS beam_id,
       d.data ->> 'fitter_id' AS fitter_id,
       (SELECT f.doc_date FROM document_live f WHERE f.doc_type = 'beam_finish' AND f.data ->> 'load_id' = d.id)
       AS finished_on
FROM document_live AS d WHERE d.doc_type = 'beam_loading';

CREATE VIEW beam AS
SELECT b.value ->> 'id' AS id, b.value ->> 'beam_no' AS beam_no, b.value ->> 'ends' AS ends,
       b.value ->> 'length' AS length, b.value ->> 'weight' AS weight, b.value ->> 'yarn_lbs' AS yarn_lbs,
       d.data ->> 'quality_id' AS quality_id, d.data ->> 'count' AS count, d.data ->> 'lot_id' AS lot_id,
       d.data ->> 'owner' AS owner, d.data ->> 'owner_party_id' AS owner_party_id,
       d.data ->> 'order_id' AS order_id, d.id AS doc_id, d.doc_date,
       CASE WHEN EXISTS (SELECT 1 FROM beam_load l WHERE l.beam_id = b.value ->> 'id' AND l.finished_on IS NOT NULL)
                THEN 'Finished'
            WHEN EXISTS (SELECT 1 FROM beam_load l WHERE l.beam_id = b.value ->> 'id') THEN 'On loom'
            ELSE 'Ready' END AS status
FROM document_live AS d, json_each(d.data, '$.beams_in') AS b
WHERE d.doc_type IN ('sizing_output', 'client_beams');

CREATE VIEW production_row AS
SELECT d.id, d.doc_no, d.doc_date, d.data ->> 'shift' AS shift, d.data ->> 'hours' AS hours,
       d.data ->> 'loom_id' AS loom_id, d.data ->> 'load_id' AS load_id, d.data ->> 'beam_id' AS beam_id,
       d.data ->> 'weaver_id' AS weaver_id, d.data ->> 'meters' AS meters, d.data ->> 'bana_lot_id' AS bana_lot_id,
       d.data ->> 'bana_lbs' AS bana_lbs, d.data ->> 'stop_min' AS stop_min, d.data ->> 'stop_reason' AS stop_reason
FROM document_live AS d WHERE d.doc_type = 'production';

CREATE VIEW than AS
SELECT d.id, d.doc_no AS than_no, d.doc_date, d.data ->> 'loom_id' AS loom_id, d.data ->> 'load_id' AS load_id,
       d.data ->> 'beam_id' AS beam_id, d.data ->> 'quality_id' AS quality_id, d.data ->> 'meters' AS meters,
       d.data ->> 'grade' AS grade, d.data ->> 'weight_kg' AS weight_kg, d.data ->> 'owner' AS owner,
       d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'tana_lot_id' AS tana_lot_id,
       d.data -> 'bana_lot_ids' AS bana_lot_ids
FROM document_live AS d WHERE d.doc_type = 'doffing';

CREATE VIEW job_order AS
SELECT d.id, d.doc_no, d.doc_date, d.party_id, d.data ->> 'quality_id' AS quality_id,
       d.data ->> 'meters' AS meters, d.data ->> 'rate' AS rate, d.data ->> 'wastage_pct' AS wastage_pct
FROM document_live AS d WHERE d.doc_type = 'job_order';
