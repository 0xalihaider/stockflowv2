-- Client feedback, 30 Dec 2026: each Yarn Type says whether a Bora Entry line of that type needs a Lot Number.
-- Off for every existing item, so nothing already saved changes.
ALTER TABLE list_item ADD COLUMN lot_no_required INTEGER NOT NULL DEFAULT 0 CHECK (lot_no_required IN (0, 1));
