-- 0043 (PY-05, PRD v3 Part 11 §7.4): an earning keeps the quantity and the rate it was worked out from, so a later
-- change of the Rate Card never rewrites it (CC-54). Other worker lines leave both empty.
ALTER TABLE worker_line ADD COLUMN quantity DECTEXT;
ALTER TABLE worker_line ADD COLUMN rate DECTEXT;
