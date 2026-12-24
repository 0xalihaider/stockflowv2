-- 0038 (MS-03, PRD v3 Part 12 §8.2, BR-83): reed, selvedge, than length, more standard rates and weaves. sale_rate
-- stays as the grey rate per meter. The table is rebuilt because SQLite cannot widen the weave check; nothing
-- references it by a foreign key.

CREATE TABLE quality_v3 (
    id              TEXT PRIMARY KEY,
    quality_code    TEXT UNIQUE,
    quality_name    TEXT NOT NULL CHECK (length(trim(quality_name)) > 0),
    tana_count      DECTEXT NOT NULL CHECK (CAST(tana_count AS REAL) > 0),
    tana_yarn_type  TEXT NOT NULL,
    bana_count      DECTEXT NOT NULL CHECK (CAST(bana_count AS REAL) > 0),
    bana_yarn_type  TEXT NOT NULL,
    epi             DECTEXT NOT NULL CHECK (CAST(epi AS REAL) > 0),
    ppi             DECTEXT NOT NULL CHECK (CAST(ppi AS REAL) > 0),
    width_in        DECTEXT NOT NULL CHECK (CAST(width_in AS REAL) > 0),
    weave           TEXT NOT NULL CHECK (weave IN ('Plain', 'Twill', 'Satin', 'Dobby', 'Other')),
    tana_crimp_pct  DECTEXT NOT NULL,
    bana_crimp_pct  DECTEXT NOT NULL,
    wastage_pct     DECTEXT NOT NULL,
    sale_rate       DECTEXT,
    active          INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version         INTEGER NOT NULL DEFAULT 0,
    sync_state      TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at      TEXT,
    updated_at      TEXT,
    reed_count      DECTEXT CHECK (CAST(reed_count AS REAL) > 0),
    ends_per_dent   INTEGER CHECK (ends_per_dent > 0),
    selvedge_ends   INTEGER CHECK (selvedge_ends >= 0),
    than_length     DECTEXT CHECK (CAST(than_length AS REAL) > 0),
    rate_printed    DECTEXT CHECK (CAST(rate_printed AS REAL) >= 0),
    rate_packed     DECTEXT CHECK (CAST(rate_packed AS REAL) >= 0),
    conversion_rate DECTEXT CHECK (CAST(conversion_rate AS REAL) >= 0)
);
INSERT INTO quality_v3 (id, quality_code, quality_name, tana_count, tana_yarn_type, bana_count, bana_yarn_type, epi,
    ppi, width_in, weave, tana_crimp_pct, bana_crimp_pct, wastage_pct, sale_rate, active, version, sync_state,
    created_at, updated_at)
SELECT id, quality_code, quality_name, tana_count, tana_yarn_type, bana_count, bana_yarn_type, epi,
    ppi, width_in, weave, tana_crimp_pct, bana_crimp_pct, wastage_pct, sale_rate, active, version, sync_state,
    created_at, updated_at
FROM quality;
DROP TABLE quality;
ALTER TABLE quality_v3 RENAME TO quality;
