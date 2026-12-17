-- 0005: the server's version of a record that was not applied because this PC has an unsent edit of it.
-- Shown beside the local entry on the Sync Conflicts screen; removed once the server's row is applied.

CREATE TABLE server_copy (
    entity    TEXT NOT NULL,
    entity_id TEXT NOT NULL,
    data      TEXT NOT NULL CHECK (json_valid(data)),
    PRIMARY KEY (entity, entity_id)
) STRICT;
