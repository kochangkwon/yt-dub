"""더빙 잡 오케스트레이션 + 인메모리 상태 관리"""
import asyncio
import uuid
from typing import Optional
from app.models.schemas import JobState, DubbingStartRequest
from app.services import subtitle, translator, tts, sync
from app.db import cache

JOBS: dict[str, JobState] = {}


def _audio_url(video_id: str, tone: str, voice: str, segment_id: int) -> str:
    return f"/api/audio/{video_id}/{tone}/{voice}/{segment_id}.mp3"


async def _run_job(job_id: str, req: DubbingStartRequest) -> None:
    job = JOBS[job_id]
    try:
        job.status = "extracting"
        job.progress = 5
        video_id, segments = await asyncio.to_thread(subtitle.get_subtitles, req.url)
        job.video_id = video_id
        if not segments:
            raise RuntimeError("추출된 자막이 비어 있습니다.")

        job.status = "translating"
        job.progress = 25
        translations = await translator.translate_segments(video_id, req.tone, segments)

        job.status = "generating_tts"
        audio_info: dict[int, tuple[str, float]] = {}
        total = len(segments)
        sem = asyncio.Semaphore(10)

        async def one(seg):
            async with sem:
                text = (translations.get(seg.id) or seg.text or "").strip()
                if not text:
                    return  # 빈 세그먼트는 오디오 없음
                _, dur = await tts.generate_segment_audio(
                    video_id, req.voice, req.tone, seg.id, text, seg.duration
                )
                audio_info[seg.id] = (_audio_url(video_id, req.tone, req.voice, seg.id), dur)

        done = 0
        tasks = [asyncio.create_task(one(s)) for s in segments]
        for fut in asyncio.as_completed(tasks):
            await fut
            done += 1
            job.progress = 40 + int(55 * done / total)

        job.result = sync.build_result(
            video_id, req.tone, req.voice, segments, translations, audio_info
        )
        await cache.record_history(video_id, req.tone, req.voice)
        job.status = "ready"
        job.progress = 100
    except Exception as e:
        job.status = "failed"
        job.error = str(e)


def create_job(req: DubbingStartRequest) -> JobState:
    job_id = str(uuid.uuid4())
    state = JobState(
        job_id=job_id, video_id="", tone=req.tone, voice=req.voice, status="queued"
    )
    JOBS[job_id] = state
    asyncio.create_task(_run_job(job_id, req))
    return state


def get_job(job_id: str) -> Optional[JobState]:
    return JOBS.get(job_id)
