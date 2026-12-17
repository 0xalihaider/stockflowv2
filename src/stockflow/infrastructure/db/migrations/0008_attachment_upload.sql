-- 0008: who attached a file (it uploads under their session, SYNC-22) and why an upload failed.
ALTER TABLE attachment ADD COLUMN author_id TEXT;
ALTER TABLE attachment ADD COLUMN last_error TEXT;
