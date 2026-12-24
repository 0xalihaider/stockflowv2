-- 0039 (MS-08, MS-09, PRD v3 Part 12 §8.4, BR-89): Process Types, Designs and Packing Specs. input_stages and
-- colour_ways are JSON lists. Rows are deactivated, never deleted (BR-07). No unique index and no foreign key: a
-- downloaded row must never be refused. A design's sample photo is kept in `attachment`.
CREATE TABLE process_type (
    id               TEXT PRIMARY KEY,
    name             TEXT NOT NULL CHECK (length(trim(name)) > 0),
    input_stages     TEXT NOT NULL,
    output_stage     TEXT NOT NULL CHECK (length(trim(output_stage)) > 0),
    output_unit      TEXT NOT NULL,
    allowed_loss_pct DECTEXT CHECK (CAST(allowed_loss_pct AS REAL) BETWEEN 0 AND 100),
    normal_days      INTEGER CHECK (normal_days >= 0),
    charge_basis     TEXT NOT NULL,
    bill_on          TEXT NOT NULL CHECK (bill_on IN ('Receipt', 'Issue')),
    active           INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version          INTEGER NOT NULL DEFAULT 0,
    sync_state       TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at       TEXT,
    updated_at       TEXT
);

CREATE TABLE design (
    id              TEXT PRIMARY KEY,
    design_no       TEXT NOT NULL CHECK (length(trim(design_no)) > 0),
    name            TEXT NOT NULL CHECK (length(trim(name)) > 0),
    process_type_id TEXT NOT NULL,
    colour_ways     TEXT NOT NULL DEFAULT '[]',
    standard_rate   DECTEXT CHECK (CAST(standard_rate AS REAL) >= 0),
    active          INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version         INTEGER NOT NULL DEFAULT 0,
    sync_state      TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at      TEXT,
    updated_at      TEXT
);

CREATE TABLE packing_spec (
    id                      TEXT PRIMARY KEY,
    name                    TEXT NOT NULL CHECK (length(trim(name)) > 0),
    piece_length_m          DECTEXT NOT NULL CHECK (CAST(piece_length_m AS REAL) > 0),
    pieces_per_pack         INTEGER NOT NULL CHECK (pieces_per_pack > 0),
    packs_per_carton        INTEGER CHECK (packs_per_carton > 0),
    material_cost_per_piece DECTEXT CHECK (CAST(material_cost_per_piece AS REAL) >= 0),
    active                  INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version                 INTEGER NOT NULL DEFAULT 0,
    sync_state              TEXT NOT NULL DEFAULT 'pending'
                            CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at              TEXT,
    updated_at              TEXT
);

CREATE TRIGGER process_type_no_delete BEFORE DELETE ON process_type
BEGIN
    SELECT RAISE(ABORT, 'process types are never deleted');
END;
CREATE TRIGGER design_no_delete BEFORE DELETE ON design
BEGIN
    SELECT RAISE(ABORT, 'designs are never deleted');
END;
CREATE TRIGGER packing_spec_no_delete BEFORE DELETE ON packing_spec
BEGIN
    SELECT RAISE(ABORT, 'packing specs are never deleted');
END;

-- the PRD defaults (Part 7 §7.0), with the same ids on the server
INSERT INTO process_type (id, name, input_stages, output_stage, output_unit, allowed_loss_pct, charge_basis, bill_on,
                          version, sync_state) VALUES
    ('5f000008-0000-4000-8000-000000000001', 'Printing', '["Grey"]', 'Printed', 'm', '6', 'Per meter received',
     'Receipt', 1, 'synced'),
    ('5f000008-0000-4000-8000-000000000002', 'Packing', '["Grey", "Printed"]', 'Packed', 'pcs', '1', 'Per piece',
     'Receipt', 1, 'synced');
