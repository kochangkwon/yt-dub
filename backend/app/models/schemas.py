"""Pydantic 스키마"""
from typing import Any, Literal, Optional
from pydantic import BaseModel, Field


Tone = Literal["tech_talk", "casual", "news", "education"]
Voice = Literal["alloy", "ash", "ballad", "coral", "echo", "fable", "nova", "onyx", "sage", "shimmer"]
JobStatus = Literal["queued", "extracting", "translating", "generating_tts", "ready", "failed"]


class DubbingStartRequest(BaseModel):
    url: str
    tone: Tone = "tech_talk"
    voice: Voice = "nova"


class ApiResponse(BaseModel):
    success: bool
    data: Any = None
    error: Optional[str] = None


class SubtitleSegment(BaseModel):
    id: int
    text: str
    start: float
    duration: float


class TranslatedSegment(BaseModel):
    id: int
    start: float
    duration: float
    original_text: str
    translated_text: str
    audio_url: Optional[str] = None
    audio_duration: Optional[float] = None


class DubbingResult(BaseModel):
    video_id: str
    tone: Tone
    voice: Voice
    segments: list[TranslatedSegment]
    total_duration: float


class JobState(BaseModel):
    job_id: str
    video_id: str
    tone: Tone
    voice: Voice
    status: JobStatus = "queued"
    progress: int = 0
    error: Optional[str] = None
    result: Optional[DubbingResult] = None
