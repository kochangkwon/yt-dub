"""SQLite 초기화"""
import aiosqlite
from app.config import settings

SCHEMA = """
CREATE TABLE IF NOT EXISTS translation_cache (
    cache_key TEXT PRIMARY KEY,
    video_id TEXT NOT NULL,
    tone TEXT NOT NULL,
    claude_model TEXT NOT NULL,
    payload_json TEXT NOT NULL,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
);
CREATE INDEX IF NOT EXISTS idx_video_id ON translation_cache(video_id);

CREATE TABLE IF NOT EXISTS dubbing_history (
    video_id TEXT NOT NULL,
    tone TEXT NOT NULL,
    voice TEXT NOT NULL,
    title TEXT,
    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP,
    PRIMARY KEY (video_id, tone, voice)
);
"""


async def init_db() -> None:
    async with aiosqlite.connect(settings.CACHE_DB_PATH) as db:
        await db.executescript(SCHEMA)
        await db.commit()


def db_conn():
    return aiosqlite.connect(settings.CACHE_DB_PATH)
