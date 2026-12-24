-- 0055 (IV-16; BR-47, INV-17): opening entries make yarn lots, beams, thans and processed lots like any other.
DROP VIEW yarn_lot;
CREATE VIEW yarn_lot AS
SELECT l.value ->> 'id' AS id, l.value ->> 'lot_no' AS lot_no, l.value ->> 'yarn_type' AS yarn_type,
       l.value ->> 'count' AS count, l.value ->> 'use' AS use, l.value ->> 'bags' AS bags,
       l.value ->> 'lbs_per_bag' AS lbs_per_bag, l.value ->> 'total_lbs' AS total_lbs,
       l.value ->> 'rate_per_10' AS rate_per_10, l.value ->> 'cost_per_lb' AS cost_per_lb, d.data ->> 'owner' AS owner,
       d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'order_id' AS order_id,
       d.id AS doc_id, d.doc_no, d.doc_date
FROM document_live AS d, json_each(d.data, '$.lines') AS l WHERE d.doc_type IN ('bora_entry', 'beam_finish', 'opening_yarn');

DROP VIEW beam;
CREATE VIEW beam AS
SELECT b.value ->> 'id' AS id, b.value ->> 'beam_no' AS beam_no, b.value ->> 'ends' AS ends,
       b.value ->> 'length' AS length, b.value ->> 'weight' AS weight, b.value ->> 'yarn_lbs' AS yarn_lbs,
       d.data ->> 'quality_id' AS quality_id, coalesce(b.value ->> 'count', d.data ->> 'count') AS count,
       d.data ->> 'lot_id' AS lot_id,
       d.data ->> 'owner' AS owner, d.data ->> 'owner_party_id' AS owner_party_id,
       d.data ->> 'order_id' AS order_id, d.id AS doc_id, d.doc_date,
       CASE WHEN d.data ->> 'lot_ids' IS NOT NULL THEN d.data -> 'lot_ids'
            WHEN d.data ->> 'lot_id' IS NOT NULL THEN json_array(d.data ->> 'lot_id')
            ELSE '[]' END AS lot_ids,
       CASE WHEN EXISTS (SELECT 1 FROM beam_load l WHERE l.beam_id = b.value ->> 'id' AND l.finished_on IS NOT NULL)
                THEN 'Finished'
            WHEN EXISTS (SELECT 1 FROM beam_load l WHERE l.beam_id = b.value ->> 'id') THEN 'On loom'
            ELSE 'Ready' END AS status
FROM document_live AS d, json_each(d.data, '$.beams_in') AS b
WHERE d.doc_type IN ('sizing_output', 'client_beams', 'direct_beam', 'opening_beams');

DROP VIEW than;
CREATE VIEW than AS
SELECT d.id, d.doc_no AS than_no, d.doc_date, d.data ->> 'loom_id' AS loom_id, d.data ->> 'load_id' AS load_id,
       d.data ->> 'beam_id' AS beam_id, d.data ->> 'quality_id' AS quality_id, d.data ->> 'meters' AS meters,
       coalesce((SELECT g.data ->> 'new_grade' FROM document_live AS g WHERE g.doc_type = 'than_tool'
                 AND g.data ->> 'tool' = 'regrade' AND g.data ->> 'than_id' = d.id
                 ORDER BY g.doc_date DESC, g.doc_no DESC LIMIT 1), d.data ->> 'grade') AS grade,
       d.data ->> 'weight_kg' AS weight_kg, d.data ->> 'owner' AS owner,
       d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'tana_lot_id' AS tana_lot_id,
       d.data -> 'bana_lot_ids' AS bana_lot_ids, d.data ->> 'prev_beam_id' AS prev_beam_id,
       d.data ->> 'cost' AS cost
FROM document_live AS d WHERE d.doc_type = 'doffing'
UNION ALL
SELECT p.value ->> 'id', p.value ->> 'than_no', p.value ->> 'doc_date', p.value ->> 'loom_id',
       p.value ->> 'load_id', p.value ->> 'beam_id', p.value ->> 'quality_id', p.value ->> 'meters',
       coalesce((SELECT g.data ->> 'new_grade' FROM document_live AS g WHERE g.doc_type = 'than_tool'
                 AND g.data ->> 'tool' = 'regrade' AND g.data ->> 'than_id' = p.value ->> 'id'
                 ORDER BY g.doc_date DESC, g.doc_no DESC LIMIT 1), p.value ->> 'grade') AS grade,
       NULL, p.value ->> 'owner', p.value ->> 'owner_party_id', p.value ->> 'tana_lot_id',
       p.value -> 'bana_lot_ids', p.value ->> 'prev_beam_id', p.value ->> 'cost'
FROM document_live AS d, json_each(d.data, '$.pieces') AS p WHERE d.doc_type IN ('than_tool', 'opening_than');

DROP VIEW processed_lot;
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
WHERE d.doc_type IN ('process_receipt', 'inhouse_packing', 'unpack', 'than_tool', 'opening_lot');
