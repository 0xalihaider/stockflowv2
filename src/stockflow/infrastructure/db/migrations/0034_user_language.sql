-- 0034: the signed-in user's effective label language and help order (PRD Part 4 §4.4 rule 3), kept for offline.
ALTER TABLE session_profile ADD COLUMN label_language TEXT NOT NULL DEFAULT 'en'
    CHECK (label_language IN ('en', 'ur', 'both'));
ALTER TABLE session_profile ADD COLUMN help_order TEXT NOT NULL DEFAULT 'en_first'
    CHECK (help_order IN ('en_first', 'ur_first'));
