-- 0020 (P6R-04, PRD v3 Part 3 §3.4, Part 7 §7.0, Part 8 §4.5, §4.10; ADR-0004 §4): more places, items, units,
-- waste types and source types. SQLite cannot widen a CHECK, so the table is rebuilt with every row kept.
-- Grades have no CHECK (they are a list of the factory); the document services check them.

DROP VIEW stock_movement_live;
DROP VIEW stock_movement_counted;

CREATE TABLE stock_movement_v3 (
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
    waste_source    TEXT CHECK (waste_source IN ('sizing', 'bana', 'beam_ends', 'loom_sweep', 'processing_loss', 'cloth_cut')),
    owner           TEXT NOT NULL CHECK (owner IN ('own', 'client')),   -- INV-04
    owner_party_id  TEXT,
    quantity        DECTEXT NOT NULL CHECK (typeof(quantity) = 'text' AND CAST(quantity AS REAL) <> 0),
    unit            TEXT NOT NULL,
    source_type     TEXT NOT NULL CHECK (source_type IN ('bora', 'purchase_return', 'sizing_in', 'sizing_out', 'beam_receipt', 'beam_load',
                        'beam_transfer', 'beam_finished', 'production', 'bana_issue', 'doffing', 'process_issue',
                        'process_receipt', 'inhouse_packing', 'unpack', 'regrade', 'split', 'use_change', 'sale',
                        'dispatch', 'return', 'delivery', 'waste_disposal', 'adjustment', 'opening', 'waste_sale')),
    source_id       TEXT NOT NULL,
    source_no       TEXT NOT NULL,
    source_version  INTEGER NOT NULL DEFAULT 1 CHECK (source_version > 0),
    reverses_id     TEXT,                            -- the row this one undoes
    client_doc_id   TEXT,                            -- the local save; NULL = downloaded
    created_by      TEXT,
    created_at      TEXT NOT NULL,
    printed_lot_id  TEXT,                            -- PL-
    packed_lot_id   TEXT,                            -- PK-
    fent_lot_id     TEXT,
    design_id       TEXT,
    processor_party_id TEXT,                         -- at processor (ADR-0004 §4.2)
    issue_id        TEXT,                            -- the Process Issue
    input_stage     TEXT CHECK (input_stage IN ('grey', 'printed')),
    sale_id         TEXT,                            -- invoice, delivery or other sale awaiting dispatch
    CHECK ((owner = 'client') = (owner_party_id IS NOT NULL)),
    CHECK (CASE place
        WHEN 'tana_store' THEN unit = 'lbs' AND lot_id IS NOT NULL
        WHEN 'bana_store' THEN unit = 'lbs' AND lot_id IS NOT NULL
        WHEN 'at_sizing' THEN unit = 'lbs' AND lot_id IS NOT NULL AND sizing_party_id IS NOT NULL
                              AND sizing_input_id IS NOT NULL
        WHEN 'beams_ready' THEN unit IN ('beam', 'm') AND beam_id IS NOT NULL
        WHEN 'on_loom' THEN unit = 'm' AND beam_id IS NOT NULL AND loom_id IS NOT NULL
        WHEN 'on_loom_bana' THEN unit = 'lbs' AND lot_id IS NOT NULL AND beam_id IS NOT NULL
                              AND loom_id IS NOT NULL
        WHEN 'grey_cloth' THEN unit = 'm' AND than_id IS NOT NULL AND quality_id IS NOT NULL AND grade IS NOT NULL
        WHEN 'at_processor' THEN unit = 'm' AND processor_party_id IS NOT NULL AND issue_id IS NOT NULL
                              AND input_stage IS NOT NULL AND coalesce(than_id, printed_lot_id) IS NOT NULL
        WHEN 'printed' THEN unit = 'm' AND printed_lot_id IS NOT NULL AND grade IS NOT NULL
        WHEN 'packed' THEN unit IN ('pcs', 'pack', 'carton', 'bale') AND packed_lot_id IS NOT NULL
        WHEN 'fents' THEN unit = 'm' AND fent_lot_id IS NOT NULL AND quality_id IS NOT NULL
        WHEN 'sold_awaiting_dispatch' THEN unit IN ('m', 'pcs', 'pack', 'carton', 'bale', 'lbs')
                              AND sale_id IS NOT NULL
                              AND (coalesce(than_id, printed_lot_id, packed_lot_id, fent_lot_id, lot_id) IS NOT NULL
                                   OR waste_source IS NOT NULL)
        WHEN 'waste' THEN unit = 'lbs' AND waste_source IS NOT NULL
        ELSE 0 END)
);

INSERT INTO stock_movement_v3 (
    id, move_date, place, lot_id, beam_id, than_id, quality_id, grade,
    loom_id, sizing_party_id, sizing_input_id, waste_source, owner, owner_party_id, quantity, unit,
    source_type, source_id, source_no, source_version, reverses_id, client_doc_id, created_by, created_at)
SELECT
    id, move_date, place, lot_id, beam_id, than_id, quality_id, grade,
    loom_id, sizing_party_id, sizing_input_id, waste_source, owner, owner_party_id, quantity, unit,
    source_type, source_id, source_no, source_version, reverses_id, client_doc_id, created_by, created_at
FROM stock_movement;
DROP TABLE stock_movement;
ALTER TABLE stock_movement_v3 RENAME TO stock_movement;

CREATE INDEX stock_movement_lot ON stock_movement (lot_id, place);
CREATE INDEX stock_movement_beam ON stock_movement (beam_id, place);
CREATE INDEX stock_movement_than ON stock_movement (than_id);
CREATE INDEX stock_movement_source ON stock_movement (source_id);
CREATE INDEX stock_movement_date ON stock_movement (move_date);

CREATE INDEX stock_movement_printed_lot ON stock_movement (printed_lot_id, place);
CREATE INDEX stock_movement_packed_lot ON stock_movement (packed_lot_id, place);
CREATE INDEX stock_movement_fent_lot ON stock_movement (fent_lot_id, place);
CREATE INDEX stock_movement_issue ON stock_movement (issue_id, place);
CREATE INDEX stock_movement_sale ON stock_movement (sale_id, place);

CREATE TRIGGER stock_movement_no_update BEFORE UPDATE ON stock_movement
BEGIN SELECT RAISE(ABORT, 'stock movements are append-only'); END;
CREATE TRIGGER stock_movement_no_delete BEFORE DELETE ON stock_movement
BEGIN SELECT RAISE(ABORT, 'stock movements are append-only'); END;
-- INSERT OR REPLACE would delete the old row without firing the delete trigger
CREATE TRIGGER stock_movement_no_replace BEFORE INSERT ON stock_movement
WHEN EXISTS (SELECT 1 FROM stock_movement WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'stock movements are append-only'); END;

CREATE VIEW stock_movement_counted AS
SELECT * FROM stock_movement WHERE client_doc_id IS NULL OR id IN (SELECT id FROM confirmed_line)
    OR client_doc_id NOT IN (SELECT client_doc_id FROM refused_doc);
CREATE VIEW stock_movement_live AS
SELECT * FROM stock_movement_counted WHERE reverses_id IS NULL OR reverses_id IN (SELECT id FROM stock_movement_counted);
