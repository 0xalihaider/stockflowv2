-- 0002: the last synced profile and permissions of each user of this PC (PERM-E5). The server is the
-- authority; these rows only decide what the screens offer while signed in. Passwords are never stored here.
CREATE TABLE session_profile (
    user_id              TEXT PRIMARY KEY,
    full_name            TEXT NOT NULL,
    role                 TEXT NOT NULL,
    must_change_password INTEGER NOT NULL DEFAULT 0 CHECK (must_change_password IN (0, 1)),
    synced_at            TEXT NOT NULL
) STRICT;

CREATE TABLE perm_cache (
    user_id    TEXT NOT NULL REFERENCES session_profile (user_id) ON DELETE CASCADE,
    sub_menu   TEXT NOT NULL,
    can_view   INTEGER NOT NULL CHECK (can_view IN (0, 1)),
    can_add    INTEGER NOT NULL CHECK (can_add IN (0, 1)),
    can_edit   INTEGER NOT NULL CHECK (can_edit IN (0, 1)),
    can_cancel INTEGER NOT NULL CHECK (can_cancel IN (0, 1)),
    PRIMARY KEY (user_id, sub_menu)
) STRICT;

CREATE TABLE flag_cache (
    user_id TEXT NOT NULL REFERENCES session_profile (user_id) ON DELETE CASCADE,
    flag    TEXT NOT NULL,
    PRIMARY KEY (user_id, flag)
) STRICT;
