-- PF-18: Integrity Check results downloaded from the server (BR-93). Read only on this PC.
CREATE TABLE integrity_run (
    id        TEXT PRIMARY KEY,
    run_at    TEXT NOT NULL,
    origin    TEXT NOT NULL,
    run_by    TEXT,
    passed    INTEGER NOT NULL,
    results   TEXT NOT NULL,
    change_id INTEGER NOT NULL
);
