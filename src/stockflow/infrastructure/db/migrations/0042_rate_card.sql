-- 0042 (PY-03, PRD v3 Part 11 §7.2, FIN-65): the Contract Rate Card. A blank quality, grade or loom type means all.
-- No foreign key: a downloaded row must never be refused. Rows are deactivated, never deleted (BR-07).
CREATE TABLE rate_card (
    id             TEXT PRIMARY KEY,
    rate_no        TEXT,
    job            TEXT NOT NULL,
    basis          TEXT NOT NULL CHECK (basis IN ('meter', 'piece', 'beam', 'day')),
    quality_id     TEXT,
    grade          TEXT,
    loom_type      TEXT,
    rate           DECTEXT CHECK (CAST(rate AS REAL) >= 0),
    effective_from TEXT NOT NULL,
    effective_to   TEXT,
    notes          TEXT,
    active         INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version        INTEGER NOT NULL DEFAULT 0,
    sync_state     TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at     TEXT,
    updated_at     TEXT
);
CREATE TRIGGER rate_card_no_delete BEFORE DELETE ON rate_card
BEGIN
    SELECT RAISE(ABORT, 'contract rates are never deleted');
END;
