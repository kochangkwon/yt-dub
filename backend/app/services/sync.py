"""타임스탬프 동기화 데이터 생성"""
from app.models.schemas import DubbingResult, SubtitleSegment, TranslatedSegment


def build_result(
    video_id: str,
    tone: str,
    voice: str,
    segments: list[SubtitleSegment],
    translations: dict[int, str],
    audio_info: dict[int, tuple[str, float]],
) -> DubbingResult:
    """동기화 재생용 최종 데이터 생성."""
    translated: list[TranslatedSegment] = []
    total = 0.0
    for seg in segments:
        t_text = translations.get(seg.id, seg.text)
        audio_url, audio_dur = audio_info.get(seg.id, (None, None))
        translated.append(
            TranslatedSegment(
                id=seg.id,
                start=seg.start,
                duration=seg.duration,
                original_text=seg.text,
                translated_text=t_text,
                audio_url=audio_url,
                audio_duration=audio_dur,
            )
        )
        total = max(total, seg.start + seg.duration)

    return DubbingResult(
        video_id=video_id,
        tone=tone,  # type: ignore[arg-type]
        voice=voice,  # type: ignore[arg-type]
        segments=translated,
        total_duration=round(total, 3),
    )
