"""번역 캐시 관리"""
import json
from typing import Optional
from app.config import settings
from app.db.database import db_conn


def cache_key(video_id: str, tone: str, claude_model: str) -> str:
    return f"{video_id}::{tone}::{claude_model}"


async def get_translation(video_id: str, tone: str) -> Optional[list[dict]]:
    key = cache_key(video_id, tone, settings.CLAUDE_MODEL)
    async with db_conn() as db:
        cur = await db.execute(
            "SELECT payload_json FROM translation_cache WHERE cache_key = ?", (key,)
        )
        row = await cur.fetchone()
    if not row:
        return None
    return json.loads(row[0])


async def save_translation(video_id: str, tone: str, payload: list[dict]) -> None:
    key = cache_key(video_id, tone, settings.CLAUDE_MODEL)
    async with db_conn() as db:
        await db.execute(
            "INSERT OR REPLACE INTO translation_cache (cache_key, video_id, tone, claude_model, payload_json) VALUES (?, ?, ?, ?, ?)",
            (key, video_id, tone, settings.CLAUDE_MODEL, json.dumps(payload, ensure_ascii=False)),
        )
        await db.commit()


async def clear_video_cache(video_id: str) -> int:
    async with db_conn() as db:
        cur = await db.execute(
            "DELETE FROM translation_cache WHERE video_id = ?", (video_id,)
        )
        await db.commit()
        return cur.rowcount


async def record_history(video_id: str, tone: str, voice: str, title: Optional[str] = None) -> None:
    async with db_conn() as db:
        await db.execute(
            "INSERT OR REPLACE INTO dubbing_history (video_id, tone, voice, title) VALUES (?, ?, ?, ?)",
            (video_id, tone, voice, title),
        )
        await db.commit()


async def list_history() -> list[dict]:
    async with db_conn() as db:
        cur = await db.execute(
            "SELECT video_id, tone, voice, title, created_at FROM dubbing_history ORDER BY created_at DESC LIMIT 50"
        )
        rows = await cur.fetchall()
    return [
        {"video_id": r[0], "tone": r[1], "voice": r[2], "title": r[3], "created_at": r[4]}
        for r in rows
    ]
