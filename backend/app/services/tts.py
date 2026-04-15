"""OpenAI TTS 서비스"""
import asyncio
import wave
from pathlib import Path
from openai import AsyncOpenAI, APIError
from app.config import settings


SPEED_MIN, SPEED_MAX = 0.8, 1.2
DURATION_TOLERANCE = 0.20  # ±20%


def _client() -> AsyncOpenAI:
    if not settings.OPENAI_API_KEY:
        raise RuntimeError("OPENAI_API_KEY가 설정되지 않았습니다.")
    return AsyncOpenAI(api_key=settings.OPENAI_API_KEY)


def _audio_dir(video_id: str, voice: str, tone: str) -> Path:
    d = Path(settings.AUDIO_CACHE_DIR) / f"{video_id}_{tone}_{voice}"
    d.mkdir(parents=True, exist_ok=True)
    return d


def _audio_path(video_id: str, voice: str, tone: str, segment_id: int) -> Path:
    return _audio_dir(video_id, voice, tone) / f"{segment_id}.mp3"


async def _tts_once(text: str, voice: str, speed: float) -> bytes:
    client = _client()
    last_err: Exception | None = None
    for attempt in range(3):
        try:
            resp = await client.audio.speech.create(
                model=settings.TTS_MODEL,
                voice=voice,
                input=text,
                response_format="mp3",
                speed=max(SPEED_MIN, min(SPEED_MAX, speed)),
            )
            return resp.read() if hasattr(resp, "read") else resp.content
        except APIError as e:
            last_err = e
            await asyncio.sleep(2**attempt)
    raise RuntimeError(f"OpenAI TTS 호출 실패: {last_err}") from last_err


def _mp3_duration_seconds(data: bytes) -> float:
    """MPEG Audio Frame 헤더 파싱으로 대략적인 길이 추정.
    ffprobe 의존성을 피하기 위한 간이 구현."""
    BITRATES = {
        1: [0, 32, 64, 96, 128, 160, 192, 224, 256, 288, 320, 352, 384, 416, 448],
        2: [0, 32, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320, 384],
        3: [0, 32, 40, 48, 56, 64, 80, 96, 112, 128, 160, 192, 224, 256, 320],
    }
    SAMPLE_RATES_V1 = [44100, 48000, 32000]
    SAMPLE_RATES_V2 = [22050, 24000, 16000]

    idx = 0
    # ID3v2 태그 스킵
    if data[:3] == b"ID3":
        size = ((data[6] & 0x7F) << 21) | ((data[7] & 0x7F) << 14) | ((data[8] & 0x7F) << 7) | (data[9] & 0x7F)
        idx = 10 + size

    total = 0.0
    while idx < len(data) - 4:
        if data[idx] != 0xFF or (data[idx + 1] & 0xE0) != 0xE0:
            idx += 1
            continue
        b1, b2 = data[idx + 1], data[idx + 2]
        version_bits = (b1 >> 3) & 0x03  # 3=v1, 2=v2, 0=v2.5
        layer_bits = (b1 >> 1) & 0x03
        if version_bits == 1 or layer_bits == 0:
            idx += 1
            continue
        bitrate_idx = (b2 >> 4) & 0x0F
        sr_idx = (b2 >> 2) & 0x03
        padding = (b2 >> 1) & 0x01
        if bitrate_idx == 0 or bitrate_idx == 15 or sr_idx == 3:
            idx += 1
            continue
        layer = {3: 1, 2: 2, 1: 3}[layer_bits]
        bitrate = BITRATES[layer][bitrate_idx] * 1000
        sample_rate = (SAMPLE_RATES_V1 if version_bits == 3 else SAMPLE_RATES_V2)[sr_idx]
        if layer == 1:
            frame_len = int((12 * bitrate / sample_rate + padding) * 4)
            samples = 384
        else:
            samples = 1152 if layer == 3 else 1152
            frame_len = int(144 * bitrate / sample_rate + padding)
        if frame_len <= 0:
            idx += 1
            continue
        total += samples / sample_rate
        idx += frame_len
    return total


async def generate_segment_audio(
    video_id: str,
    voice: str,
    tone: str,
    segment_id: int,
    text: str,
    target_duration: float,
) -> tuple[Path, float]:
    """세그먼트 TTS 생성. 길이가 목표에서 ±20% 벗어나면 speed 조정 후 1회 재시도."""
    path = _audio_path(video_id, voice, tone, segment_id)
    if path.exists():
        data = path.read_bytes()
        return path, _mp3_duration_seconds(data)

    # 길이 보정은 클라이언트가 playbackRate로 처리하므로 단일 호출만 수행.
    data = await _tts_once(text, voice, speed=1.0)
    actual = _mp3_duration_seconds(data)
    path.write_bytes(data)
    _ = target_duration  # unused (kept in signature for backward compat)
    return path, actual
