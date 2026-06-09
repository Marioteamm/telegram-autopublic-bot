-- SQLite schema for future migration (STORAGE_BACKEND=sqlite)
-- Import path: JsonStorageRepository.read() → insert rows

CREATE TABLE IF NOT EXISTS admins (
    user_id TEXT PRIMARY KEY
);

CREATE TABLE IF NOT EXISTS profiles (
    scope_key TEXT NOT NULL,
    user_id TEXT NOT NULL,
    data_json TEXT NOT NULL,
    PRIMARY KEY (scope_key, user_id)
);

CREATE TABLE IF NOT EXISTS child_bots (
    owner_user_id TEXT NOT NULL,
    token TEXT NOT NULL,
    username TEXT NOT NULL DEFAULT '',
    PRIMARY KEY (owner_user_id, token),
    UNIQUE (token)
);

CREATE INDEX IF NOT EXISTS idx_profiles_channel
    ON profiles (scope_key, json_extract(data_json, '$.channel_id'));

CREATE INDEX IF NOT EXISTS idx_profiles_group
    ON profiles (scope_key, json_extract(data_json, '$.group_chat_id'));
