-- OP-09 to OP-12 (PRD v3 Part 6 §2.6, §2.7; BR-33, BR-34, INV-11, CC-09): Beam Transfer and Bana Issue to Loom.
-- A transfer moves the loom link of a load; bana issued counts from Daily Production and Bana Issue alike.
DROP VIEW beam_load;
CREATE VIEW beam_load AS
SELECT d.id, d.doc_no, d.doc_date, coalesce(t.data ->> 'to_loom_id', d.data ->> 'loom_id') AS loom_id,
       d.data ->> 'beam_id' AS beam_id, d.data ->> 'fitter_id' AS fitter_id,
       (SELECT f.doc_date FROM document_live f WHERE f.doc_type = 'beam_finish' AND f.data ->> 'load_id' = d.id)
       AS finished_on,
       coalesce(t.doc_date, d.doc_date) AS since,  -- on this loom since
       t.id AS transfer_id
FROM document_live AS d
LEFT JOIN document_live AS t ON t.id = (
    SELECT x.id FROM document_live AS x WHERE x.doc_type = 'beam_transfer' AND x.data ->> 'load_id' = d.id
    ORDER BY x.doc_date DESC, x.created_at DESC LIMIT 1)
WHERE d.doc_type = 'beam_loading';

CREATE VIEW bana_issued AS
SELECT d.id, d.doc_date, d.data ->> 'load_id' AS load_id, d.data ->> 'bana_lot_id' AS lot_id,
       d.data ->> 'bana_lbs' AS lbs
FROM document_live AS d WHERE d.doc_type IN ('production', 'bana_issue');
