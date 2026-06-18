import sqlite3
import logging
from config import Config

logger = logging.getLogger(__name__)


def get_connection() -> sqlite3.Connection:
    conn = sqlite3.connect(Config.DB_PATH)
    conn.row_factory = sqlite3.Row
    conn.execute("PRAGMA journal_mode=WAL")
    return conn


def init_db() -> None:
    conn = get_connection()
    conn.execute("""
        CREATE TABLE IF NOT EXISTS songs (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            original_name TEXT NOT NULL,
            cleaned_name TEXT NOT NULL,
            youtube_id TEXT DEFAULT NULL,
            status TEXT NOT NULL DEFAULT 'pending'
                CHECK(status IN ('pending', 'liked', 'failed', 'skipped')),
            error_message TEXT DEFAULT NULL,
            created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
            updated_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
        )
    """)
    conn.execute("""
        CREATE INDEX IF NOT EXISTS idx_songs_status ON songs(status)
    """)
    conn.execute("""
        CREATE UNIQUE INDEX IF NOT EXISTS idx_songs_original_name
        ON songs(original_name)
    """)
    conn.commit()
    conn.close()
    logger.info("Database initialized at %s", Config.DB_PATH)


def insert_song(original_name: str, cleaned_name: str) -> bool:
    """Insert a song if it doesn't already exist. Returns True if inserted."""
    conn = get_connection()
    try:
        conn.execute(
            "INSERT OR IGNORE INTO songs (original_name, cleaned_name) VALUES (?, ?)",
            (original_name, cleaned_name),
        )
        conn.commit()
        return conn.total_changes > 0
    finally:
        conn.close()


def get_pending_songs(limit: int = -1) -> list[dict]:
    conn = get_connection()
    if limit > 0:
        rows = conn.execute(
            "SELECT id, original_name, cleaned_name FROM songs WHERE status = 'pending' ORDER BY id LIMIT ?",
            (limit,),
        ).fetchall()
    else:
        rows = conn.execute(
            "SELECT id, original_name, cleaned_name FROM songs WHERE status = 'pending' ORDER BY id"
        ).fetchall()
    conn.close()
    return [dict(r) for r in rows]


def update_song_status(
    song_id: int,
    status: str,
    youtube_id: str | None = None,
    error_message: str | None = None,
) -> None:
    conn = get_connection()
    conn.execute(
        """UPDATE songs
           SET status = ?, youtube_id = ?, error_message = ?, updated_at = CURRENT_TIMESTAMP
           WHERE id = ?""",
        (status, youtube_id, error_message, song_id),
    )
    conn.commit()
    conn.close()


def get_stats() -> dict:
    conn = get_connection()
    rows = conn.execute(
        "SELECT status, COUNT(*) as cnt FROM songs GROUP BY status"
    ).fetchall()
    total = conn.execute("SELECT COUNT(*) FROM songs").fetchone()[0]
    conn.close()
    stats = {r["status"]: r["cnt"] for r in rows}
    stats["total"] = total
    return stats
