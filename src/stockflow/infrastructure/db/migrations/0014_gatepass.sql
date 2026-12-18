-- 0014: gatepasses (BR-70, BR-72). A gatepass never moves stock (INV-08). What happens to it later
-- (returned, left the gate, cancelled) is added as a row in gatepass_event.

CREATE TABLE gatepass (
    id             TEXT PRIMARY KEY NOT NULL,
    gatepass_no    TEXT NOT NULL,
    direction      TEXT NOT NULL CHECK (direction IN ('inward', 'outward')),
    pass_date      TEXT NOT NULL,
    pass_time      TEXT,
    party_id       TEXT,
    source_type    TEXT,                   -- NULL = made by hand (BR-71)
    source_id      TEXT,
    source_no      TEXT,
    items          TEXT,
    package_count  TEXT,
    quantity       DECTEXT,
    unit           TEXT,
    vehicle_no     TEXT,
    driver_name    TEXT,
    driver_phone   TEXT,
    returnable     INTEGER NOT NULL CHECK (returnable IN (0, 1)),
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
CREATE INDEX gatepass_no_idx ON gatepass (gatepass_no);
CREATE INDEX gatepass_source ON gatepass (source_id);
CREATE TRIGGER gatepass_no_update BEFORE UPDATE ON gatepass
BEGIN SELECT RAISE(ABORT, 'gatepasses are append-only'); END;
CREATE TRIGGER gatepass_no_delete BEFORE DELETE ON gatepass
BEGIN SELECT RAISE(ABORT, 'gatepasses are append-only'); END;
CREATE TRIGGER gatepass_no_replace BEFORE INSERT ON gatepass
WHEN EXISTS (SELECT 1 FROM gatepass WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'gatepasses are append-only'); END;

CREATE TABLE gatepass_event (
    id             TEXT PRIMARY KEY NOT NULL,
    gatepass_id    TEXT NOT NULL,
    kind           TEXT NOT NULL CHECK (kind IN ('returned', 'left_gate', 'voided')),
    at             TEXT NOT NULL,
    source_id      TEXT,
    reason         TEXT,
    created_by     TEXT,
    created_at     TEXT NOT NULL,
    client_doc_id  TEXT                    -- the local save; NULL = downloaded
);
CREATE INDEX gatepass_event_pass ON gatepass_event (gatepass_id);
CREATE TRIGGER gatepass_event_no_update BEFORE UPDATE ON gatepass_event
BEGIN SELECT RAISE(ABORT, 'gatepass events are append-only'); END;
CREATE TRIGGER gatepass_event_no_delete BEFORE DELETE ON gatepass_event
BEGIN SELECT RAISE(ABORT, 'gatepass events are append-only'); END;
CREATE TRIGGER gatepass_event_no_replace BEFORE INSERT ON gatepass_event
WHEN EXISTS (SELECT 1 FROM gatepass_event WHERE id = NEW.id)
BEGIN SELECT RAISE(ABORT, 'gatepass events are append-only'); END;
