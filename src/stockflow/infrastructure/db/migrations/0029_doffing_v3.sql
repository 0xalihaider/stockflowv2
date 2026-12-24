-- P6R-15 (PRD Part 6 §2.8; CC-14): a than that crosses a beam change also links to the previous beam.
DROP VIEW than;
CREATE VIEW than AS
SELECT d.id, d.doc_no AS than_no, d.doc_date, d.data ->> 'loom_id' AS loom_id, d.data ->> 'load_id' AS load_id,
       d.data ->> 'beam_id' AS beam_id, d.data ->> 'quality_id' AS quality_id, d.data ->> 'meters' AS meters,
       d.data ->> 'grade' AS grade, d.data ->> 'weight_kg' AS weight_kg, d.data ->> 'owner' AS owner,
       d.data ->> 'owner_party_id' AS owner_party_id, d.data ->> 'tana_lot_id' AS tana_lot_id,
       d.data -> 'bana_lot_ids' AS bana_lot_ids, d.data ->> 'prev_beam_id' AS prev_beam_id
FROM document_live AS d WHERE d.doc_type = 'doffing';
