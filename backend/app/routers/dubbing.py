"""더빙 API 엔드포인트"""
from pathlib import Path
from fastapi import APIRouter, HTTPException
from fastapi.responses import FileResponse
from app.config import settings
from app.models.schemas import ApiResponse, DubbingStartRequest
from app.services import pipeline
from app.db import cache

router = APIRouter(prefix="/api/dubbing", tags=["dubbing"])


@router.post("/start")
async def start(req: DubbingStartRequest) -> ApiResponse:
    state = pipeline.create_job(req)
    return ApiResponse(
        success=True,
        data={"job_id": state.job_id, "status": state.status},
    )


@router.get("/status/{job_id}")
async def status(job_id: str) -> ApiResponse:
    job = pipeline.get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    return ApiResponse(
        success=job.status != "failed",
        data={
            "status": job.status,
            "progress": job.progress,
            "video_id": job.video_id,
        },
        error=job.error,
    )


@router.get("/result/{job_id}")
async def result(job_id: str) -> ApiResponse:
    job = pipeline.get_job(job_id)
    if not job:
        raise HTTPException(404, "job not found")
    if job.status != "ready" or not job.result:
        raise HTTPException(409, f"job not ready (status={job.status})")
    return ApiResponse(success=True, data=job.result.model_dump())


@router.get("/history")
async def history() -> ApiResponse:
    return ApiResponse(success=True, data=await cache.list_history())


@router.delete("/cache/{video_id}")
async def clear_cache(video_id: str) -> ApiResponse:
    deleted = await cache.clear_video_cache(video_id)
    return ApiResponse(success=True, data={"deleted": deleted})


audio_router = APIRouter(prefix="/api/audio", tags=["audio"])


@audio_router.get("/{video_id}/{tone}/{voice}/{segment_id}.mp3")
async def audio(video_id: str, tone: str, voice: str, segment_id: int):
    path = Path(settings.AUDIO_CACHE_DIR) / f"{video_id}_{tone}_{voice}" / f"{segment_id}.mp3"
    if not path.exists():
        raise HTTPException(404, "audio not found")
    return FileResponse(path, media_type="audio/mpeg")
