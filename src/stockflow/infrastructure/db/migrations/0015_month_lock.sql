-- 0015: months the Owner has locked (BR-11, FIN-55). Downloaded from the server; the Cost Sheet (P8-59) sets them.
CREATE TABLE month_lock (
    month  TEXT PRIMARY KEY,                 -- YYYY-MM
    locked INTEGER NOT NULL CHECK (locked IN (0, 1))
) STRICT;
