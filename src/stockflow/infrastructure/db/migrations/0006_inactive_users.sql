-- 0006: a past user of this PC who has since been deactivated (SYNC-20). Reset by their next sign-in.
ALTER TABLE session_profile ADD COLUMN inactive INTEGER NOT NULL DEFAULT 0 CHECK (inactive IN (0, 1));
