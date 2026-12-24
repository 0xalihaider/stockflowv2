-- 0037 (MS-01, PRD v3 Part 12 §8.1): a default rate per type and several delivery addresses. default_rate stays
-- as the sizing rate per beam.

ALTER TABLE party ADD COLUMN rate_grey_m DECTEXT CHECK (CAST(rate_grey_m AS REAL) >= 0);
ALTER TABLE party ADD COLUMN rate_printed_m DECTEXT CHECK (CAST(rate_printed_m AS REAL) >= 0);
ALTER TABLE party ADD COLUMN rate_packed_m DECTEXT CHECK (CAST(rate_packed_m AS REAL) >= 0);
ALTER TABLE party ADD COLUMN rate_printing_m DECTEXT CHECK (CAST(rate_printing_m AS REAL) >= 0);
ALTER TABLE party ADD COLUMN rate_packing_pc DECTEXT CHECK (CAST(rate_packing_pc AS REAL) >= 0);
ALTER TABLE party ADD COLUMN rate_conversion_pick DECTEXT CHECK (CAST(rate_conversion_pick AS REAL) >= 0);
ALTER TABLE party ADD COLUMN delivery_addresses TEXT NOT NULL DEFAULT '[]' CHECK (json_valid(delivery_addresses));
