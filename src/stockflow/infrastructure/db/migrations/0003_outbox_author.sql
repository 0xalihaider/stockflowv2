-- 0003: who saved each queued document and what it depends on (SYNC-22, SYNC-24, SYNC-05).

ALTER TABLE outbox ADD COLUMN author_id TEXT;  -- NULL = not known (developer shortcut, or older row)
ALTER TABLE outbox ADD COLUMN depends_on TEXT NOT NULL DEFAULT '[]'  -- JSON list of client_doc_id
    CHECK (json_valid(depends_on));

-- Older rows: every save wrote one outbox row and one audit row, in order, so the Nth of each for a record
-- belong together. Where the two counts differ, the author is left unknown.
WITH o AS (
    SELECT seq, entity, entity_id,
           row_number() OVER (PARTITION BY entity, entity_id ORDER BY seq) AS n,
           count(*) OVER (PARTITION BY entity, entity_id) AS total
    FROM outbox
), a AS (
    SELECT user_id, entity, entity_id,
           row_number() OVER (PARTITION BY entity, entity_id ORDER BY id) AS n,
           count(*) OVER (PARTITION BY entity, entity_id) AS total
    FROM audit_log
)
UPDATE outbox SET author_id = a.user_id
FROM o JOIN a USING (entity, entity_id, n, total)
WHERE outbox.seq = o.seq;

-- An unsent or refused earlier save of the same record must reach the server first.
UPDATE outbox SET depends_on = (
    SELECT CASE WHEN p.status = 'done' THEN '[]' ELSE json_array(p.client_doc_id) END
    FROM outbox AS p
    WHERE p.entity = outbox.entity AND p.entity_id = outbox.entity_id AND p.seq < outbox.seq
    ORDER BY p.seq DESC LIMIT 1
)
WHERE EXISTS (
    SELECT 1 FROM outbox AS p
    WHERE p.entity = outbox.entity AND p.entity_id = outbox.entity_id AND p.seq < outbox.seq
);
