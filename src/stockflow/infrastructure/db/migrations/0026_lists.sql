-- 0026 (MS-06, BR-88, PRD Part 12 §8.7): the Lists master. Saved entries hold an item's `code`; a rename changes
-- only `name`. Items are deactivated, never deleted (BR-07). No unique index: a downloaded row must never be refused.
CREATE TABLE list_item (
    id              TEXT PRIMARY KEY,
    kind            TEXT NOT NULL CHECK (kind IN ('shift', 'stop_reason', 'grade', 'yarn_type', 'unit', 'waste_type',
                                                  'job')),
    code            TEXT NOT NULL CHECK (length(trim(code)) > 0),
    name            TEXT NOT NULL CHECK (length(trim(name)) > 0),
    hours           DECTEXT,                -- shifts
    sale_rate_pct   DECTEXT,                -- grades: % of the A rate
    disposal_action TEXT,                   -- waste types: default action
    sort_no         INTEGER NOT NULL DEFAULT 1000,
    active          INTEGER NOT NULL DEFAULT 1 CHECK (active IN (0, 1)),
    version         INTEGER NOT NULL DEFAULT 0,
    sync_state      TEXT NOT NULL DEFAULT 'pending' CHECK (sync_state IN ('pending', 'synced', 'conflict', 'rejected')),
    created_at      TEXT,
    updated_at      TEXT
);

CREATE TRIGGER list_item_no_delete BEFORE DELETE ON list_item
BEGIN
    SELECT RAISE(ABORT, 'list items are never deleted');
END;

-- seeds: today's constants, with the same ids on the server
INSERT INTO list_item (id, kind, code, name, sale_rate_pct, sort_no, version, sync_state) VALUES
    ('5f000002-0000-4000-8000-000000000001', 'stop_reason', 'Warp break', 'Warp break', null, 1, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000002', 'stop_reason', 'Weft break', 'Weft break', null, 2, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000003', 'stop_reason', 'Beam change', 'Beam change', null, 3, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000004', 'stop_reason', 'Power cut', 'Power cut', null, 4, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000005', 'stop_reason', 'No weaver', 'No weaver', null, 5, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000006', 'stop_reason', 'Mechanical', 'Mechanical', null, 6, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000007', 'stop_reason', 'Air pressure', 'Air pressure', null, 7, 1, 'synced'),
    ('5f000002-0000-4000-8000-000000000008', 'stop_reason', 'Other', 'Other', null, 8, 1, 'synced'),
    ('5f000003-0000-4000-8000-000000000001', 'grade', 'A', 'A', '100', 1, 1, 'synced'),
    ('5f000003-0000-4000-8000-000000000002', 'grade', 'B', 'B', null, 2, 1, 'synced'),
    ('5f000003-0000-4000-8000-000000000003', 'grade', 'Rag', 'Rag', null, 3, 1, 'synced'),
    ('5f000003-0000-4000-8000-000000000004', 'grade', 'Fent', 'Fent', null, 4, 1, 'synced'),
    ('5f000004-0000-4000-8000-000000000001', 'yarn_type', 'Cotton', 'Cotton', null, 1, 1, 'synced'),
    ('5f000004-0000-4000-8000-000000000002', 'yarn_type', 'PC', 'PC', null, 2, 1, 'synced'),
    ('5f000004-0000-4000-8000-000000000003', 'yarn_type', 'Polyester', 'Polyester', null, 3, 1, 'synced'),
    ('5f000004-0000-4000-8000-000000000004', 'yarn_type', 'Other', 'Other', null, 4, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000001', 'unit', 'lbs', 'lbs', null, 1, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000002', 'unit', 'kg', 'kg', null, 2, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000003', 'unit', 'bags', 'bags', null, 3, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000004', 'unit', 'm', 'm', null, 4, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000005', 'unit', 'pcs', 'pcs', null, 5, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000006', 'unit', 'pack', 'pack', null, 6, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000007', 'unit', 'carton', 'carton', null, 7, 1, 'synced'),
    ('5f000005-0000-4000-8000-000000000008', 'unit', 'bale', 'bale', null, 8, 1, 'synced'),
    ('5f000006-0000-4000-8000-000000000001', 'waste_type', 'sizing', 'Sizing waste', null, 1, 1, 'synced'),
    ('5f000006-0000-4000-8000-000000000002', 'waste_type', 'bana', 'Bana waste', null, 2, 1, 'synced'),
    ('5f000006-0000-4000-8000-000000000003', 'waste_type', 'beam_ends', 'Beam-end yarn', null, 3, 1, 'synced'),
    ('5f000006-0000-4000-8000-000000000004', 'waste_type', 'loom_sweep', 'Loom sweep (jhoot)', null, 4, 1, 'synced'),
    ('5f000006-0000-4000-8000-000000000005', 'waste_type', 'processing_loss', 'Processing loss (non-physical)', null, 5, 1, 'synced'),
    ('5f000006-0000-4000-8000-000000000006', 'waste_type', 'cloth_cut', 'Cloth cut / rag', null, 6, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000001', 'job', 'Weaver', 'Weaver', null, 1, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000002', 'job', 'Fitter', 'Fitter', null, 2, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000003', 'job', 'Supervisor', 'Supervisor', null, 3, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000004', 'job', 'Guard', 'Guard', null, 4, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000005', 'job', 'Store Keeper', 'Store Keeper', null, 5, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000006', 'job', 'Manager', 'Manager', null, 6, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000007', 'job', 'Accountant', 'Accountant', null, 7, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000008', 'job', 'Helper', 'Helper', null, 8, 1, 'synced'),
    ('5f000007-0000-4000-8000-000000000009', 'job', 'Other', 'Other', null, 9, 1, 'synced');

-- shifts come from the saved setting, else the default of domain/settings.py; id by position, as on the server
INSERT INTO list_item (id, kind, code, name, hours, sort_no, version, sync_state)
SELECT printf('5f000001-0000-4000-8000-%012d', n), 'shift', name, name, hours, n, 1, 'synced'
FROM (
    SELECT CAST(j.key AS INTEGER) + 1 AS n, json_extract(j.value, '$.name') AS name,
           json_extract(j.value, '$.hours') AS hours
    FROM setting s, json_each(s.value) j WHERE s.key = 'shifts'
    UNION ALL
    SELECT column1, column2, column3 FROM (VALUES (1, 'Morning', '12'), (2, 'Night', '12'))
    WHERE NOT EXISTS (SELECT 1 FROM setting WHERE key = 'shifts')
);
