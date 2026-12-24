-- 0054 (IV-12; BR-45, INV-16): a than's grade is that of its last regrade, split pieces are thans, and a than
-- marked as fent is a fent lot.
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
FROM document_live AS d, json_each(d.data, '$.pieces') AS p WHERE d.doc_type = 'than_tool';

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
WHERE d.doc_type IN ('process_receipt', 'inhouse_packing', 'unpack', 'than_tool');
