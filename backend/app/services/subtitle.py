"""자막 추출 + 의미 단위 병합"""
import re
from urllib.parse import parse_qs, urlparse
from youtube_transcript_api import YouTubeTranscriptApi
from youtube_transcript_api._errors import TranscriptsDisabled, NoTranscriptFound
from app.models.schemas import SubtitleSegment

SENTENCE_END = re.compile(r"[.!?。！？]\s*$")
MAX_MERGED_DURATION = 30.0


def extract_video_id(url_or_id: str) -> str:
    """YouTube URL 또는 video_id에서 id 추출."""
    if re.fullmatch(r"[A-Za-z0-9_-]{11}", url_or_id):
        return url_or_id
    parsed = urlparse(url_or_id)
    if "youtu.be" in parsed.netloc:
        return parsed.path.lstrip("/")
    qs = parse_qs(parsed.query)
    if "v" in qs:
        return qs["v"][0]
    # /embed/ID, /shorts/ID
    m = re.search(r"/(embed|shorts)/([A-Za-z0-9_-]{11})", parsed.path)
    if m:
        return m.group(2)
    raise ValueError(f"유효한 YouTube URL/ID가 아닙니다: {url_or_id}")


def fetch_raw_transcript(video_id: str, languages: list[str] | None = None) -> list[dict]:
    """자막 가져오기. 원어가 영어여도 한국어 자동번역 자막이 있으면 원문 영어 우선."""
    languages = languages or ["en", "en-US", "en-GB", "ko", "ja"]
    try:
        api = YouTubeTranscriptApi()
        fetched = api.fetch(video_id, languages=languages)
        return [
            {"text": s.text, "start": s.start, "duration": s.duration}
            for s in fetched
        ]
    except (TranscriptsDisabled, NoTranscriptFound) as e:
        raise RuntimeError(f"자막을 찾을 수 없습니다: {e}") from e


def merge_segments(raw: list[dict]) -> list[SubtitleSegment]:
    """잘린 문장을 의미 단위로 병합."""
    merged: list[SubtitleSegment] = []
    buf_text = ""
    buf_start: float | None = None
    buf_end: float = 0.0
    next_id = 0

    def flush() -> None:
        nonlocal buf_text, buf_start, buf_end, next_id
        if buf_start is None or not buf_text.strip():
            buf_text, buf_start = "", None
            return
        merged.append(
            SubtitleSegment(
                id=next_id,
                text=buf_text.strip(),
                start=round(buf_start, 3),
                duration=round(max(buf_end - buf_start, 0.1), 3),
            )
        )
        next_id += 1
        buf_text, buf_start = "", None

    for seg in raw:
        text = seg["text"].replace("\n", " ").strip()
        if not text:
            continue
        start = float(seg["start"])
        end = start + float(seg["duration"])

        if buf_start is None:
            buf_text, buf_start, buf_end = text, start, end
        else:
            buf_text = f"{buf_text} {text}"
            buf_end = end

        exceeded = (buf_end - buf_start) >= MAX_MERGED_DURATION
        if SENTENCE_END.search(buf_text) or exceeded:
            flush()

    flush()
    return merged


def get_subtitles(url_or_id: str) -> tuple[str, list[SubtitleSegment]]:
    video_id = extract_video_id(url_or_id)
    raw = fetch_raw_transcript(video_id)
    return video_id, merge_segments(raw)
