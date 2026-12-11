CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    username TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role TEXT NOT NULL CHECK(role IN ('admin')),
    created_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS sites (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    code TEXT NOT NULL UNIQUE,
    title TEXT NOT NULL,
    guide TEXT NOT NULL DEFAULT '',
    contacts TEXT NOT NULL DEFAULT '',
    assembly_description TEXT NOT NULL DEFAULT '',
    latitude REAL,
    longitude REAL,
    verified INTEGER NOT NULL DEFAULT 0 CHECK(verified IN (0,1)),
    verified_by TEXT NOT NULL DEFAULT '',
    verified_at TEXT,
    owner_approval_recorded_at TEXT,
    version INTEGER NOT NULL DEFAULT 1,
    updated_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS questions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    prompt TEXT NOT NULL,
    choices_json TEXT NOT NULL,
    correct_idx INTEGER NOT NULL,
    explanation TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS attempts (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    score INTEGER NOT NULL CHECK(score>=0),
    total INTEGER NOT NULL CHECK(total>0),
    completed_at TEXT NOT NULL
);
CREATE TABLE IF NOT EXISTS guide_versions (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    site_id INTEGER NOT NULL,
    version INTEGER NOT NULL,
    content_snapshot TEXT NOT NULL,
    approval_status INTEGER NOT NULL CHECK(approval_status IN (0,1)),
    saved_at TEXT NOT NULL,
    FOREIGN KEY(site_id) REFERENCES sites(id) ON DELETE RESTRICT,
    UNIQUE(site_id,version)
);
