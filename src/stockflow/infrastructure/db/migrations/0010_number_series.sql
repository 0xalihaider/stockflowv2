-- 0010: the last number issued or seen for each document series (BR-08, SYNC-13, EQ-02).
-- A series is a document type, a device code ('' = none) and, for monthly sheets, a month.

CREATE TABLE number_counter (
    doc_type TEXT NOT NULL,
    code     TEXT NOT NULL,
    period   TEXT NOT NULL,            -- '' or YYYY-MM
    last     INTEGER NOT NULL CHECK (last > 0),
    PRIMARY KEY (doc_type, code, period)
) STRICT;
