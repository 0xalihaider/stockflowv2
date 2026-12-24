-- P6R-11 (PRD Part 6 §2.3, CC-04): a beam links to every yarn lot of its sizing order.
DROP VIEW beam;
CREATE VIEW beam AS
SELECT b.value ->> 'id' AS id, b.value ->> 'beam_no' AS beam_no, b.value ->> 'ends' AS ends,
       b.value ->> 'length' AS length, b.value ->> 'weight' AS weight, b.value ->> 'yarn_lbs' AS yarn_lbs,
       d.data ->> 'quality_id' AS quality_id, d.data ->> 'count' AS count, d.data ->> 'lot_id' AS lot_id,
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
WHERE d.doc_type IN ('sizing_output', 'client_beams');
