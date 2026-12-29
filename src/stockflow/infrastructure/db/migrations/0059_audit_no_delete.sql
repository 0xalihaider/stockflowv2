-- The audit log is never deleted or overwritten (PRD Part 14, BR-07), like the four books.
-- UPDATE stays possible: a new Field Visibility rule removes hidden values from `detail` (PERM-02).
CREATE TRIGGER audit_log_no_delete BEFORE DELETE ON audit_log
BEGIN SELECT RAISE(ABORT, 'the audit log is append-only'); END;

CREATE TRIGGER audit_log_no_replace BEFORE INSERT ON audit_log
WHEN EXISTS (SELECT 1 FROM audit_log WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'the audit log is append-only'); END;
