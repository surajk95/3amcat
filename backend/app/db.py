import sqlite3
from pathlib import Path


DB_NAME = "library.sqlite3"


def get_db_path(base_dir: Path) -> Path:
    return base_dir / DB_NAME


def connect_db(base_dir: Path) -> sqlite3.Connection:
    db_path = get_db_path(base_dir)
    conn = sqlite3.connect(db_path)
    conn.row_factory = sqlite3.Row
    return conn


def init_db(conn: sqlite3.Connection) -> None:
    cur = conn.cursor()
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS tracks (
            id TEXT PRIMARY KEY,
            path TEXT UNIQUE,
            filename TEXT,
            title TEXT,
            artist TEXT,
            album TEXT,
            year TEXT,
            track_no TEXT,
            disc_no TEXT,
            duration REAL,
            processed INTEGER DEFAULT 0,
            mtime REAL,
            size INTEGER,
            updated_at TEXT
        )
        """
    )
    cur.execute(
        """
        CREATE TABLE IF NOT EXISTS art_cache (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            query TEXT,
            provider TEXT,
            result_json TEXT,
            created_at TEXT
        )
        """
    )
    conn.commit()
