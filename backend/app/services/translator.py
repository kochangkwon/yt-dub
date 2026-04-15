"""Claude 문맥 번역 서비스"""
import asyncio
import json
import re
from anthropic import AsyncAnthropic, APIError
from app.config import settings
from app.models.schemas import SubtitleSegment
from app.db import cache


SYSTEM_PROMPT = """당신은 전문 영상 번역가입니다. 다음 규칙을 따라 자막을 번역하세요:

1. 자연스러운 한국어 구어체로 번역합니다.
2. 기술 용어는 원어를 병기합니다. 예: "컨텍스트 엔지니어링(Context Engineering)"
3. 문장이 너무 길면 자연스럽게 나누되, 원본 세그먼트 번호(id)는 유지합니다.
4. 말투는 '~합니다' 체를 기본으로 합니다.
5. 의역이 필요한 관용구는 의미를 살려 번역합니다.
6. 응답은 반드시 JSON 배열로만 반환합니다. 다른 텍스트, 마크다운 코드 블록 금지.

입력 형식: [{"id": 0, "text": "original text"}, ...]
출력 형식: [{"id": 0, "text": "번역된 텍스트"}, ...]
"""

TONE_PROMPTS: dict[str, str] = {
    "tech_talk": "이 영상은 개발자 대상 기술 발표입니다. IT 전문 용어를 정확히 사용하세요.",
    "casual": "이 영상은 일상 브이로그입니다. 친근하고 편안한 말투로 번역하세요.",
    "news": "이 영상은 뉴스/시사 콘텐츠입니다. 격식체로 정확하게 번역하세요.",
    "education": "이 영상은 교육 콘텐츠입니다. 쉽고 명확하게 설명하는 톤으로 번역하세요.",
}


def _client() -> AsyncAnthropic:
    if not settings.ANTHROPIC_API_KEY:
        raise RuntimeError("ANTHROPIC_API_KEY가 설정되지 않았습니다.")
    return AsyncAnthropic(api_key=settings.ANTHROPIC_API_KEY)


def _strip_code_fence(text: str) -> str:
    text = text.strip()
    m = re.match(r"^```(?:json)?\s*(.*?)\s*```$", text, re.DOTALL)
    return m.group(1) if m else text


async def _call_claude(system: str, user: str) -> str:
    client = _client()
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            msg = await client.messages.create(
                model=settings.CLAUDE_MODEL,
                max_tokens=settings.CLAUDE_MAX_TOKENS,
                system=system,
                messages=[{"role": "user", "content": user}],
            )
            return "".join(
                b.text for b in msg.content if getattr(b, "type", None) == "text"
            )
        except APIError as e:
            last_err = e
            await asyncio.sleep(2**attempt)
    raise RuntimeError(f"Claude API 호출 실패: {last_err}") from last_err


CHUNK_SIZE = 20  # max_tokens 안에 확실히 들어오도록 세그먼트 수 제한
CHUNK_CONCURRENCY = 3


async def _translate_chunk(
    system: str, chunk: list[SubtitleSegment]
) -> list[dict]:
    user = json.dumps([{"id": s.id, "text": s.text} for s in chunk], ensure_ascii=False)
    raw = _strip_code_fence(await _call_claude(system, user))
    try:
        parsed = json.loads(raw)
    except json.JSONDecodeError as e:
        raise RuntimeError(f"Claude 응답 JSON 파싱 실패: {e}\n응답(말미): {raw[-400:]}") from e
    if not isinstance(parsed, list):
        raise RuntimeError("Claude 응답이 배열이 아닙니다.")
    return parsed


async def translate_segments(
    video_id: str, tone: str, segments: list[SubtitleSegment]
) -> dict[int, str]:
    """세그먼트 id → 번역 텍스트 맵 반환. 캐시 우선, 청킹 병렬 호출."""
    cached = await cache.get_translation(video_id, tone)
    if cached:
        return {item["id"]: item["text"] for item in cached}

    system = f"{SYSTEM_PROMPT}\n\n[영상 컨텍스트]\n{TONE_PROMPTS.get(tone, '')}"
    chunks = [segments[i : i + CHUNK_SIZE] for i in range(0, len(segments), CHUNK_SIZE)]

    sem = asyncio.Semaphore(CHUNK_CONCURRENCY)

    async def worker(chunk):
        async with sem:
            return await _translate_chunk(system, chunk)

    results = await asyncio.gather(*(worker(c) for c in chunks))
    merged: list[dict] = [item for sub in results for item in sub]
    merged.sort(key=lambda x: int(x["id"]))

    await cache.save_translation(video_id, tone, merged)
    return {int(item["id"]): item["text"] for item in merged}
