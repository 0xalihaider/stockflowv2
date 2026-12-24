-- 0040 (MS-11, BR-86): the v3 expense heads, on old and new databases. A head of the same name made here already is
-- kept and no second one is added. Same ids as the server.
INSERT INTO expense_head (id, name, cost_group, include_in_cost, active, version, sync_state)
SELECT column1, column2, 'Variable', 1, 1, 1, 'synced'
FROM (VALUES ('5f000009-0000-4000-8000-000000000001', 'Packing material'),
             ('5f000009-0000-4000-8000-000000000002', 'Bad debts – workers'))
WHERE NOT EXISTS (SELECT 1 FROM expense_head h WHERE lower(h.name) = lower(column2));
