-- P6R-16 (PRD v3 Part 6 §2.6, CC-10): a reusable beam-end lot comes from Beam Finished, so yarn_lot reads it too.
DROP VIEW yarn_lot;
CREATE VIEW yarn_lot AS
SELECT l.value ->> 'id' AS id, l.value ->> 'lot_no' AS lot_no, l.value ->> 'yarn_type' AS yarn_type,
       l.value ->> 'count' AS count, l.value ->> 'use' AS use, l.value ->> 'bags' AS bags,
       l.value ->> 'lbs_per_bag' AS lbs_per_bag, l.value ->> 'total_lbs' AS total_lbs,
       l.value ->> 'rate_per_10' AS rate_per_10, l.value ->> 'cost_per_lb' AS cost_per_lb, d.data ->> 'owner' AS owner,
       d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'order_id' AS order_id,
       d.id AS doc_id, d.doc_no, d.doc_date
FROM document_live AS d, json_each(d.data, '$.lines') AS l WHERE d.doc_type IN ('bora_entry', 'beam_finish');
