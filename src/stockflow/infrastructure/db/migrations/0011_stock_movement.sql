-- 0011: every change of stock (PRD Part 3 §3.4, Part 6 §3.7). Stock is the sum of these rows (INV-01).
-- Append-only: a correction is a second row that reverses the first (INV-E3).
-- Quantity is DECTEXT, stored as text. Do not use DECIMAL: SQLite turns it into a float. SQL SUM() would too,
-- so totals must be added as Decimal. Not STRICT, which would refuse the DECTEXT type.
-- No foreign keys: lots, beams and thans get tables later, and downloaded rows may arrive before their parents.

CREATE TABLE stock_movement (
    id              TEXT PRIMARY KEY NOT NULL,       -- uuid4 created with the document
    move_date       TEXT NOT NULL,                   -- business date
    place           TEXT NOT NULL,
    lot_id          TEXT,
    beam_id         TEXT,
    than_id         TEXT,
    quality_id      TEXT,
    grade           TEXT,
    loom_id         TEXT,
    sizing_party_id TEXT,
    sizing_input_id TEXT,
    waste_source    TEXT CHECK (waste_source IN ('sizing', 'bana', 'beam_ends')),
    owner           TEXT NOT NULL CHECK (owner IN ('own', 'client')),   -- INV-04
    owner_party_id  TEXT,
    quantity        DECTEXT NOT NULL CHECK (typeof(quantity) = 'text' AND CAST(quantity AS REAL) <> 0),
    unit            TEXT NOT NULL,
    source_type     TEXT NOT NULL CHECK (source_type IN ('bora', 'sizing_in', 'sizing_out', 'beam_load',
                        'beam_finished', 'production', 'doffing', 'sale', 'return', 'delivery', 'waste_sale',
                        'adjustment')),
    source_id       TEXT NOT NULL,
    source_no       TEXT NOT NULL,
    source_version  INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id     TEXT,                            -- the row this one undoes
    client_doc_id   TEXT,                            -- the local save; NULL = downloaded
    created_by      TEXT,
    created_at      TEXT NOT NULL,
    CHECK ((owner = 'client') = (owner_party_id IS NOT NULL)),
    CHECK (CASE place
        WHEN 'tana_store' THEN unit = 'lbs' AND lot_id IS NOT NULL
        WHEN 'bana_store' THEN unit = 'lbs' AND lot_id IS NOT NULL
        WHEN 'at_sizing' THEN unit = 'lbs' AND lot_id IS NOT NULL AND sizing_party_id IS NOT NULL
                              AND sizing_input_id IS NOT NULL
        WHEN 'beams_ready' THEN unit IN ('beam', 'm') AND beam_id IS NOT NULL
        WHEN 'on_loom' THEN unit = 'm' AND beam_id IS NOT NULL AND loom_id IS NOT NULL
        WHEN 'grey_cloth' THEN unit = 'm' AND than_id IS NOT NULL AND quality_id IS NOT NULL AND grade IS NOT NULL
        WHEN 'waste' THEN unit = 'lbs' AND waste_source IS NOT NULL
        ELSE 0 END)
);
CREATE INDEX stock_movement_lot ON stock_movement (lot_id, place);
CREATE INDEX stock_movement_beam ON stock_movement (beam_id, place);
CREATE INDEX stock_movement_than ON stock_movement (than_id);
CREATE INDEX stock_movement_source ON stock_movement (source_id);
CREATE INDEX stock_movement_date ON stock_movement (move_date);

CREATE TRIGGER stock_movement_no_update BEFORE UPDATE ON stock_movement
BEGIN SELECT RAISE(ABORT, 'stock movements are append-only'); END;
CREATE TRIGGER stock_movement_no_delete BEFORE DELETE ON stock_movement
BEGIN SELECT RAISE(ABORT, 'stock movements are append-only'); END;
-- INSERT OR REPLACE would delete the old row without firing the delete trigger
CREATE TRIGGER stock_movement_no_replace BEFORE INSERT ON stock_movement
WHEN EXISTS (SELECT 1 FROM stock_movement WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'stock movements are append-only'); END;
