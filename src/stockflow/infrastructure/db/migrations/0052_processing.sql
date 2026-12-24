-- 0052 (PC-01, PRD v3 Part 7 §7.0; BR-60, INV-14, INV-15): processed-lot identity. Printed (PL-), packed (PK-) and
-- fent lots are made by the entries that bring cloth back (Receive from Processing, In-house Packing, Unpack), which
-- keep them in data.lots, as Bora Entry keeps yarn lots. `sources` is a JSON list of {"than_id": …} or
-- {"printed_lot_id": …} or {"packed_lot_id": …}, each with its meters: services/ops/processing.py walks it back.
-- The stock places and item columns exist since 0020.
CREATE VIEW processed_lot AS
SELECT l.value ->> 'id' AS id, l.value ->> 'lot_no' AS lot_no,
       l.value ->> 'kind' AS kind,                    -- printed, packed or fent
       l.value ->> 'quality_id' AS quality_id, l.value ->> 'design_id' AS design_id,
       l.value ->> 'colour_way' AS colour_way, l.value ->> 'grade' AS grade, l.value ->> 'owner' AS owner,
       l.value ->> 'owner_party_id' AS owner_party_id, l.value ->> 'order_id' AS order_id,
       l.value ->> 'quantity' AS quantity, l.value ->> 'unit' AS unit,
       l.value ->> 'cost_per_unit' AS cost_per_unit, l.value -> 'sources' AS sources,
       d.id AS doc_id, d.doc_no, d.doc_date
FROM document_live AS d, json_each(d.data, '$.lots') AS l
WHERE d.doc_type IN ('process_receipt', 'inhouse_packing', 'unpack');
