-- 0028 (MS-05, BR-84, PRD Part 12 §8.3): a loom records Double beam? and Weavers by shift.
-- weavers is JSON {"<shift code>": ["<employee id>", ...]}. NULL = saved before this: default_weaver_id (kept, no
-- longer written) stands for the first shift.
ALTER TABLE loom ADD COLUMN double_beam INTEGER NOT NULL DEFAULT 0 CHECK (double_beam IN (0, 1));
ALTER TABLE loom ADD COLUMN weavers TEXT;
