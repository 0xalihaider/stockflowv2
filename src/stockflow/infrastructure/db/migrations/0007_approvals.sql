-- 0007: the Owner may send another person's entry in their own name (SYNC-22). Both are kept.
ALTER TABLE outbox ADD COLUMN approved_by TEXT;
ALTER TABLE outbox ADD COLUMN approval_reason TEXT;
