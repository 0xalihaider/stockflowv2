-- 0035: who last changed an entry, for "changed by X at time" (CC-69, SYNC-26). Null on older rows.
ALTER TABLE document ADD COLUMN updated_by_name TEXT;
