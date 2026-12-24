-- PF-16: Stock Movement History reads in pages, newest first. Without this index every page sorts every movement.
CREATE INDEX stock_movement_newest ON stock_movement (move_date, created_at, id);
