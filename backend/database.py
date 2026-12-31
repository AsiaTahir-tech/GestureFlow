"""SQLite database connection and schema for GestureFlow."""
import sqlite3
from pathlib import Path

DB_PATH = Path(__file__).parent / "gestureflow.db"

SCHEMA = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS users (
    id            INTEGER PRIMARY KEY AUTOINCREMENT,
    full_name     TEXT NOT NULL,
    email         TEXT NOT NULL UNIQUE,
    password_hash TEXT NOT NULL,
    role          TEXT NOT NULL DEFAULT 'user' CHECK (role IN ('user', 'admin')),
    created_at    TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS presentations (
    id          INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id     INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    title       TEXT NOT NULL,
    description TEXT NOT NULL DEFAULT '',
    file_type   TEXT NOT NULL CHECK (file_type IN ('PPTX', 'PDF')),
    category    TEXT NOT NULL CHECK (category IN ('Lecture', 'Lab', 'Seminar', 'Project', 'Other')),
    slide_count INTEGER NOT NULL CHECK (slide_count BETWEEN 1 AND 500),
    status      TEXT NOT NULL DEFAULT 'Draft' CHECK (status IN ('Draft', 'Ready', 'Archived')),
    created_at  TEXT NOT NULL DEFAULT (datetime('now')),
    updated_at  TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS gesture_mappings (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id      INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    gesture_name TEXT NOT NULL,
    action       TEXT NOT NULL,
    sensitivity  INTEGER NOT NULL DEFAULT 75 CHECK (sensitivity BETWEEN 50 AND 95),
    is_enabled   INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT NOT NULL DEFAULT (datetime('now')),
    UNIQUE (user_id, gesture_name)
);

CREATE TABLE IF NOT EXISTS sessions (
    id               INTEGER PRIMARY KEY AUTOINCREMENT,
    user_id          INTEGER NOT NULL REFERENCES users(id) ON DELETE CASCADE,
    presentation_id  INTEGER NOT NULL REFERENCES presentations(id) ON DELETE CASCADE,
    session_date     TEXT NOT NULL,
    duration_minutes INTEGER NOT NULL CHECK (duration_minutes BETWEEN 1 AND 600),
    audience         TEXT NOT NULL DEFAULT '',
    status           TEXT NOT NULL DEFAULT 'Planned' CHECK (status IN ('Planned', 'Completed', 'Cancelled')),
    notes            TEXT NOT NULL DEFAULT '',
    created_at       TEXT NOT NULL DEFAULT (datetime('now'))
);

CREATE TABLE IF NOT EXISTS gesture_events (
    id           INTEGER PRIMARY KEY AUTOINCREMENT,
    session_id   INTEGER NOT NULL REFERENCES sessions(id) ON DELETE CASCADE,
    gesture_name TEXT NOT NULL,
    action       TEXT NOT NULL,
    confidence   REAL NOT NULL CHECK (confidence BETWEEN 0 AND 1),
    was_executed INTEGER NOT NULL DEFAULT 1,
    created_at   TEXT NOT NULL DEFAULT (datetime('now'))
);
"""

GESTURES = ["Open palm", "Swipe right", "Swipe left", "Thumbs up", "Closed fist",
            "Victory sign", "Pointing up", "OK sign"]
ACTIONS = ["Start presentation", "Next slide", "Previous slide", "Start / stop timer",
           "Pause presentation", "End presentation", "Toggle laser pointer", "Black screen"]


def get_conn() -> sqlite3.Connection:
    conn = sqlite3.connect(DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA foreign_keys = ON")
    return conn


def get_db():
    """FastAPI dependency: one connection per request."""
    conn = get_conn()
    try:
        yield conn
        conn.commit()
    finally:
        conn.close()


def init_db():
    conn = get_conn()
    conn.executescript(SCHEMA)
    conn.commit()
    empty = conn.execute("SELECT COUNT(*) FROM users").fetchone()[0] == 0
    conn.close()
    if empty:
        from seed import seed
        seed()


def rows(cursor) -> list[dict]:
    return [dict(r) for r in cursor.fetchall()]
